"""
Alertes radio supplémentaires :
1. Spotter gauche / droite
2. Trafic multi-catégories (plus rapide qui revient, plus lent à doubler)
3. Tendance des écarts (on revient / on se fait reprendre)
4. Limites de piste
5. Prévisions météo (interface locale de LMU)
8. Dégâts après un contact
9. Pneus et freins froids (départ, sortie des stands)
10. Voiture en piste (LMP2 version ELMS ou WEC)
"""

from __future__ import annotations

import evenements
import json
import math
import random
import re
import sys
import threading
import time
from collections import deque
import urllib.request

from i18n import L, dec

L_ = L

# niveau d'encouragements choisi dans l'appli : "discret", "normal" ou "motivant"
ENCOURAGE = "normal"


def set_encourage(level: str) -> None:
    global ENCOURAGE
    ENCOURAGE = level if level in ("discret", "normal", "motivant") else "normal"


# dans le trafic, « L » sert aussi à la longueur du circuit


def WHEEL_NAME(i: int) -> str:
    return L("avant gauche|avant droite|arrière gauche|arrière droite", "front left|front right|rear left|rear right").split("|")[i]


def class_name(c: str) -> str:
    u = c.upper()
    for key, name in (
        ("HYPER", "Hypercar"),
        ("LMH", "Hypercar"),
        ("LMDH", "Hypercar"),
        ("GTE", "GTE"),
        ("GT3", "GT3"),
        ("LMP2", "LMP2"),
        ("LMP3", "LMP3"),
    ):
        if key in u:
            return name
    return c or L("voiture", "car")


NAMES = True  # dire le nom du pilote avec sa place (« P5 Dupont ») dans les points écarts


def _driver(name) -> str:
    """Nom prononçable : le nom de famille (« Jean Dupont » → « Dupont »), pseudo nettoyé, rien si illisible."""
    import re as _re

    n = _re.sub(r"[#_*|\[\]{}<>\d]+", " ", str(name or "")).strip()
    words = [w for w in n.split() if len(w) > 1]
    if not words:
        return ""
    last = words[-1]
    return last if len(last) <= 18 else ""


def _tag(car: dict):
    """« 5 Dupont » : utilisé dans les phrases sous la forme P{tag} → « P5 Dupont »."""
    place = car.get("cpos") or car.get("place")
    who = _driver(car.get("name")) if NAMES and place is not None else ""
    return f"{place} {who}" if who else place


def _sec(x: float, en: bool = False) -> str:
    """2,3 secondes / 0,8 seconde"""
    v = abs(x)
    if en:
        return f"{v:.1f} second{'s' if v >= 2 else ''}"
    return dec(f"{v:.1f} seconde{'s' if v >= 2 else ''}")


def _dix(x: float) -> str:
    d = round(abs(x) * 10)
    if d >= 10:
        return dec(L(f"{abs(x):.1f} seconde{'s' if abs(x) >= 2 else ''}", f"{abs(x):.1f} seconds"))
    return L(f"{max(1, d)} dixième{'s' if d > 1 else ''}", f"{max(1, d)} tenth{'s' if d > 1 else ''}")


# ======================================================================= 1. spotter
class Spotter:
    CAR_LEN = 5.3  # m : chevauchement avant/arrière (vraiment côte à côte)
    SIDE_MIN, SIDE_MAX = 0.8, 4.0
    # une fois annoncée, la voiture reste « à côté » un peu plus longtemps : les positions sont celles du CENTRE
    # des voitures (5 m de long en Hypercar), lues 25 fois/s ; à 4,8 m on disait « dégagé » alors que l'arrière
    # de l'autre voiture était encore au niveau de ta roue arrière
    CAR_LEN_KEEP, SIDE_MAX_KEEP = 7.0, 5.0
    CLEAR_DELAY = 1.2  # s : voie libre depuis 1,2 s avant de dire « dégagé »
    CONFIRM = 0.2  # s : la voiture doit rester à côté un instant (0,35 s : annonces trop tardives)
    SAME_SIDE_GAP = 4.0  # s : on ne répète pas le même côté trop vite

    def __init__(self, voice) -> None:
        self.voice = voice
        self.enabled = True
        self.hist = []  # dernières positions (t, x, z) pour connaître ta direction
        self.state = "clear"
        self.last_seen = {"left": 0.0, "right": 0.0}
        self.left = self.right = False
        self.first_seen = {"left": None, "right": None}
        self.last_said = {}

    def feed(self, m: dict | None) -> None:
        if not m or not self.enabled or getattr(self, "session", "") == "qualif":
            return  # en qualif tu es seul en piste : pas de spotter
        now = time.monotonic()
        x, z = m["me"]
        self.hist.append((now, x, z))
        # 0,35 s d'historique pour connaître ta direction ; si les lectures arrivent espacées (PC chargé),
        # on garde au moins la précédente (jusqu'à 1 s) au lieu de te croire à l'arrêt
        keep = [h for h in self.hist if now - h[0] < 0.35]
        if len(keep) < 2 and len(self.hist) >= 2 and now - self.hist[-2][0] < 1.0:
            keep = self.hist[-2:]
        self.hist = keep
        t0, x0, z0 = self.hist[0]
        dx, dz = x - x0, z - z0
        dist = math.hypot(dx, dz)
        if now - t0 < 0.12 or dist / max(now - t0, 1e-3) < 8:  # à l'arrêt / trop lent : pas de spotter
            self._set(False, False, now, quiet=True)
            return
        fx, fz = dx / dist, dz / dist
        lx, lz = -fz, fx  # gauche (repère LMU : x à gauche, y en haut, z vers l'arrière)
        left = right = False
        for ox, oz in m["others"]:
            ddx, ddz = ox - x, oz - z
            along = ddx * fx + ddz * fz
            side = ddx * lx + ddz * lz
            keep = self.left if side > 0 else self.right
            clen = self.CAR_LEN_KEEP if keep else self.CAR_LEN
            smax = self.SIDE_MAX_KEEP if keep else self.SIDE_MAX
            if abs(along) < clen and self.SIDE_MIN < abs(side) < smax:
                if side > 0:
                    left = True
                else:
                    right = True
        for side, here in (("left", left), ("right", right)):
            if here:
                self.last_seen[side] = now
                if self.first_seen[side] is None:
                    self.first_seen[side] = now
            elif now - self.last_seen[side] >= self.CLEAR_DELAY:
                self.first_seen[side] = None
        # confirmé si présent depuis CONFIRM s ; maintenu tant que pas libre depuis CLEAR_DELAY s
        conf = lambda side: self.first_seen[side] is not None and now - self.first_seen[side] >= self.CONFIRM
        left = conf("left") and (left or now - self.last_seen["left"] < self.CLEAR_DELAY)
        right = conf("right") and (right or now - self.last_seen["right"] < self.CLEAR_DELAY)
        self._set(left, right, now)

    def _set(self, left: bool, right: bool, now: float, quiet: bool = False) -> None:
        state = "both" if left and right else "left" if left else "right" if right else "clear"
        if state != self.state and not quiet:
            msg = {
                "both": L("Des deux côtés !", "Three wide!"),
                "left": L("À gauche !", "Car left!"),
                "right": L("À droite !", "Car right!"),
                "clear": L("C'est libre !", "Clear."),
            }[state]
            # pas deux fois la même annonce en quelques secondes ; « dégagé » seulement après une vraie annonce
            if now - self.last_said.get(state, -99) >= self.SAME_SIDE_GAP and (state != "clear" or self.state != "clear"):
                self.last_said[state] = now
                self.voice.say(msg, spot=True)
        self.state, self.left, self.right = state, left, right


# ======================================================================= 2. trafic
class Traffic:
    GLOBAL_GAP = 30.0  # s : pas plus d'une annonce de trafic toutes les 30 s

    CATCH_WINDOW = (18.0, 32.0)  # s : on prévient environ 30 s avant de rattraper une voiture plus lente

    def __init__(self, behavior=None) -> None:
        self.beh = behavior
        self.said = {}  # (id, type) -> heure
        self.prev_gap = {}
        self.last = -999.0

    def update(self, s, plan, say) -> None:
        if not s.on_track or s.session != "course" or s.in_pits or not s.track_len:
            return
        me = next((c for c in s.cars if c.get("me")), None)
        if not me:
            return
        my_lap = plan.avg_lap or s.last_lap or s.best_lap
        if not my_lap:
            return
        Lm = s.track_len  # (pas « L » : c'est la fonction des traductions)
        speed = Lm / my_lap
        # rythme de chaque catégorie (médiane des meilleurs tours)
        bests = {}
        for c in s.cars:
            if c.get("best"):
                bests.setdefault(c["c"], []).append(c["best"])
        pace = {k: sorted(v)[len(v) // 2] for k, v in bests.items()}
        mine = pace.get(me["c"]) or my_lap
        now = time.monotonic()
        self._learn_speed(s, me)
        self._faster_behind(s, me, pace, mine, speed, now, say)
        self._slower_ahead(s, me, pace, mine, speed, now, say)

    # « Drapeau bleu » anticipé (retours pilotes : l'annonce arrivait trop tard). On prévient quand la voiture
    # plus rapide passe sous BLUE_GAP secondes derrière toi ; 10 s quand c'est un prototype qui arrive sur une GT
    # (l'écart fond beaucoup plus vite).
    BLUE_GAP = 5.0
    BLUE_GAP_PROTO_ON_GT = 10.0
    BLUE_EVERY = 8.0  # s entre deux annonces « derrière » (indépendant des annonces de trafic devant)

    def _faster_behind(self, s, me, pace, mine, speed, now, say) -> None:
        Lm = s.track_len
        my_name = class_name(me.get("cls", ""))
        gt_me = my_name in ("GT3", "GTE")
        my_laps = me.get("laps")
        cands = []
        for c in s.cars:
            if c.get("me") or c.get("pits") or c.get("dnf"):
                continue
            if c["c"] != me["c"]:
                if c["c"] not in pace or pace[c["c"]] - mine >= -0.02 * mine:
                    continue  # pas une catégorie nettement plus rapide
                lapping = False
            else:
                # même catégorie : seulement une voiture qui va te prendre un tour
                if my_laps is None or c.get("laps") is None or c["laps"] - my_laps < 0.5:
                    continue
                lapping = True
            gap = ((me["f"] - c["f"]) % 1) * Lm / speed  # secondes derrière toi
            key = (c["id"], "back")
            prev = self.prev_gap.get(key)
            self.prev_gap[key] = gap
            proto = class_name(c.get("cls", "")) in ("Hypercar", "LMP2", "LMP3")
            limit = self.BLUE_GAP_PROTO_ON_GT if (gt_me and proto) else self.BLUE_GAP
            if prev is None or not (gap <= limit < prev) or gap < 0.8 or prev - gap > 3:
                continue  # pas en train de franchir la limite (ou saut : tour bouclé)
            if now - self.said.get(key, -999) < 90:
                continue
            cands.append((gap, c, key, lapping))
        if not cands or now - getattr(self, "blue_last", -999) < self.BLUE_EVERY:
            return
        cands.sort(key=lambda x: x[0])
        gap, c, key, lapping = cands[0]
        group = [x for x in cands if x[1]["c"] == c["c"]]
        for x in group:
            self.said[x[2]] = now
        self.blue_last = now
        name = class_name(c.get("cls", ""))
        secs = int(round(gap))
        if lapping and now - getattr(self, "lap_call", -999) < 150:
            return  # déjà prévenu il y a peu qu'une voiture de ta catégorie te prend un tour : pas en boucle
        if lapping:
            self.lap_call = now
            # sa place dans la catégorie : « leader » seulement si c'est vraiment le P1
            cp = 1 + sum(1 for o in s.cars if o["c"] == c["c"] and o is not c and 0 < (o.get("p") or 0) < (c.get("p") or 0))
            who = (c.get("name") or "").split()[-1] if c.get("name") else ""
            if cp == 1:
                msg = L_(
                    f"Le leader de ta catégorie arrive pour te prendre un tour, {secs} secondes derrière.",
                    f"Class leader coming to lap you, {secs} seconds behind.",
                )
            else:
                msg = L_(
                    f"P{cp} {who} arrive pour te prendre un tour, {secs} secondes derrière.".replace("  ", " "),
                    f"P{cp} {who} coming to lap you, {secs} seconds behind.".replace("  ", " "),
                )
        elif len(group) > 1:
            msg = L_(
                f"{len(group)} {name} arrivent derrière, {secs} secondes. Laisse-les passer proprement.",
                f"{len(group)} {name} cars coming up behind, {secs} seconds. Let them by cleanly.",
            )
        else:
            msg = L_(f"{name} qui arrive derrière, {secs} secondes.", f"{name} coming up behind, {secs} seconds.")
        say(None, msg)

    NB = 200  # le tour découpé en 200 tronçons : ta vitesse habituelle dans chacun

    def _learn_speed(self, s, me) -> None:
        """Retient ta vitesse le long du tour (lente en virage, rapide en ligne droite)."""
        if getattr(self, "vtrack", None) != s.track:
            self.vtrack, self.vbin = s.track, [0.0] * self.NB
        v = me.get("spd") or s.speed
        if v and v > 5:
            b = int(me["f"] * self.NB) % self.NB
            self.vbin[b] = v if not self.vbin[b] else 0.7 * self.vbin[b] + 0.3 * v

    def _predict(self, L, f_me, d, ratio):
        """Où et quand tu rattrapes une voiture à d mètres devant, qui roule `ratio` fois plus lentement que toi
        (même profil de vitesse que toi, à l'échelle). On fait avancer les deux voitures pas à pas : c'est juste
        même quand la rencontre a lieu après une grande ligne droite ou une série de virages."""
        vb = getattr(self, "vbin", None)
        if not vb or sum(1 for v in vb if v) < 0.8 * self.NB:
            return None
        known = [v for v in vb if v]
        avg = sum(known) / len(known)
        vel = lambda f: vb[int((f % 1) * self.NB) % self.NB] or avg
        pm, ps, t, dt = f_me, f_me + d / L, 0.0, 0.2
        while t < 90:
            pm += vel(pm) * dt / L
            ps += vel(ps) / ratio * dt / L
            t += dt
            if pm >= ps:
                return t, ps % 1
        return None

    def _slower_ahead(self, s, me, pace, mine, speed, now, say) -> None:
        """Catégorie plus lente devant : on prévient où tu vas la rattraper, pour anticiper le dépassement.
        Une seule annonce à la fois (la plus proche), pas plus d'une fois toutes les 2 minutes par voiture."""
        L = s.track_len
        v_me = speed  # TA vitesse moyenne réelle en course (ton tour moyen), pas le
        slow = []  # meilleur tour médian de ta catégorie : trop optimiste
        hist = getattr(self, "dist_hist", None)
        if hist is None:
            hist = self.dist_hist = {}
        for c in s.cars:
            if c.get("me") or c.get("pits") or c["c"] == me["c"] or c["c"] not in pace:
                continue
            if pace[c["c"]] - mine <= 0.02 * mine:  # pas nettement plus lente
                continue
            d = ((c["f"] - me["f"]) % 1) * L  # mètres jusqu'à elle
            key = (c["id"], "front")
            h = hist.setdefault(key, deque(maxlen=250))  # ~50 s d'historique (5 mesures / s)
            if h and (d > h[-1][1] + 0.3 * L or now - h[-1][0] > 5):  # dépassée / tour bouclé / trou : on repart à zéro
                h.clear()
            h.append((now, d))
            gap = d / v_me  # secondes pour arriver là où elle est
            prev = self.prev_gap.get(key)
            self.prev_gap[key] = gap
            if gap < 20:  # au-delà, trop loin pour estimer
                slow.append((gap, prev, c, key))
        slow.sort(key=lambda x: x[0])
        import annonces

        if not annonces.get("trafic", True):
            return
        # en multiclasse, on double sans arrêt : 61 annonces en 1 h à Daytona (28/11). Normal : 1 toutes les 75 s au plus
        # Le style « motivant » ne doit pas multiplier le trafic : 45 annonces en 1 h à Fuji (06/12, motivant à 30 s)
        gap_min = {"discret": 180.0, "normal": 120.0, "motivant": 120.0}[ENCOURAGE]
        if now - self.last < gap_min:
            return
        # ~30 s avant sur les grands circuits ; sur un petit (tour de 50 s), 30 s c'est plus d'un demi-tour et trop
        # d'imprévus (bagarre, arrêt, trafic) : on prévient au plus 40 % d'un tour avant, pour rester juste
        target = min(30.0, 0.4 * L / v_me)
        lo, hi = max(8.0, target - 12.0), target + 2.0
        for gap, prev, c, key in slow:
            if prev is None or prev <= gap or now - self.said.get(key, -999) < 120:
                continue
            # Rapprochement MESURÉ sur 15 à 45 s (un morceau de tour entier : virages et lignes droites se compensent).
            # Sans mesure fiable, on se tait : les rythmes au tour seuls se trompent (voiture plus rapide que sa
            # catégorie, toi plus lent qu'en qualif) et on annonçait des voitures qu'on ne rattrapait qu'un tour après.
            h = hist.get(key) or []
            old = next(((t0, d0) for t0, d0 in h if now - t0 <= 45), None)
            if not old or now - old[0] < 15:
                continue
            meas = (old[1] - h[-1][1]) / (now - old[0])  # m/s gagnés sur elle
            if meas < 0.5:  # tu ne reviens pas vraiment
                continue
            v_slow = L / (c.get("best") or pace[c["c"]])  # SA vitesse (son meilleur tour), pas celle de sa catégorie
            by_pace = v_me - v_slow
            closing = meas if by_pace <= 0 else min(1.3 * meas, 0.7 * meas + 0.3 * by_pace)
            d = gap * v_me
            t = d / closing  # secondes avant de la rattraper
            if t > 45:
                continue
            f_catch = (c["f"] + t * (v_me - closing) / L) % 1  # là où SERA la voiture lente quand on la rejoint
            pr = self._predict(L, me["f"], d, v_me / max(1.0, v_me - closing))
            if pr:  # mieux : avec ta vitesse réelle le long du tour
                t, f_catch = pr
            if not (lo < t < hi):  # trop tôt (inutile) ou trop tard (déjà dessus)
                continue
            group = [x for x in slow if x[2]["c"] == c["c"] and 0 <= x[0] - gap < 2.0]
            for x in group:
                self.said[x[3]] = now
            self.last = now
            name = class_name(c["cls"])
            corner, before = None, False
            if self.beh:
                corner = self.beh.corner_at(f_catch)
                if not corner:
                    corner = self.beh.corner_at(f_catch, ahead=0.03)  # dans la ligne droite juste avant
                    before = bool(corner)
            secs = max(5, int(round(t / 5.0)) * 5)
            n = len(group)
            if n > 1:
                if corner and before:
                    msg = L_(
                        f"{n} {name} plus lentes devant, tu es dans leurs roues dans {secs} secondes, avant le virage {corner}.",
                        f"{n} slower {name} cars ahead, you'll catch them in {secs} seconds, before turn {corner}.",
                    )
                elif corner:
                    msg = L_(
                        f"{n} {name} plus lentes devant, tu es dans leurs roues dans {secs} secondes, au virage {corner}.",
                        f"{n} slower {name} cars ahead, you'll catch them in {secs} seconds, at turn {corner}.",
                    )
                else:
                    msg = L_(
                        f"{n} {name} plus lentes devant, tu es dans leurs roues dans {secs} secondes.",
                        f"{n} slower {name} cars ahead, you'll catch them in {secs} seconds.",
                    )
            else:
                if corner and before:
                    msg = L_(
                        f"{name} plus lente devant, tu es dans ses roues dans {secs} secondes, avant le virage {corner}.",
                        f"Slower {name} ahead, you'll catch it in {secs} seconds, before turn {corner}.",
                    )
                elif corner:
                    msg = L_(
                        f"{name} plus lente devant, tu es dans ses roues dans {secs} secondes, au virage {corner}.",
                        f"Slower {name} ahead, you'll catch it in {secs} seconds, at turn {corner}.",
                    )
                else:
                    msg = L_(
                        f"{name} plus lente devant, tu es dans ses roues dans {secs} secondes.",
                        f"Slower {name} ahead, you'll catch it in {secs} seconds.",
                    )
            say(None, msg)
            return


# ======================================================================= 3. écarts
class GapTrend:
    EVERY = 3

    LAST = None  # instance en cours, lue par questions.py (« il revient derrière ? »)

    def __init__(self) -> None:
        self.laps = None
        self.ahead, self.behind = [], []
        self.count = 0
        GapTrend.LAST = self

    def trend(self, side: str):
        """Évolution de l'écart par tour (au moins 2 tours sur la même voiture) : (par tour, écart, place) ou None."""
        rate, gap, place = self._rate(self.ahead if side == "ahead" else self.behind)
        return None if rate is None else (rate, gap, place)

    def update(self, s, say) -> None:
        if not s.on_track or s.session != "course" or s.done:  # course finie : plus de « va le chercher »
            return
        if self.laps is None or s.laps_done < self.laps:
            self.laps = s.laps_done
            self.ahead, self.behind = [], []
            return
        if s.laps_done == self.laps:
            return
        self.laps = s.laps_done
        self.count += 1
        # on suit la voiture par son pilote (pas par sa place, qui change à chaque dépassement)
        a, b = s.ahead or {}, s.behind or {}
        self.ahead.append((a.get("name") or a.get("place"), s.gap_class_ahead, _tag(a)))
        self.behind.append((b.get("name") or b.get("place"), s.gap_class_behind, _tag(b)))
        self.ahead, self.behind = self.ahead[-4:], self.behind[-4:]
        if s.in_pits or s.laps_done < 2:
            return
        import annonces

        mode = annonces.get("ecarts")
        if mode == "demande":
            return  # le pilote ne veut les écarts que s'il les demande
        # tendance (on se rapproche, il s'échappe…) : chaque tour en « motivant », 1 sur 2 en normal, 1 sur 4 en discret
        every = 1 if mode == "chaque" else {"discret": 4, "normal": 2, "motivant": 1}[ENCOURAGE]
        msg = None
        if self.count % every == 0:
            msg = self._ahead_msg() or self._behind_msg()
        # sinon, un simple point sur les écarts de temps en temps
        point_every = 1 if mode == "chaque" else {"discret": 6, "normal": 3, "motivant": 2}[ENCOURAGE]
        if not msg and self.count - self.last_point >= point_every:
            msg = self._point(s)
        if msg and self._same_trend(msg):
            msg = None  # « P4 s'échappe » déjà dit il y a moins de 3 tours : rien de neuf (Laguna, 01/12 : 7 fois en 6 tours)
        if msg:
            self.last_point = self.count
            say(None, msg.replace("PNone", L("la voiture", "the car")))

    _TREND = [
        ("esc", re.compile(r"s'échappe|prend le large|pulling away|getting away", re.I)),
        ("gap", re.compile(r"creuses l'écart|prends le large sur|pulling clear|extending", re.I)),
        ("close", re.compile(r"reviens sur|reprends|te reprend|catching|closing", re.I)),
    ]

    def _same_trend(self, msg: str) -> bool:
        """Même tendance sur la même voiture qu'il y a moins de 3 tours ? (on ne la répète pas)"""
        m = re.search(r"P(\d+)", msg)
        kind = next((k for k, rx in self._TREND if rx.search(msg)), None)
        if not m or not kind:
            return False
        key = (kind, m.group(1))
        seen = getattr(self, "trend_said", {})
        self.trend_said = seen
        if self.count - seen.get(key, -99) < 3:
            return True
        seen[key] = self.count
        return False

    last_point = 0

    @staticmethod
    def _rate(series):
        """Évolution par tour sur les 3 derniers tours derrière la même voiture (au moins 2 tours)."""
        tail = []
        for x in reversed(series):
            if x[1] is None or (tail and x[0] != tail[0][0]):
                break
            tail.insert(0, x)
        tail = tail[-3:]
        if len(tail) < 2:
            return None, None, None  # pas assez de tours, ou ce n'est plus la même voiture
        # tour par tour : un seul tour raté (tête-à-queue, trafic) ne fait pas une tendance.
        # on prend le plus petit écart des tours s'ils vont tous dans le même sens, sinon « stable »
        d = [b[1] - a[1] for a, b in zip(tail, tail[1:])]
        if all(x > 0 for x in d) or all(x < 0 for x in d):
            rate = min(d, key=abs)
        else:
            rate = 0.0
        return rate, tail[-1][1], tail[-1][2]

    def _point(self, s):
        """« P12 à 2,3 secondes devant, P14 à 1,1 seconde derrière. »"""
        a = self.ahead[-1] if self.ahead else (None, None, None)
        b = self.behind[-1] if self.behind else (None, None, None)
        parts = []
        if a[1] is not None and 0.3 <= a[1] < 30:  # 0,0 s : c'est un dépassement en cours, pas un écart
            parts.append(L(f"P{a[2]} à {_sec(a[1])} devant", f"P{a[2]} {_sec(a[1], en=True)} ahead"))
        if b[1] is not None and 0.3 <= b[1] < 30:
            parts.append(L(f"P{b[2]} à {_sec(b[1])} derrière", f"P{b[2]} {_sec(b[1], en=True)} behind"))
        if not parts:
            return None
        head = var("point", [("Point écarts :", "Gaps:"), ("Les écarts :", "Gap check:"), ("Côté écarts,", "On the gaps,")])
        return f"{head} {L(', ', ', ').join(parts)}."

    # phrases d'ingénieur, tirées au hasard pour ne pas répéter toujours la même chose
    @staticmethod
    def _pep(fr: list[str], en: list[str]) -> str:
        if ENCOURAGE == "discret":
            return ""  # juste l'info, sans encouragement
        i = random.randrange(len(fr))
        out = " " + L(fr[i], en[i])
        if ENCOURAGE == "motivant" and random.random() < 0.5:
            out += " " + more_pep()
        return out

    def _ahead_msg(self):
        rate, gap, place = self._rate(self.ahead)
        if rate is None or gap > 15:
            return None
        if rate < -0.12:
            if gap < 1.0:
                return var(
                    "att",
                    [
                        (f"Tu es dans les roues de P{place}, attaque !", f"You're on P{place}'s gearbox, attack!"),
                        (f"Tu es collé à P{place}, c'est le moment d'attaquer !", f"You're glued to P{place}, time to attack!"),
                        (
                            f"P{place} est juste devant, à moins d'une seconde. Attaque !",
                            f"P{place} is just ahead, under a second. Attack!",
                        ),
                    ],
                ) + self._pep(
                    [
                        "Mets-lui la pression, montre-toi dans ses rétros.",
                        "Il est à portée, cherche l'ouverture au freinage.",
                        "Il commence à craquer, reste collé et attends sa faute.",
                    ],
                    [
                        "Put him under pressure, show yourself in his mirrors.",
                        "He's in range, look for a gap under braking.",
                        "He's starting to crack, stay close and wait for his mistake.",
                    ],
                )
            n = math.ceil((gap - 0.8) / -rate)
            return var(
                "gain",
                [
                    (
                        f"Tu reprends {_dix(rate)} par tour sur P{place}, dans ses roues dans {n} tour{'s' if n > 1 else ''}.",
                        f"You're gaining {_dix(rate)} a lap on P{place}, on his gearbox in {n} lap{'s' if n > 1 else ''}.",
                    ),
                    (
                        f"Tu reviens sur P{place}, {_dix(rate)} par tour. Tu seras sur lui dans {n} tour{'s' if n > 1 else ''}.",
                        f"You're closing on P{place}, {_dix(rate)} a lap. You'll be on him in {n} lap{'s' if n > 1 else ''}.",
                    ),
                    (
                        f"P{place} est à portée : tu lui prends {_dix(rate)} par tour.",
                        f"P{place} is in range: you're taking {_dix(rate)} a lap off him.",
                    ),
                ],
            ) + self._pep(
                [
                    "Continue comme ça !",
                    "Pousse, il perd du temps !",
                    "Super rythme, va le chercher !",
                    "Il est en difficulté, mets-lui la pression !",
                ],
                ["Keep it up!", "Push, he's losing time!", "Great pace, go get him!", "He's struggling, put the pressure on!"],
            )
        if rate < -0.05 and gap < 5:
            return L(f"Tu grappilles sur P{place}, petit à petit.", f"You're chipping away at P{place}, bit by bit.") + self._pep(
                ["Continue comme ça.", "Reste régulier, ça va payer."], ["Keep it going.", "Stay consistent, it'll pay off."]
            )
        if rate > 0.15:
            return var(
                "esc",
                [
                    (f"P{place} s'échappe de {_dix(rate)} par tour.", f"P{place} is pulling away by {_dix(rate)} a lap."),
                    (f"P{place} prend le large, {_dix(rate)} par tour.", f"P{place} is getting away, {_dix(rate)} a lap."),
                ],
            ) + self._pep(
                ["Accroche-toi, ne le laisse pas filer.", "Reste concentré, fais ta course.", "Pas de panique, la course est longue."],
                ["Hang on, don't let him go.", "Stay focused, run your own race.", "No panic, it's a long race."],
            )
        return None

    def _behind_msg(self):
        rate, gap, place = self._rate(self.behind)
        if rate is None or gap > 15:
            return None
        if rate < -0.12:
            if gap < 1.0:
                return var(
                    "def",
                    [
                        (f"P{place} est dans tes roues, défends !", f"P{place} is right behind you, defend!"),
                        (
                            f"Attention, P{place} est collé derrière toi. Défends ta place !",
                            f"Careful, P{place} is glued to you. Defend your place!",
                        ),
                        (f"P{place} est juste derrière, à moins d'une seconde !", f"P{place} is right behind, under a second!"),
                    ],
                ) + self._pep(
                    ["Ferme l'intérieur aux freinages.", "Pas d'erreur, soigne tes sorties de virage.", "Ne lui laisse aucune ouverture."],
                    ["Cover the inside into the braking zones.", "No mistakes, nail your corner exits.", "Don't give him any gap."],
                )
            n = math.ceil((gap - 0.8) / -rate)
            return var(
                "close",
                [
                    (
                        f"P{place} revient de {_dix(rate)} par tour, il sera sur toi dans {n} tour{'s' if n > 1 else ''}.",
                        f"P{place} is closing by {_dix(rate)} a lap, he'll be on you in {n} lap{'s' if n > 1 else ''}.",
                    ),
                    (
                        f"Attention derrière : P{place} te reprend {_dix(rate)} par tour.",
                        f"Watch your mirrors: P{place} is taking {_dix(rate)} a lap off you.",
                    ),
                ],
            ) + self._pep(
                [
                    "Il est plus rapide, pousse un peu plus.",
                    "Ne lâche rien, garde ton rythme.",
                    "Reste propre, fais tes trajectoires et il ne passera pas.",
                ],
                ["He's quicker, push a bit harder.", "Don't give up, keep your pace.", "Stay clean, hit your lines and he won't get by."],
            )
        if rate > 0.15:
            return var(
                "pull",
                [
                    (f"Tu creuses l'écart sur P{place}, {_dix(rate)} par tour.", f"You're pulling away from P{place}, {_dix(rate)} a lap."),
                    (f"Tu prends le large sur P{place}, {_dix(rate)} par tour.", f"You're getting away from P{place}, {_dix(rate)} a lap."),
                ],
            ) + self._pep(
                ["Super boulot, continue comme ça !", "Tu le décroches, garde ce rythme.", "Parfait, il ne peut pas suivre."],
                ["Great job, keep it up!", "You're dropping him, keep this pace.", "Perfect, he can't keep up."],
            )
        return None


_LAST_VAR: dict = {}


def var(key: str, opts: list) -> str:
    """Une formulation au hasard parmi plusieurs (fr, en), jamais deux fois la même d'affilée."""
    idx = [i for i in range(len(opts)) if i != _LAST_VAR.get(key)] or [0]
    i = random.choice(idx)
    _LAST_VAR[key] = i
    return L(*opts[i])


MORE_PEP_FR = [
    "Allez, allez !",
    "On y croit !",
    "Tu es en forme aujourd'hui !",
    "Superbe pilotage !",
    "On lâche rien !",
    "C'est exactement ce qu'il faut faire.",
    "Bravo, c'est du beau travail.",
    "Tu as le rythme aujourd'hui !",
    "Très propre, continue.",
    "C'est du solide.",
]
MORE_PEP_EN = [
    "Come on, come on!",
    "We believe in it!",
    "You're in great shape today!",
    "Superb driving!",
    "Never give up!",
    "That's exactly what we need.",
    "Proud of you.",
    "You've got the pace today!",
    "Very clean, keep going.",
    "Solid stuff.",
]


def more_pep() -> str:
    """Un encouragement en plus (réglage « motivant »), sans redire un des derniers."""
    from phrases import pick

    return pick("more_pep", list(zip(MORE_PEP_FR, MORE_PEP_EN)))


# ======================================================================= 11. places gagnées / perdues
class Places:
    """Après le 1er tour : « Bon départ, tu as gagné 3 places ! ». Puis pendant la course,
    à chaque place gagnée ou perdue (sauf autour des arrêts aux stands, où ça bouge pour rien)."""

    STABLE = 4.0  # s : la place doit tenir quelques secondes (pas un croisement éclair)
    COOLDOWN = 25.0  # s entre deux annonces
    PIT_CALM = 90.0  # s sans annonce après un passage aux stands

    def __init__(self) -> None:
        self.key = None
        self.start = None  # place au départ
        self.told_start = False
        self.last_said = None  # dernière place annoncée
        self.cand, self.cand_t = None, 0.0
        self.last_t = -1e9
        self.pit_t = -1e9

    def update(self, s, say) -> None:
        if not s.on_track or s.session != "course" or s.done:
            return
        pos = s.class_position or s.position
        if not pos:
            return
        key = (s.track, s.session_code)
        if key != self.key:
            self.__init__()
            self.key = key
        if s.in_pits:
            self.pit_t = s.elapsed
        if self.start is None:
            if s.laps_done == 0:
                # AC EVO ne donne pas la place sur la grille (il dit P1 à tout le monde avant le départ) :
                # on ne compare pas avec le départ, on donne juste la place après le 1er tour
                self.start = 0 if getattr(s, "game", "lmu") == "acevo" else pos  # AMS2 donne bien la grille
            return
        if not self.told_start:
            if s.laps_done >= 1:
                self.told_start = True
                self.last_said, self.last_t = pos, s.elapsed
                self._start_msg(pos, say)
            return
        if ENCOURAGE == "discret":
            return
        if s.in_pits or s.elapsed - self.pit_t < self.PIT_CALM:
            self.last_said = pos
            return
        if pos == self.last_said and pos == self.cand:
            a = s.ahead or {}
            self.prev_ahead = a.get("name") or None  # qui était devant toi tant que la place ne bouge pas
        if pos != self.cand:
            self.cand, self.cand_t = pos, s.elapsed
            return
        if pos == self.last_said or s.elapsed - self.cand_t < self.STABLE or s.elapsed - self.last_t < self.COOLDOWN:
            return
        diff = self.last_said - pos
        self.last_said, self.last_t = pos, s.elapsed
        if abs(diff) > 3:
            return  # gros saut : arrêts des autres, pénalité… pas un vrai dépassement
        if diff < 0:
            evenements.noter("perte_places", decalage=self.STABLE, pos=pos, places=-diff)
        if diff > 0:
            how = self._how(s, diff)
            # pour le montage vidéo : l'heure réelle du changement de place (avant la confirmation)
            evenements.noter(
                "depassement" if how == "pass" else "gain_places",
                decalage=self.STABLE,
                pos=pos,
                places=diff,
                comment=how if how not in ("pass", "?") else None,
            )
            if how in ("pits", "out", "slow"):
                # pas un dépassement : la voiture devant est rentrée aux stands, a abandonné ou s'est arrêtée
                who = _driver(getattr(self, "prev_ahead", None))
                # passé par L : dans les autres langues ce morceau se traduit aussi (« önündeki Rossi »)
                fr = L(f"{who}, qui était devant toi,", f"{who}, who was ahead of you,") if who else L("la voiture devant", "the car ahead")
                en = f"{who}, who was ahead of you," if who else "the car ahead"
                why = {
                    "pits": L(f"{fr} s'arrête aux stands", f"{en} is pitting"),
                    "out": L(f"{fr} a abandonné", f"{en} has retired"),
                    "slow": L(f"{fr} est en difficulté", f"{en} is in trouble"),
                }[how]
                say(None, L(f"Tu récupères une place, {why}. Tu es P{pos}.", f"You pick up a place, {why}. You're P{pos}."))
                return
            n = (
                L(f"{diff} places de plus", f"{diff} places gained")
                if diff > 1
                else var(
                    "up",
                    [
                        ("Une place de plus", "One place up"),
                        ("Et une place de gagnée", "And that's a place gained"),
                        ("Tu gagnes une place", "You gain a place"),
                    ],
                )
            )
            if how == "pass":
                pep = random.choice(
                    [L("Bien joué !", "Nice one!"), L("Superbe dépassement !", "Great move!"), L("Continue !", "Keep going!")]
                )
            else:  # on ne sait pas comment (pas de nom, plusieurs places) : pas de « dépassement »
                pep = random.choice(
                    [
                        L("Bien joué !", "Nice one!"),
                        L("Continue !", "Keep going!"),
                        L("C'est bien, garde ce rythme.", "Good, keep this pace."),
                    ]
                )
            if ENCOURAGE == "motivant":
                pep += " " + more_pep()
            say(None, L(f"{n}, tu es P{pos}. ", f"{n}, you're P{pos}. ") + pep)
        else:
            k = -diff
            say(
                None,
                L(
                    f"Tu perds {k if k > 1 else L('une', 'one')} place{'s' if k > 1 else ''}, P{pos}. ",
                    f"You lose {k} place{'s' if k > 1 else ''}, P{pos}. ",
                )
                + random.choice(
                    [
                        L("Accroche-toi, on va la reprendre.", "Hang on, we'll get it back."),
                        L("Pas grave, reste concentré.", "No worries, stay focused."),
                        L("Respire, la course est longue.", "Breathe, it's a long race."),
                    ]
                ),
            )

    def _how(self, s, diff) -> str:
        """Comment la place a été gagnée : « pass » (vrai dépassement), « pits », « out », « slow » ou « ? »."""
        name = getattr(self, "prev_ahead", None)
        if diff != 1 or not name:
            return "?"
        car = next((c for c in (s.cars or []) if c.get("name") == name and not c.get("me")), None)
        if car is None or car.get("dnf"):
            return "out"  # abandon, disqualification ou déconnexion
        if car.get("pits"):
            return "pits"
        if (car.get("spd") or 0) < 8:
            return "slow"  # arrêté sur la piste
        b = s.behind or {}
        if b.get("name") == name:
            return "pass"
        return "?"

    def _start_msg(self, pos, say) -> None:
        if not self.start:
            say(None, L(f"Premier tour bouclé, tu es P{pos}.", f"First lap done, you're P{pos}."))
            return
        d = self.start - pos
        disc = ENCOURAGE == "discret"
        if d > 0:
            msg = L(
                f"Bon départ, tu as gagné {d if d > 1 else L('une', 'one')} place{'s' if d > 1 else ''}, tu es P{pos}.",
                f"Good start, you gained {d} place{'s' if d > 1 else ''}, you're P{pos}.",
            )
            if not disc:
                msg += " " + random.choice(
                    [
                        L("Superbe !", "Superb!"),
                        L("Continue comme ça !", "Keep it up!"),
                        L("Excellent premier tour !", "Excellent first lap!"),
                    ]
                )
        elif d < 0:
            msg = L(
                f"Premier tour difficile, tu as perdu {-d if d < -1 else L('une', 'one')} place{'s' if d < -1 else ''}, tu es P{pos}.",
                f"Tough first lap, you lost {-d} place{'s' if d < -1 else ''}, you're P{pos}.",
            )
            if not disc:
                msg += " " + random.choice(
                    [
                        L("Pas grave, on va les reprendre.", "No worries, we'll get them back."),
                        L("La course est longue, reste calme.", "It's a long race, stay calm."),
                    ]
                )
        else:
            msg = L(f"Premier tour propre, tu gardes ta place, P{pos}.", f"Clean first lap, you hold your place, P{pos}.")
            if not disc:
                msg += " " + L("Maintenant, on attaque !", "Now let's attack!")
        say(None, msg)


# ======================================================================= 12. moral : encouragements au fil des tours
class Morale:
    """Encouragements qui ne dépendent pas des adversaires : utile quand on est seul, loin devant
    ou loin derrière (après un accident par exemple). Normal : rare. Motivant : environ un tour sur deux."""

    def __init__(self) -> None:
        self.key = None
        self.lap = 0
        self.prev = None  # tour précédent (s)
        self.since = 0  # tours depuis le dernier encouragement
        self.trouble_lap = None  # tour du dernier incident (dégâts, place perdue en masse)
        self.start_pos = None

    def note_trouble(self, s) -> None:
        self.trouble_lap = s.laps_done

    def update(self, s, say) -> None:
        if ENCOURAGE == "discret" or not s.on_track or s.session != "course" or s.done:
            return
        key = (s.track, s.session_code)
        if key != self.key:
            self.__init__()
            self.key = key
        if s.laps_done == self.lap:
            return
        self.lap = s.laps_done
        last, prev = s.last_lap, self.prev
        self.prev = last
        pos_now = s.class_position or s.position
        if pos_now and self.start_pos and pos_now - self.start_pos >= 3:
            self.trouble_lap = s.laps_done  # on a perdu beaucoup de places d'un coup (accident, tête-à-queue…)
        self.start_pos = pos_now
        if s.laps_done < 2 or s.in_pits or not last:
            return
        self.since += 1
        long_lap = last > 150  # Le Mans, Spa… : un tour dure 2 à 4 minutes, on parle plus souvent
        every = (1 if long_lap else 2) if ENCOURAGE == "motivant" else (3 if long_lap else 5)
        if self.since < every:
            return
        self.since = 0
        pos = s.class_position or s.position
        lines = []
        if prev and last < prev - 0.3 and prev - last <= 0.025 * last:
            # (au-delà de 2,5 %, le tour d'avant était un tour lent : arrêt au stand, jaune, incident.
            #  « Excellent, tu as gagné 50,9 secondes sur ce tour » après l'arrêt, Daytona 28/11)
            d = prev - last
            ds = dec(f"{d:.1f}")
            sec = "secondes" if d >= 2 else "seconde"
            lines.append(
                var(
                    "lap",
                    [
                        (f"Super tour, {ds} {sec} de mieux que le précédent !", f"Great lap, {d:.1f} seconds quicker than the last one!"),
                        (f"Gros tour ! {ds} {sec} de mieux.", f"Big lap! {d:.1f} seconds quicker."),
                        (f"Excellent, tu as gagné {ds} {sec} sur ce tour.", f"Excellent, you found {d:.1f} seconds on that lap."),
                    ],
                )
            )
        elif prev and abs(last - prev) < 0.4:
            lines.append(
                var(
                    "reg",
                    [
                        ("Belle régularité, continue sur ce rythme.", "Nice and consistent, keep this pace."),
                        ("Très régulier, c'est parfait.", "Very consistent, that's perfect."),
                        ("Même chrono que le tour d'avant, super régularité.", "Same time as last lap, great consistency."),
                    ],
                )
            )
        if (
            self.trouble_lap is not None
            and s.laps_done - self.trouble_lap <= 6
            and getattr(self, "_trouble_said", None) != self.trouble_lap
        ):
            self._trouble_said = self.trouble_lap  # une fois par incident (avant : 4 fois de suite, 23/11)
            lines.append(
                random.choice(
                    [
                        L(
                            "On a eu un coup dur, mais tu remontes. Continue comme ça !",
                            "We had a tough moment, but you're coming back. Keep it up!",
                        ),
                        L(
                            "Oublie l'incident, regarde devant, tu vas plus vite qu'eux.",
                            "Forget the incident, look ahead, you're quicker than them.",
                        ),
                        L(
                            "Belle réaction après le pépin, je sens que tu vas remonter.",
                            "Great reaction after the trouble, I can feel you climbing back.",
                        ),
                    ]
                )
            )
        if pos != getattr(self, "podium_said", None):  # « P3, tu es sur le podium » : une fois par place, pas à chaque fois
            if pos == 1:
                lines.append(L("Tu es en tête, garde la tête froide !", "You're leading, stay cool!"))
                self.podium_said = pos
            elif pos and pos <= 3:
                lines.append(L(f"P{pos}, tu es sur le podium, garde la tête froide !", f"P{pos}, you're on the podium, stay cool!"))
                self.podium_said = pos
            else:
                self.podium_said = None
        if not lines:
            lines = [
                L("Tu fais du bon boulot, reste concentré.", "You're doing a good job, stay focused."),
                L("Chaque tour compte, on continue à pousser.", "Every lap counts, keep pushing."),
                L("La course est longue, tout peut encore arriver.", "It's a long race, anything can still happen."),
                L(
                    "Bien, propre et régulier, c'est comme ça qu'on gagne des places.",
                    "Good, clean and consistent, that's how we gain places.",
                ),
            ]
        fresh = [l for l in lines if l != getattr(self, "last_msg", None)] or lines
        msg = random.choice(fresh)
        self.last_msg = msg
        if ENCOURAGE == "motivant" and random.random() < 0.4:
            msg += " " + more_pep()
        say(None, msg)


# ======================================================================= 4. limites de piste
class TrackLimits:
    def __init__(self, behavior) -> None:
        self.beh = behavior
        self.steps = None

    def update(self, s, say) -> None:
        if not s.on_track:
            return
        if self.steps is None or s.tl_steps < self.steps:
            self.steps = s.tl_steps
            return
        if s.tl_steps > self.steps:
            self.steps = s.tl_steps
            me = next((c for c in s.cars if c.get("me")), None)
            c = self.beh.corner_at(me["f"], ahead=0.01) if me and self.beh else None
            where = L(f" au virage {c}", f" at turn {c}") if c else ""
            k = max(1, int(getattr(s, "tl_per_point", 1) or 1))
            pts, mx = s.tl_steps / k, s.tl_per_penalty / k
            f = lambda x: str(int(x)) if x == int(x) else str(x).replace(".", ",")
            fe = lambda x: str(int(x)) if x == int(x) else str(x)
            pl = "s" if pts >= 2 else ""
            if s.tl_per_penalty and s.tl_steps >= s.tl_per_penalty:
                return  # c'est la pénalité : annoncée par tactics.Penalties
            if s.tl_per_penalty:
                left = mx - pts
                if left > 3:
                    say(
                        None,
                        L(
                            f"Limites de piste{where} : {f(pts)} point{pl} sur {f(mx)}.",
                            f"Track limits{where}: {fe(pts)} of {fe(mx)} points.",
                        ),
                    )
                    return
                tail = (
                    L("la prochaine, c'est la pénalité !", "next one is a penalty!")
                    if left <= 1
                    else L(
                        f"encore {f(left)} point{'s' if left >= 2 else ''} avant la pénalité.", f"{fe(left)} more points before a penalty."
                    )
                )
                say(
                    None,
                    L(
                        f"Limites de piste{where} : {f(pts)} point{pl} sur {f(mx)}, {tail}",
                        f"Track limits{where}: {fe(pts)} of {fe(mx)} points, {tail}",
                    ),
                    urgent=left <= 1,
                )
            else:
                say(
                    None,
                    L(f"Limites de piste{where} : {f(pts)} point{pl}.", f"Track limits{where}: {fe(pts)} point{'s' if pts != 1 else ''}."),
                )


# ======================================================================= 9. pneus et freins froids
CARBON = ("HYPER", "LMH", "LMDH", "LMP2", "GTE")  # freins carbone : ils chauffent beaucoup plus


class WarmUp:
    """Au départ de la course et à chaque sortie des stands : « pneus froids, freins froids »,
    puis « tout est en température, tu peux attaquer »."""

    TIMEOUT = 300.0  # s : si ça ne chauffe jamais (pluie, rythme lent), on n'insiste pas

    def __init__(self) -> None:
        self.key = None  # (circuit, session) : un seul départ par séance
        self.was_in_pits = None
        self.watch = None  # moment (temps de séance) où on surveille
        self.warned = False
        self.brake_peak = 0.0

    @staticmethod
    def limits(s) -> tuple[float, float]:
        opt = s.tyre_opt if 40 <= (s.tyre_opt or 0) <= 150 else 80.0
        c = (s.car_class or "").upper()
        # bas de la plage de fonctionnement : carbone ~400-800 °C, acier (GT3, LMP3) ~300-600 °C.
        # (avant : 250 / 180, et l'ingénieur disait « freins chauds » à 250 °C en Hypercar)
        brake = 400.0 if any(k in c for k in CARBON) else 300.0
        return min(opt - 20.0, 55.0), brake  # LMU vise ~90 °C mais roule vers 70 : froid = sous 55 °C

    def cold(self, s) -> tuple[bool, bool]:
        tyre_ok, brake_ok = self.limits(s)
        tyres = [t for t in s.tyre_temp if t > -50]
        brakes = [b for b in s.brake_temp[:2] if b > -50]  # freins avant : ceux qui comptent au premier virage
        # les freins refroidissent vite dans les lignes droites : on retient le pic atteint depuis le départ
        if brakes:
            self.brake_peak = max(self.brake_peak, sum(brakes) / len(brakes))
        tc = bool(tyres) and sum(tyres) / len(tyres) < tyre_ok
        bc = bool(brakes) and self.brake_peak < brake_ok
        return tc, bc

    def start(self, s) -> None:
        self.watch, self.warned, self.brake_peak = s.elapsed, False, 0.0

    def update(self, s, say) -> None:
        if not s.on_track or s.done:
            self.was_in_pits = None
            return
        key = (s.track, s.session_code)
        # départ de la course : tour de formation ou feu vert, au 1er tour
        if s.session == "course" and key != self.key and s.game_phase in (3, 4, 5) and s.laps_done == 0 and not s.in_pits:
            self.key = key
            self.start(s)
        # sortie des stands (ou du garage), dans n'importe quelle séance
        if self.was_in_pits and not s.in_pits:
            self.start(s)
        self.was_in_pits = s.in_pits
        if self.watch is None:
            return
        if s.elapsed < self.watch:
            self.watch = None
            return
        tc, bc = self.cold(s)
        since = s.elapsed - self.watch
        if self.warned and not tc and bc and since > 120:
            # pneus prêts mais freins qui restent tièdes (écopes très ouvertes, circuit peu freineur) : on le dit quand même
            self.watch = None
            say(
                None,
                L(
                    "Pneus en température, tu peux attaquer. Les freins restent un peu froids, prudence aux gros freinages.",
                    "Tyres are up to temperature, you can push. Brakes are still a bit cold, careful in the big braking zones.",
                ),
            )
            return
        if since > self.TIMEOUT:
            self.watch = None
            if self.warned and tc:
                say(
                    None,
                    L(
                        "Les pneus ont du mal à monter en température. Fais-les travailler un peu plus, prudence.",
                        "The tyres are struggling to warm up. Work them a bit harder, and stay careful.",
                    ),
                )
            return
        if not self.warned:
            self.warned = True
            if tc and bc:
                say(
                    None,
                    L(
                        "Attention, pneus froids et freins froids. Doucement au premier freinage.",
                        "Careful, cold tyres and cold brakes. Easy on the first braking zone.",
                    ),
                )
            elif tc:
                say(
                    None,
                    L(
                        "Attention, pneus froids. Fais-les monter en température avant d'attaquer.",
                        "Careful, cold tyres. Bring them up to temperature before you push.",
                    ),
                )
            elif bc:
                say(
                    None,
                    L(
                        "Attention, freins froids. Freine plus tôt les premiers virages.",
                        "Careful, cold brakes. Brake earlier for the first few corners.",
                    ),
                )
            else:
                self.watch = None  # déjà chaud : rien à dire
            return
        if not tc and not bc:
            self.watch = None
            if not any(b > -50 for b in s.brake_temp[:2]):  # jeu sans température de freins
                say(None, L("Pneus en température. Tu peux attaquer !", "Tyres are up to temperature. You can push now!"))
                return
            say(
                None,
                var(
                    "warm",
                    [
                        (
                            "Pneus et freins en température. C'est le moment d'attaquer !",
                            "Tyres and brakes are up to temperature. Go on, you can push now!",
                        ),
                        ("Tout est chaud, pneus et freins. À toi de jouer !", "Everything's warm, tyres and brakes. Over to you!"),
                        ("C'est bon, pneus et freins sont prêts. Tu peux pousser !", "All good, tyres and brakes are ready. You can push!"),
                    ],
                ),
            )


# ======================================================================= 10. voiture en piste
def car_label(car_class: str, car: str = "") -> str:
    """« LMP2, version ELMS » : la LMP2 existe en deux versions dans LMU."""
    from setups import series_tag

    name = class_name(car_class)
    t = series_tag(car_class, car)
    return L(f"{name}, version {t}", f"{name}, {t} version") if t else name


def car_sentence(car_class: str, car: str = "") -> str:
    if not car_class:
        return L(
            "Je ne vois pas encore ta voiture. Va au garage ou monte dans la voiture.",
            "I can't see your car yet. Go to the garage or get in the car.",
        )
    from setups import series_tag

    out = L(f"Tu es en {car_label(car_class, car)}.", f"You're in the {car_label(car_class, car)}.")
    t = series_tag(car_class, car)
    if t:
        out += L(
            f" Charge bien un setup fait pour la {class_name(car_class)} {t}.",
            f" Make sure you load a setup made for the {t} {class_name(car_class)}.",
        )
    return out


class CarInfo:
    """Dès que tu prends une voiture (au garage, avant de choisir le setup), Apex dit laquelle."""

    def __init__(self) -> None:
        self.key = None

    def update(self, s, say) -> None:
        if not s.connected or not s.car_class:
            return
        key = (s.track, s.car_class, s.car)
        if key == self.key:
            return
        first = self.key is None or self.key[:2] != key[:2]
        self.key = key
        if first:
            say(None, car_sentence(s.car_class, s.car))


# ======================================================================= 8. dégâts
class Damage:
    def __init__(self) -> None:
        self.dents = None
        self.flat = [False] * 4
        self.wheel_off = [False] * 4
        self.part_off = False
        self.wear = None  # dégâts lus dans l'interface de LMU (aéro, suspensions)
        self.repair = False
        self.choice = None  # choix du pilote à la radio : True / False / None (= Apex décide)
        self.all = False  # mécanique touchée : tout réparer
        self.choice_all = True  # « répare » à la radio : tout, sauf s'il dit « la carrosserie »
        self._fetching = False
        self._last_fetch = 0.0
        self._session = None

    def update(self, s, say) -> None:
        if not s.on_track:
            return
        key = (s.track, s.session_code)
        if key != self._session:  # nouvelle session : on repart d'une voiture neuve
            self._session = key
            self.repair, self.choice, self.wear, self.dents, self.all = False, None, None, None, False
        me = next((c for c in s.cars if c.get("me")), None)
        moving = me is not None and me.get("spd", 0) > 5 and not s.in_pits
        if self.dents is None or not moving:
            # au garage / au stand / voiture remise en piste : on prend les valeurs sans rien annoncer
            self.dents, self.flat, self.wheel_off, self.part_off = list(s.dents), list(s.flat), list(s.wheel_off), s.part_off
            if s.in_pits and s.pit_state == 3:
                self.repair, self.choice, self.all = False, None, False
            self._apply(s)
            return
        # carrosserie. Les « bosses » du jeu ne disent pas si la voiture est touchée : un frottement léger met une bosse
        # sans rien changer au comportement. Avec LMU on lit les vrais dégâts (aéro, suspensions) avant de parler.
        api = self._api_ok(s)
        if sum(s.dents) > sum(self.dents):
            again = time.monotonic() - getattr(self, "_contact_t", -1e9) < 10  # même accident : déjà annoncé
            self._contact_t = time.monotonic()
            worst = max(s.dents)
            if api:
                if not again:
                    self._check = (time.monotonic(), dict(self.wear or {}))  # verdict après lecture des dégâts réels
                    self._last_fetch = 0
            else:
                if not again and (s.game_phase == 8 or getattr(s, "finish_status", 0) == 1):
                    pass  # après le damier : plus d'arrêt, inutile de parler de réparation
                elif not again:
                    say(
                        None,
                        L("Contact ! ", "Contact! ")
                        + (
                            L(
                                "Gros dégâts à la carrosserie, on répare au prochain arrêt.",
                                "Heavy body damage, we'll fix it at the next stop.",
                            )
                            if worst >= 2
                            else L("Rien de grave, on continue.", "Nothing serious, carry on.")
                        ),
                        urgent=worst >= 2,
                    )
                if worst >= 2:
                    self.repair = True
        self.dents = [max(a, b) for a, b in zip(self.dents, s.dents)]  # pire niveau vu : pas de 2e alerte si ça oscille
        # crevaisons, roues
        for i in range(4):
            if s.flat[i] and not self.flat[i]:
                say(
                    None,
                    L(f"Crevaison {WHEEL_NAME(i)} ! Rentre au stand, doucement.", f"Puncture {WHEEL_NAME(i)}! Box, take it easy."),
                    urgent=True,
                )
                self.repair = self.all = True
            if s.wheel_off[i] and not self.wheel_off[i]:
                say(None, L(f"Roue {WHEEL_NAME(i)} perdue ! Rentre au stand.", f"Lost the {WHEEL_NAME(i)} wheel! Box now."), urgent=True)
                self.repair = self.all = True
        self.flat, self.wheel_off = list(s.flat), list(s.wheel_off)
        if s.part_off and not self.part_off:
            say(None, L("Une pièce s'est détachée de la voiture.", "A part has come off the car."), urgent=True)
        self.part_off = s.part_off
        if s.in_pits and s.pit_state == 3:
            self.repair, self.choice, self.all = False, None, False  # arrêté au stand : on considère que c'est réglé
        self._poll_api(say)
        self._verdict(say)
        self._apply(s)

    def _api_ok(self, s) -> bool:
        """Dégâts réels lisibles (LMU sous Windows, interface déjà lue au moins une fois)."""
        return getattr(s, "game", "lmu") == "lmu" and sys.platform == "win32" and self.wear is not None

    def _verdict(self, say) -> None:
        """Après un contact : une fois les dégâts relus (ou 6 s plus tard), dire « rien de cassé » si c'est le cas."""
        chk = getattr(self, "_check", None)
        if not chk:
            return
        t0, before = chk
        fresh = self._last_fetch > t0 and not self._fetching
        if not fresh and time.monotonic() - t0 < 6:
            return
        self._check = None
        if getattr(self, "_reported", 0) > t0:
            return  # _fetch a déjà annoncé des dégâts aéro / suspension
        if time.monotonic() - getattr(self, "_light_said", -99) < 20:
            return  # déjà dit pour ce contact (deux touches rapprochées = un seul message)
        self._light_said = time.monotonic()
        say(None, L("Contact léger, rien de grave. On continue.", "Light contact, nothing serious. Carry on."))

    def _apply(self, s) -> None:
        # plus aucun dégât lisible (voiture réparée ou remise à neuf) : plus rien à réparer
        if self.repair and self.wear is not None and not any(s.flat) and not any(s.wheel_off) and max(s.dents or [0]) == 0:
            aero = self.wear.get("aero") or 0
            susp = [v for v in (self.wear.get("susp") or []) if isinstance(v, (int, float))]
            if aero < 0.05 and all(v < 0.05 for v in susp):
                self.repair = self.all = False
        s.repair = self.repair if self.choice is None else self.choice
        s.no_repair = self.choice is False
        s.repair_all = s.repair and (self.choice_all if self.choice is True else self.all)

    def _poll_api(self, say) -> None:
        if sys.platform != "win32" or self._fetching or time.monotonic() - self._last_fetch < 20:
            return
        self._last_fetch = time.monotonic()
        self._fetching = True
        threading.Thread(target=self._fetch, args=(say,), daemon=True).start()

    def _fetch(self, say) -> None:
        try:
            j = lmu_get("/rest/garage/UIScreen/RepairAndRefuel")
            w = (j or {}).get("wearables") or {}
            aero = (w.get("body") or {}).get("aero")
            if aero is not None:
                aero = max(0.0, min(1.0, float(aero)))  # LMU peut dépasser 100 % après un gros choc
            susp = w.get("suspension") or []
            new = {"aero": aero, "susp": susp[:4]}
            old = self.wear
            self.wear = new
            if old is None:
                return
            if aero is not None and (old.get("aero") or 0) + 0.05 < aero and aero >= 0.10:  # sous 10 % : négligeable
                self._reported = time.monotonic()
                say(
                    None,
                    L(f"Aéro endommagé à {aero * 100:.0f} %.", f"Aero damaged {aero * 100:.0f} %.")
                    + (L(" On répare au prochain arrêt.", " We'll fix it at the next stop.") if aero > 0.15 else ""),
                )
                if aero > 0.15:
                    self.repair = True
            for i, v in enumerate(susp[:4]):
                o = (old.get("susp") or [0, 0, 0, 0])[i] if old.get("susp") else 0
                if isinstance(v, (int, float)) and v > (o or 0) + 0.05 and v >= 0.10:
                    self._reported = time.monotonic()
                    say(
                        None,
                        L(
                            f"Suspension {WHEEL_NAME(i)} touchée à {v * 100:.0f} %. Attention au comportement.",
                            f"{WHEEL_NAME(i).capitalize()} suspension damaged {v * 100:.0f} %. Watch the handling.",
                        ),
                    )
                    if v > 0.15:
                        self.repair = self.all = True
        except Exception:
            pass
        finally:
            self._fetching = False


# ======================================================================= 5. météo
_OPENER = urllib.request.build_opener(urllib.request.ProxyHandler({}))


def lmu_get(path: str):
    with _OPENER.open("http://localhost:6397" + path, timeout=2) as r:
        return json.loads(r.read().decode("utf-8", "replace"))


SKY_FR = [
    "dégagé",
    "quelques nuages",
    "nuageux",
    "couvert",
    "très couvert",
    "bruine",
    "pluie légère",
    "pluie",
    "forte pluie",
    "orage",
    "déluge",
]
SKY_EN = ["clear", "few clouds", "cloudy", "overcast", "heavy overcast", "drizzle", "light rain", "rain", "heavy rain", "storm", "downpour"]


class Weather:
    NODES = ["START", "NODE_25", "NODE_50", "NODE_75", "FINISH"]

    LAST = None  # instance en cours, lue par questions.py (« il va pleuvoir ? »)

    def __init__(self, demo: bool = False) -> None:
        Weather.LAST = self
        self.demo = demo
        self.forecast = []  # [{"at": 0..1, "rain": 0..1, "sky": int, "temp": °C}]
        self.said = set()
        self._fetching = False
        self._last = 0.0

    def update(self, s, say) -> None:
        if not s.on_track:
            return
        if getattr(s, "game", "lmu") != "lmu":  # prévisions lues dans LMU seulement
            self.forecast = []
            self._track_temp(s, say)
            return
        if self.demo and not self.forecast:
            self.forecast = [
                {"at": 0.0, "rain": 0.0, "sky": 1, "temp": 21},
                {"at": 0.25, "rain": 0.3, "sky": 3, "temp": 20},
                {"at": 0.5, "rain": 0.8, "sky": 7, "temp": 18},
                {"at": 0.75, "rain": 0.4, "sky": 4, "temp": 18},
                {"at": 1.0, "rain": 0.1, "sky": 2, "temp": 19},
            ]
        elif not self.demo and not self._fetching and time.monotonic() - self._last > 60 and sys.platform == "win32":
            self._last = time.monotonic()
            self._fetching = True
            threading.Thread(target=self._fetch, args=(s.session_code,), daemon=True).start()
        self._announce(s, say)

    def _track_temp(self, s, say) -> None:
        """Jeux sans prévisions (AC EVO) : on suit la température de la piste, qui change le grip."""
        tt = getattr(s, "track_temp", None)
        if not tt or tt < -20 or tt > 80:
            return
        key = (s.track, s.session_code)
        if getattr(self, "_tt_key", None) != key:
            self._tt_key, self._tt_ref, self._tt_t0 = key, None, time.monotonic()
            return
        if self._tt_ref is None:
            if time.monotonic() - self._tt_t0 > 60:  # la valeur se stabilise au début de la séance
                self._tt_ref = tt
            return
        d = tt - self._tt_ref
        if abs(d) >= 5:
            self._tt_ref = tt
            if d < 0:
                say(
                    None,
                    L(
                        f"La piste se refroidit : {tt:.0f} degrés, {abs(d):.0f} de moins. Un peu moins de grip, attention aux freinages.",
                        f"The track is cooling down: {tt:.0f} degrees, {abs(d):.0f} less. A bit less grip, careful under braking.",
                    ),
                )
            else:
                say(
                    None,
                    L(
                        f"La piste chauffe : {tt:.0f} degrés, {d:.0f} de plus. Surveille tes pneus.",
                        f"The track is heating up: {tt:.0f} degrees, {d:.0f} more. Keep an eye on your tyres.",
                    ),
                )

    def _fetch(self, code: int) -> None:
        try:
            # 1) prévisions de la session en cours (écran Réparation/Ravitaillement de LMU)
            try:
                nodes = ((lmu_get("/rest/garage/UIScreen/RepairAndRefuel") or {}).get("weatherForecast") or {}).get("nodes") or {}
                rain, sky, temp = nodes.get("RainChance") or [], nodes.get("Sky") or [], nodes.get("Temperature") or []
                if rain and sky:
                    n = min(len(rain), len(sky))
                    self.forecast = [
                        {
                            "at": i / max(1, n - 1),
                            "rain": (rain[i] or 0) / 100,
                            "sky": int(sky[i] or 0),
                            "temp": temp[i] if i < len(temp) else None,
                        }
                        for i in range(n)
                    ]
                    return
            except Exception:
                pass
            # 2) sinon, prévisions générales par type de session
            key = "PRACTICE" if code <= 4 else "QUALIFY" if code <= 8 else "RACE"
            j = lmu_get("/rest/sessions/weather") or {}
            sess = j.get(key) or {}
            out = []
            for i, name in enumerate(self.NODES):
                n = sess.get(name)
                if not n:
                    continue
                val = lambda k: (n.get(k) or {}).get("currentValue")
                out.append(
                    {
                        "at": i / 4,
                        "rain": (val("WNV_RAIN_CHANCE") or 0) / 100,
                        "sky": int(val("WNV_SKY") or 0),
                        "temp": val("WNV_TEMPERATURE"),
                    }
                )
            if out:
                self.forecast = out
        except Exception:
            pass
        finally:
            self._fetching = False

    @classmethod
    def session_forecast(cls, which: str) -> list:
        """Prévisions d'une autre séance (PRACTICE / QUALIFY / RACE), lues dans LMU."""
        try:
            sess = (lmu_get("/rest/sessions/weather") or {}).get(which) or {}
        except Exception:
            return []
        out = []
        for i, name in enumerate(cls.NODES):
            n = sess.get(name)
            if not n:
                continue
            val = lambda k: (n.get(k) or {}).get("currentValue")
            out.append(
                {"at": i / 4, "rain": (val("WNV_RAIN_CHANCE") or 0) / 100, "sky": int(val("WNV_SKY") or 0), "temp": val("WNV_TEMPERATURE")}
            )
        return out

    def _announce(self, s, say) -> None:
        if not self.forecast or s.time_left is None:
            return
        total = s.elapsed + s.time_left
        if total <= 0:
            return
        now = s.elapsed / total
        raining = s.raining > 0.1
        for n in self.forecast:
            mins = (n["at"] - now) * total / 60
            if not (2 <= mins <= 20):
                continue
            key = (round(n["at"], 2), "rain" if n["rain"] >= 0.5 else "dry")
            if key in self.said:
                continue
            if not raining and n["rain"] >= 0.5:
                self.said.add(key)
                say(
                    None,
                    L(
                        f"Météo : pluie probable dans environ {mins:.0f} minutes, {n['rain'] * 100:.0f} % de risque.",
                        f"Weather: rain likely in about {mins:.0f} minutes, {n['rain'] * 100:.0f} % chance.",
                    ),
                )
            elif raining and n["rain"] < 0.2 and n["sky"] <= 3:
                self.said.add(key)
                say(
                    None,
                    L(f"Météo : éclaircie prévue dans environ {mins:.0f} minutes.", f"Weather: drying up in about {mins:.0f} minutes."),
                )

    def ui(self, s) -> list:
        if not self.forecast or s.time_left is None:
            return []
        total = s.elapsed + s.time_left
        out = []
        for n in self.forecast:
            mins = (n["at"] * total - s.elapsed) / 60
            if mins >= -1:
                out.append(
                    {
                        "mins": round(mins),
                        "rain": round(n["rain"] * 100),
                        "sky": L("|".join(SKY_FR), "|".join(SKY_EN)).split("|")[max(0, min(10, n["sky"]))],
                    }
                )
        return out[:4]


# ======================================================================= 13. voie des stands
class PitLane:
    """Limiteur oublié à l'entrée des stands, et trafic qui arrive quand tu ressors.
    Le point de sortie de chaque circuit est appris à la première sortie (stands.json)."""

    LIMIT = 17.0  # m/s (~60 km/h) : au-dessus, le limiteur aurait dû être mis

    def __init__(self) -> None:
        try:
            from paths import DATA

            self.file = DATA / "stands.json"
            self.exits = json.loads(self.file.read_text(encoding="utf-8"))
        except Exception:
            self.file, self.exits = None, {}
        self.was_in = False
        self._reset(0.0)

    def _reset(self, now: float) -> None:
        self.t_in, self.lim1, self.lim2, self.stopped, self.exit_said = now, False, False, False, False

    def _save(self) -> None:
        if self.file:
            try:
                self.file.write_text(json.dumps(self.exits, indent=1, ensure_ascii=False), encoding="utf-8")
            except Exception:
                pass

    def update(self, s, say) -> None:
        if not s.on_track or not s.track or not s.track_len:
            self.was_in = False
            return
        me = next((c for c in s.cars if c.get("me")), None)
        if not me:
            return
        now = time.monotonic()
        if s.in_pits and not self.was_in:
            self._reset(now)
        if not s.in_pits and self.was_in and self.stopped:
            self.exits[s.track] = round(me["f"], 4)  # fin de la voie des stands : on la retient
            self._save()
        self.was_in = s.in_pits
        if not s.in_pits:
            return
        if s.speed < 1.0:
            self.stopped = True
        # 1) limiteur
        if not self.stopped and s.limiter is False and s.speed > self.LIMIT:
            dt = now - self.t_in
            if dt > 1.0 and not self.lim1:
                self.lim1 = True
                say(None, L("Limiteur !", "Pit limiter!"), urgent=True)
            elif dt > 5.0 and not self.lim2:
                self.lim2 = True
                say(None, L("Limiteur, tu vas prendre une pénalité !", "Pit limiter, you'll get a penalty!"), urgent=True)
        # 2) sortie des stands
        if self.stopped and not self.exit_said and s.speed > 5.0 and s.session != "qualif":
            self._exit(s, me, say)

    def _exit(self, s, me, say) -> None:
        L_len = s.track_len
        f_exit = self.exits.get(s.track)
        threats = []
        if f_exit is not None:
            d = ((f_exit - me["f"]) % 1) * L_len
            if d > 0.3 * L_len:
                return  # pas encore dans la voie de sortie
            my_eta = d / max(s.speed, 12.0)
            if my_eta > 8.0:
                return  # on prévient à quelques secondes de la sortie
            for c in s.cars:
                if c.get("me") or c.get("pits") or c.get("spd", 0) < 20:
                    continue
                eta = ((f_exit - c["f"]) % 1) * L_len / c["spd"]
                if -1.0 < eta - my_eta < 3.0:
                    threats.append(c)
        else:
            # circuit pas encore connu : on regarde juste ce qui arrive derrière au moment où tu repars
            for c in s.cars:
                if c.get("me") or c.get("pits") or c.get("spd", 0) < 20:
                    continue
                if ((me["f"] - c["f"]) % 1) * L_len / c["spd"] < 6.0:
                    threats.append(c)
        self.exit_said = True
        if len(threats) == 1:
            name = class_name(threats[0]["cls"])
            say(
                None,
                L(f"Attention en sortie, {name} qui arrive, reste sur ta ligne.", f"Careful on exit, {name} coming, hold your line."),
                urgent=True,
            )
        elif threats:
            say(
                None,
                L(
                    f"Attention en sortie, {len(threats)} voitures qui arrivent, reste sur ta ligne.",
                    f"Careful on exit, {len(threats)} cars coming, hold your line.",
                ),
                urgent=True,
            )
        elif f_exit is not None:
            say(None, L("Sortie des stands dégagée.", "Pit exit is clear."))
