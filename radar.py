"""
Radar (overlay) : vue de dessus des voitures autour de toi, comme le radar de TinyPedal.

Alimenté par la lecture rapide des positions (spot_sample, ~25 fois/s, la même que le spotter).
- LMU donne la position ET l'orientation de chaque voiture (mOri), avec son identifiant : on dessine chaque voiture
  tournée dans son vrai sens, avec la couleur de sa catégorie et sa position dans la catégorie.
- AMS2 : positions + un angle de cap par voiture (mOrientations, « yaw ») : on apprend tout seul, sur ton
  déplacement, comment cet angle se traduit en direction (sens de rotation et décalage), puis chaque voiture est
  tournée dans son vrai sens.
- AC EVO : seulement les positions ; ton sens de marche vient de ton déplacement et les autres voitures sont
  dessinées dans ton sens.

Le repère de la vue : `x` vers ta droite, `y` devant toi, en mètres. `a` : angle de la voiture par rapport à la
tienne (degrés, sens des aiguilles d'une montre).
"""

from __future__ import annotations

import math
import time

CAR_LEN = 5.3  # m : à hauteur de ta voiture (même seuil que le spotter)
SIDE_MIN, SIDE_MAX = 0.8, 4.0
CRITICAL = 2.6  # m de côté : collée (rose vif) ; au-delà : proche (rose pâle)
FAST = 4.0  # m/s : une voiture derrière qui se rapproche plus vite que ça est signalée (flèches)
MODES = ((1, 1), (-1, -1), (-1, 1), (1, -1))  # sens du jeu : normal, à l'envers, en miroir (x ou z)
HIDE_AFTER = 1.0  # s sans voiture dans le radar avant de le cacher


def _unit(x: float, z: float) -> tuple | None:
    n = math.hypot(x, z)
    return (x / n, z / n) if n > 1e-6 else None


class Radar:
    def __init__(self) -> None:
        self.last = None  # dernier échantillon (temps, toi, voitures)
        self.hist = []  # tes dernières positions (t, x, z) : ton sens de marche quand le jeu ne donne pas l'orientation
        self.prev = {}  # id -> (t, distance) : vitesse à laquelle chaque voiture se rapproche
        self.closing = {}
        self.votes = [0] * len(MODES)  # quelle convention du sens donné par le jeu colle à ton déplacement
        self.near_t = 0.0  # dernière fois qu'une voiture était dans le radar
        self.yaw_fit = {1: [0.0, 0.0, 0], -1: [0.0, 0.0, 0]}  # AMS2 : sens -> somme cos, somme sin, nombre

    def _yaw_learn(self, yaw: float, move: tuple) -> None:
        """Compare l'angle donné par le jeu à ton vrai sens de marche, pour les deux sens de rotation possibles."""
        ang = math.atan2(move[1], move[0])
        for sgn, acc in self.yaw_fit.items():
            d = ang - sgn * yaw
            acc[0] += math.cos(d)
            acc[1] += math.sin(d)
            acc[2] += 1
            if acc[2] > 400:  # oublie doucement (au cas où)
                acc[0], acc[1], acc[2] = acc[0] / 2, acc[1] / 2, acc[2] // 2

    def _yaw_vec(self, yaw) -> tuple | None:
        """Angle du jeu -> direction (x, z), une fois la correspondance apprise (au moins 20 lectures concordantes)."""
        if yaw is None:
            return None
        best = max(self.yaw_fit, key=lambda k: math.hypot(*self.yaw_fit[k][:2]))
        c, s_, n = self.yaw_fit[best]
        if n < 20 or math.hypot(c, s_) / n < 0.9:
            return None
        ang = best * yaw + math.atan2(s_, c)
        return math.cos(ang), math.sin(ang)

    # ------------------------------------------------------------ lecture
    def feed(self, m: dict | None, now: float | None = None) -> None:
        if not m:
            self.last = None
            return
        now = time.monotonic() if now is None else now
        x, z = m["me"]
        self.hist = [h for h in self.hist if now - h[0] < 0.4] + [(now, x, z)]
        t0, x0, z0 = self.hist[0]
        move = _unit(x - x0, z - z0) if now - t0 > 0.1 and math.hypot(x - x0, z - z0) / (now - t0) > 3 else None
        if m.get("me_yaw") is not None and move:
            self._yaw_learn(m["me_yaw"], move)
        if m.get("me_yaw") is not None and not m.get("me_h"):
            m = dict(m, me_h=self._yaw_vec(m["me_yaw"]))
            if m.get("cars"):
                m["cars"] = [dict(c, h=self._yaw_vec(c.get("yaw"))) for c in m["cars"]]
        f = _unit(*m["me_h"]) if m.get("me_h") else None
        if f and move:
            # garde-fou : on compare le sens donné par le jeu à ton déplacement réel, pour chaque convention possible
            # du repère (normal, à l'envers, en miroir) ; la meilleure l'emporte au bout de quelques lectures
            for k, (a, b) in enumerate(MODES):
                d = a * f[0] * move[0] + b * f[1] * move[1]
                self.votes[k] = max(0, min(30, self.votes[k] + (1 if d > 0.9 else -1)))
        mode = max(range(len(MODES)), key=lambda k: self.votes[k])
        a, b = MODES[mode] if self.votes[mode] > 5 else MODES[0]
        if f:
            f = (a * f[0], b * f[1])
        f = f or move or (self.last[1][2] if self.last else None)
        if not f:
            self.last = None
            return
        cars = m.get("cars")
        if cars is None:  # pas d'orientation des autres voitures : dans ton sens
            cars = [{"id": None, "x": ox, "z": oz} for ox, oz in m.get("others") or []]
        else:
            cars = [dict(c, h=(a * c["h"][0], b * c["h"][1]) if c.get("h") else None) for c in cars]
        # vitesse de rapprochement de chaque voiture (identifiée)
        for c in cars:
            cid = c.get("id")
            if cid is None:
                continue
            dist = math.hypot(c["x"] - x, c["z"] - z)
            p = self.prev.get(cid)
            if p and 0.05 < now - p[0] < 0.6:
                v = (p[1] - dist) / (now - p[0])
                self.closing[cid] = 0.6 * self.closing.get(cid, v) + 0.4 * v
            self.prev[cid] = (now, dist)
        self.last = (now, (x, z, f), cars)

    # ------------------------------------------------------------ vue
    def view(self, info: dict | None = None, rng: float = 30.0, now: float | None = None) -> dict:
        """Voitures à moins de `rng` m, dans ton repère. `info` : id -> {cls, cp, pits} (classement)."""
        now = time.monotonic() if now is None else now
        out = {"cars": [], "left": 0, "right": 0, "rng": rng, "live": False}
        if not self.last or now - self.last[0] > 1.0:
            return out
        _t, (x, z, (fx, fz)), cars = self.last
        lx, lz = -fz, fx  # gauche (même repère que le spotter)
        info = info or {}
        near = False
        for c in cars:
            dx, dz = c["x"] - x, c["z"] - z
            ahead = dx * fx + dz * fz
            left = dx * lx + dz * lz
            if math.hypot(ahead, left) > rng + 3:
                continue
            a = 0.0
            h = c.get("h")
            if h:
                ha, hl = h[0] * fx + h[1] * fz, h[0] * lx + h[1] * lz
                a = math.degrees(math.atan2(-hl, ha))
            i = info.get(c.get("id")) or info.get(str(c.get("id"))) or {}
            if i.get("pits"):
                continue  # aux stands : pas de danger, on ne l'affiche pas
            side = abs(ahead) < CAR_LEN and SIDE_MIN < abs(left) < SIDE_MAX
            lvl = (2 if abs(left) < CRITICAL else 1) if side else 0
            if lvl:
                key = "left" if left > 0 else "right"
                out[key] = max(out[key], lvl)
            fast = ahead < -CAR_LEN and self.closing.get(c.get("id"), 0.0) > FAST
            out["cars"].append(
                {
                    "x": round(-left, 2),
                    "y": round(ahead, 2),
                    "a": round(a, 1),
                    "cls": i.get("cls", ""),
                    "cp": i.get("cp"),
                    "lvl": lvl,
                    "fast": bool(fast),
                }
            )
            if math.hypot(ahead, left) <= rng:
                near = True
        if near:
            self.near_t = now
        out["live"] = True
        out["near"] = now - self.near_t < HIDE_AFTER
        return out

    def near(self, now: float | None = None) -> bool:
        """Une voiture dans le radar depuis moins d'une seconde (pour cacher la fenêtre quand personne n'est là)."""
        now = time.monotonic() if now is None else now
        return now - self.near_t < HIDE_AFTER


def class_info(cars: list | None) -> dict:
    """id -> catégorie, position dans la catégorie, aux stands (à partir des voitures du classement)."""
    groups: dict = {}
    for c in sorted((c for c in cars or [] if "id" in c), key=lambda c: c.get("p") or 999):
        groups.setdefault(c.get("cls") or "", []).append(c)
    out = {}
    for cls, lst in groups.items():
        for k, c in enumerate(lst):
            out[c["id"]] = {"cls": cls, "cp": k + 1, "pits": bool(c.get("pits"))}
    return out
