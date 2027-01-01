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
from types import SimpleNamespace

from i18n import L, dec
from phrases import persona

L_ = L

# encouragements : Oui ("normal") ou Non ("discret"). L'ancien « motivant » (trop bavard, 08/12) devient « normal »
ENCOURAGE = "normal"


def set_encourage(level: str) -> None:
    global ENCOURAGE
    ENCOURAGE = "discret" if level in ("discret", "non", "off") else "normal"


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
    GHOST_SIDE, GHOST_ALONG = 0.9, 2.0  # m : centre d'une autre voiture dans la tienne = fantôme
    GHOST_PAUSE = 180.0  # s sans spotter après un fantôme
    CLEAR_DELAY = 0.8  # s : voie libre depuis 0,8 s avant de dire « dégagé » (29/12, Laurent : 1,2 s, « libre » trop tard)
    CONFIRM = 0.2  # s : la voiture doit rester à côté un instant (0,35 s : annonces trop tardives)
    SAME_SIDE_GAP = 4.0  # s : on ne répète pas le même côté trop vite
    CLEAR_SAY = (
        0.4  # s (29/12 : 1,0 s, trop tard) : « c'est libre » dit seulement si personne n'arrive juste après (15/12 : un « libre » entre
    )
    #                    chaque voiture quand plusieurs voitures te doublent à la suite, c'était trop)
    CLEAR_MIN_BUSY = 2.5  # s : après un dépassement rapide, pas de « libre » (15/12 : encore trop de « libre »).
    #                       On le dit après une voiture restée à côté longtemps, ou après « des deux côtés ».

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
        # 28/12 (joueur) : plus de coupure en qualif. 29/12 (Laurent, LMU) : en qualif les autres voitures sont souvent
        # des fantômes (on passe à travers) et le spotter parlait pour rien : de nouveau coupé en qualif.
        if not m or not self.enabled or ("lr" not in m and getattr(self, "session", "") == "qualif"):
            return  # (iRacing dit lui-même s'il y a une vraie voiture à côté : pas concerné)
        now = time.monotonic()
        if now < getattr(self, "ghost_until", 0.0):
            return  # une voiture vient de passer à travers la tienne : ce sont des fantômes, on se tait un moment
        if "lr" in m:  # iRacing dit directement s'il y a une voiture à gauche / à droite
            lr = m["lr"]
            if m.get("speed", 99) < 8:
                self._set(False, False, now, quiet=True)
                return
            if not getattr(self, "_ir_fast", False):
                # 26/12 (joueur iRacing) : « libre » annoncé trop tard. Ces délais servent à LMU, où Apex calcule
                # lui-même la position des voitures ; iRacing dit déjà quand c'est libre
                self._ir_fast = True
                self.CLEAR_DELAY, self.CLEAR_SAY, self.CONFIRM, self.CLEAR_MIN_BUSY = 0.3, 0.3, 0.1, 1.5
            left, right = lr in (2, 4, 5), lr in (3, 4, 6)
            self.two = "left" if lr == 5 else "right" if lr == 6 else None
            self._sides(left, right, now)
            return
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
            if abs(side) < self.GHOST_SIDE and abs(along) < self.GHOST_ALONG:
                # au milieu de ta voiture : impossible pour une vraie voiture, c'est un fantôme (essais en ligne)
                if now >= getattr(self, "ghost_until", 0.0):
                    print("  Spotter : voiture fantôme (elle passe à travers la tienne), spotter en pause 3 minutes")
                self.ghost_until = now + self.GHOST_PAUSE
                self._set(False, False, now, quiet=True)
                return
            clen = self.CAR_LEN_KEEP if keep else self.CAR_LEN
            smax = self.SIDE_MAX_KEEP if keep else self.SIDE_MAX
            if abs(along) < clen and self.SIDE_MIN < abs(side) < smax:
                if side > 0:
                    left = True
                else:
                    right = True
        self._sides(left, right, now)

    def _sides(self, left: bool, right: bool, now: float) -> None:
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
        two = getattr(self, "two", None)
        if two and state == two:
            state += "2"  # iRacing : deux voitures du même côté
        pend = getattr(self, "clear_at", None)
        if pend is not None:
            if quiet or state != "clear":
                self.clear_at = None  # une autre voiture arrive (ou tu ralentis) : pas de « libre »
            elif now - pend >= self.CLEAR_SAY:
                self.clear_at = None
                if now - self.last_said.get("clear", -99) >= self.SAME_SIDE_GAP:
                    self.last_said["clear"] = now
                    self._announce("clear", L("C'est libre !", "Clear."))
        if state != "clear" and self.state == "clear" and now - getattr(self, "clear_since", -99) > 1.5:
            self.busy_since, self.was_both = now, False  # (une voiture qui suit la précédente : même « groupe »)
        if state == "both":
            self.was_both = True
        if state == "clear" and self.state != "clear" and not quiet:
            self.clear_since = now
            busy = now - getattr(self, "busy_since", now)
            if busy >= self.CLEAR_MIN_BUSY or getattr(self, "was_both", False):
                self.clear_at = now  # « libre » un peu plus tard, si personne n'arrive entre-temps
            self.state, self.left, self.right = state, left, right
            return
        if state != self.state and not quiet:
            msg = {
                "both": L("Des deux côtés !", "Three wide!"),
                "left": L("À gauche !", "Car left!"),
                "right": L("À droite !", "Car right!"),
                "clear": L("C'est libre !", "Clear."),
                "left2": L("Deux à gauche !", "Two cars left!"),
                "right2": L("Deux à droite !", "Two cars right!"),
            }[state]
            # pas deux fois la même annonce en quelques secondes ; « dégagé » seulement après une vraie annonce
            if now - self.last_said.get(state, -99) >= self.SAME_SIDE_GAP and (state != "clear" or self.state != "clear"):
                self.last_said[state] = now
                self._announce(state, msg)
        self.state, self.left, self.right = state, left, right

    def _announce(self, state: str, msg: str) -> None:
        """La voix (« à gauche ! ») ou des bips du côté de la voiture, au choix du pilote (17/12)."""
        import annonces

        if annonces.get("spotter_son") == "bips" and hasattr(self.voice, "spot_beep"):
            if state == "clear":
                return  # en bips, le silence veut dire « libre » (17/12, Laurent : le bip « libre » en trop)
            self.voice.spot_beep(state)
            print(f"  [spotter] bip {state}")
        else:
            self.voice.say(msg, spot=True)


# ======================================================================= 2. trafic
SLOWER_EVERY = 120.0  # s entre deux annonces « voiture plus lente devant » (29/12 : 4 min, trop rare)


class Traffic:
    GLOBAL_GAP = 30.0  # s : pas plus d'une annonce de trafic toutes les 30 s

    CATCH_WINDOW = (18.0, 32.0)  # s : on prévient environ 30 s avant de rattraper une voiture plus lente

    def __init__(self, behavior=None) -> None:
        self.beh = behavior
        self.said = {}  # (id, type) -> heure
        self.prev_gap = {}
        self.last = -999.0

    def update(self, s, plan, say) -> None:
        # 28/12 (joueur) : aussi en essais et en qualif (multiclasse : les protos arrivent sur les GT pareil)
        # 30/12 (Laurent, Le Mans) : plus rien après le damier (« Hypercar dans tes roues » pendant le tour de retour)
        if not s.on_track or s.in_pits or not s.track_len or getattr(s, "done", False):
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
    # 27/12 (joueur, LMP2 / LMP3 / GT3) : « les drapeaux bleus pas bien annoncés ; sur un autre ingé, un peu plus tôt
    # et aussi quand il y a plus d'une voiture : 3 LMP2 arrivent à 10 secondes, puis de nouveau à 2 secondes ».
    # Une 1re annonce plus tôt qui compte les voitures du groupe, puis une 2e courte quand elles sont dans tes roues.
    BLUE_GAP = 7.0
    BLUE_GAP_PROTO_ON_GT = 10.0
    CLOSE_GAP = 2.0  # 2e annonce : « ils sont là »
    CLOSE_EVERY = 30.0  # s entre deux « ils sont là »
    CLOSE_AGAIN = 120.0  # s avant de redire « ils sont là » pour la même voiture
    BLUE_EVERY = 8.0  # s entre deux annonces « derrière » (indépendant des annonces de trafic devant)
    CLASS_EVERY = 45.0  # s entre deux « <catégorie plus rapide> qui arrive derrière » (avant : 180 s, trop peu)

    def _faster_behind(self, s, me, pace, mine, speed, now, say) -> None:
        Lm = s.track_len
        my_name = class_name(me.get("cls", ""))
        gt_me = my_name in ("GT3", "GTE")
        my_laps = me.get("laps")
        cands = []
        close = []
        near = {}  # catégorie -> voitures plus rapides dans les 12 s derrière toi (pour compter le groupe)
        tight = {}  # catégorie -> nombre de voitures plus rapides dans les 4 s
        for c in s.cars:
            if c.get("me") or c.get("pits") or c.get("dnf"):
                continue
            if c["c"] != me["c"]:
                if c["c"] not in pace or pace[c["c"]] - mine >= -0.02 * mine:
                    continue  # pas une catégorie nettement plus rapide
                lapping = False
            else:
                # même catégorie : seulement une voiture qui va te prendre un tour (en course : ailleurs, les tours
                # de chacun ne veulent rien dire)
                if s.session != "course" or my_laps is None or c.get("laps") is None or c["laps"] - my_laps < 0.5:
                    continue
                lapping = True
            gap = ((me["f"] - c["f"]) % 1) * Lm / speed  # secondes derrière toi
            key = (c["id"], "back")
            prev = self.prev_gap.get(key)
            self.prev_gap[key] = gap
            proto = class_name(c.get("cls", "")) in ("Hypercar", "LMP2", "LMP3")
            limit = self.BLUE_GAP_PROTO_ON_GT if (gt_me and proto) else self.BLUE_GAP
            if not lapping and gap < limit + 3:
                near.setdefault(c["c"], []).append(c)
                if gap < 4.0:
                    tight[c["c"]] = tight.get(c["c"], 0) + 1
            if prev is not None and gap <= self.CLOSE_GAP < prev and gap > 0.3 and prev - gap < 3:
                close.append((gap, c, lapping))
            if prev is None or not (gap <= limit < prev) or gap < 0.8 or prev - gap > 3:
                continue  # pas en train de franchir la limite (ou saut : tour bouclé)
            if now - self.said.get(key, -999) < 90:
                continue
            cands.append((gap, c, key, lapping))
        # 30/12 (Laurent, Le Mans) : « Les 2 Hypercar sont là » 3 fois de suite pour les mêmes voitures. Une seule fois
        # par voiture (2 min), et au moins 30 s entre deux « ils sont là ».
        said_close = self.__dict__.setdefault("said_close", {})
        close = [x for x in close if now - said_close.get(x[1]["id"], -999) > self.CLOSE_AGAIN]
        if close and now - getattr(self, "close_last", -999) > self.CLOSE_EVERY and not cands:
            gap, c, lapping = min(close, key=lambda x: x[0])
            for o in [x[1] for x in close if x[1]["c"] == c["c"]] + [c]:
                said_close[o["id"]] = now
            self.close_last = self.blue_last = now
            n = 1 if lapping else max(1, tight.get(c["c"], 1))
            name = class_name(c.get("cls", ""))
            if lapping:
                msg = L_("Il est dans tes roues, laisse-le passer.", "He's right behind you, let him through.")
            elif n > 1:
                msg = L_(f"Les {n} {name} sont là, garde ta ligne.", f"The {n} {name} cars are here, hold your line.")
            else:
                msg = L_(f"{name} dans tes roues, garde ta ligne.", f"{name} right behind, hold your line.")
            say(None, msg, urgent=True)
            return
        if not cands or now - getattr(self, "blue_last", -999) < self.BLUE_EVERY:
            return
        cands.sort(key=lambda x: x[0])
        gap, c, key, lapping = cands[0]
        group = [x for x in cands if x[1]["c"] == c["c"]]
        for x in group:
            self.said[x[2]] = now
        if not lapping:
            # tout le groupe de cette catégorie dans les secondes qui suivent, pas seulement ceux qui passent la limite
            ids = {x[1]["id"] for x in group}
            for o in near.get(c["c"], []):
                if o["id"] not in ids:
                    group.append((None, o, (o["id"], "back"), False))
                    self.said[(o["id"], "back")] = now
        self.blue_last = now
        name = class_name(c.get("cls", ""))
        secs = int(round(gap))
        if lapping and now - getattr(self, "lap_call", -999) < 150:
            return  # déjà prévenu il y a peu qu'une voiture de ta catégorie te prend un tour : pas en boucle
        if not lapping:
            # 20/12 (6 h en LMP2) : « Hypercar qui arrive derrière, 5 secondes » 66 fois. Un ingénieur prévient, puis
            # laisse le pilote gérer : une annonce par catégorie plus rapide toutes les 3 minutes au plus.
            calls = self.__dict__.setdefault("class_call", {})
            if now - calls.get(c["c"], -999) < self.CLASS_EVERY:
                return
            calls[c["c"]] = now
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

    def info(self, s=None) -> str:
        """« Il y a beaucoup de trafic ? » : les voitures plus lentes devant, dans les 20 prochaines secondes."""
        t, slow = getattr(self, "slow_now", (None, []))
        if t is None or time.monotonic() - t > 5:
            return L(
                "Je n'ai pas de trafic à te signaler pour l'instant.",
                "Nothing to report on traffic right now.",
            )
        if not slow:
            return L(
                "Pas de voiture plus lente devant dans les 20 prochaines secondes, la piste est libre.",
                "No slower car ahead in the next 20 seconds, clear track.",
            )
        g, name = slow[0]
        secs = max(1, int(round(g)))
        first = L(f"Prochaine voiture plus lente : une {name}, à {secs} secondes.", f"Next slower car: a {name}, {secs} seconds ahead.")
        if len(slow) == 1:
            return first + L(" C'est la seule dans les 20 prochaines secondes.", " The only one in the next 20 seconds.")
        return first + L(
            f" {len(slow)} voitures plus lentes dans les 20 prochaines secondes.",
            f" {len(slow)} slower cars in the next 20 seconds.",
        )

    # 29/12 (Laurent) : pas assez d'infos sur les voitures lentes. En plus de l'annonce 30 s avant (rare, prédite),
    # une phrase courte quand tu arrives vraiment dessus : « Attention, GT3 plus lente devant. »
    CLOSE_CATCH = (2.0, 10.0)  # s avant de la rattraper (mesuré)
    CLOSE_EVERY = 40.0  # s entre deux « attention, plus lente devant »

    def _slower_close(self, slow, hist, v_me, now, say) -> bool:
        if now - getattr(self, "last_close", -999.0) < self.CLOSE_EVERY:
            return False
        said_close = getattr(self, "said_close", None)
        if said_close is None:
            said_close = self.said_close = {}
        for gap, _prev, c, key in slow:
            if now - self.said.get(key, -999) < 60 or now - said_close.get(key, -999) < 120:
                continue  # déjà annoncée il y a peu
            h = hist.get(key) or []
            old = next(((t0, d0) for t0, d0 in h if now - t0 <= 20), None)
            if not old or now - old[0] < 4:
                continue
            meas = (old[1] - h[-1][1]) / (now - old[0])  # m/s gagnés sur elle, mesurés
            if meas < 1.0:
                continue
            t = gap * v_me / meas
            if not (self.CLOSE_CATCH[0] < t < self.CLOSE_CATCH[1]):
                continue
            group = [x for x in slow if x[2]["c"] == c["c"] and 0 <= x[0] - gap < 2.0]
            for x in group:
                said_close[x[3]] = now
            self.last_close = now
            name = class_name(c["cls"])
            n = len(group)
            if n > 1:
                msg = L_(f"Attention, {n} {name} plus lentes devant.", f"Careful, {n} slower {name} cars ahead.")
            else:
                msg = L_(f"Attention, {name} plus lente devant.", f"Careful, slower {name} ahead.")
            say(None, msg)
            return True
        return False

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
        self.slow_now = (now, [(g, class_name(c["cls"])) for g, _, c, _ in slow])  # pour « il y a du trafic ? »
        import annonces

        if not annonces.get("trafic", True):
            return
        if self._slower_close(slow, hist, v_me, now, say):
            return
        # en multiclasse, on double sans arrêt : 61 annonces en 1 h à Daytona (28/11). Normal : 1 toutes les 75 s au plus
        # Le style « motivant » ne doit pas multiplier le trafic : 45 annonces en 1 h à Fuji (06/12, motivant à 30 s)
        # 08/12 : encore ~35 annonces en 1 h à Fuji avec 120 s, passé à 4 min. 29/12 (Laurent, LMP2 à Indianapolis) :
        # plusieurs voitures lentes rattrapées sans annonce, on revient à 2 minutes au plus
        gap_min = SLOWER_EVERY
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
        # tendance (on se rapproche, il s'échappe…) : 1 tour sur 4, le point sur les écarts 1 tour sur 8
        every = 1 if mode == "chaque" else 4  # « de temps en temps » : vraiment de temps en temps (08/12)
        msg = None
        if self.count % every == 0:
            msg = self._ahead_msg() or self._behind_msg()
        # sinon, un simple point sur les écarts de temps en temps
        point_every = 1 if mode == "chaque" else 8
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
        if abs(rate) > 3.0:
            # plus de 3 s par tour : arrêt aux stands, dégâts ou sortie, pas une vraie tendance
            # (11/12, Watkins Glen : « P39 prend le large, 9 secondes par tour » avec l'aéro abîmé)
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
        if rate is None or gap > 15 or abs(rate) > 3.0:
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
            RACE.update(start=None, t0=None)  # nouvelle course : on oublie la grille de la précédente
        if s.in_pits:
            self.pit_t = s.elapsed
        if self.start is None:
            if s.laps_done == 0:
                # AC EVO ne donne pas la place sur la grille (il dit P1 à tout le monde avant le départ) :
                # on ne compare pas avec le départ, on donne juste la place après le 1er tour
                self.start = 0 if getattr(s, "game", "lmu") == "acevo" else pos  # AMS2 donne bien la grille
                self.t0 = time.monotonic()
                RACE["start"], RACE["t0"] = self.start, self.t0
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
        if diff > 3:
            return  # gros gain d'un coup : arrêts des autres… pas un vrai dépassement
        # 27/12 (Laurent, AC EVO) : P5, contact, P9 sans rien dire, puis « Une place de plus, tu es P8 ». Une grosse
        # perte (tête-à-queue, contact) est bien réelle : on la dit, sinon le gain d'après sonne faux
        me_cls = next((c.get("cls") for c in (s.cars or []) if c.get("me")), None)
        boxing = sum(1 for c in (s.cars or []) if not c.get("me") and c.get("pits") and c.get("cls") == me_cls)
        if diff > 1 and boxing >= diff:
            # 27/12 (Laurent, Monza) : « 3 places de plus, tu es P4 » pendant que les autres s'arrêtaient, puis P13
            # après ton arrêt. Ces places-là ne comptent pas (et un joueur : « il se trompe dans le classement »)
            return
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
                last = getattr(self, "_reprise", None)
                self._reprise = (pos, who, how, s.elapsed)
                if last and last[:3] == (pos, who, how) and s.elapsed - last[3] < 120:
                    # 27/12 (journal d'un joueur, LMU) : « Tu récupères une place, Szydlo, qui était devant toi, est en
                    # difficulté. Tu es P13. » dit deux fois de suite : la place avait bougé d'un cran puis était revenue
                    return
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
                pep = persona(
                    "pass",
                    [("Bien joué !", "Nice one!"), ("Superbe dépassement !", "Great move!"), ("Continue !", "Keep going!")],
                    chaleureux=[
                        ("Magnifique dépassement, bravo !", "Beautiful move, well done!"),
                        ("Superbe, tu l'as bien préparé !", "Superb, you set that up nicely!"),
                    ],
                    taquin=[
                        ("Et hop, un de moins !", "And that's one less!"),
                        ("Il ne t'a même pas vu arriver.", "He never saw you coming."),
                    ],
                )
            else:  # on ne sait pas comment (pas de nom, plusieurs places) : pas de « dépassement »
                pep = persona(
                    "up",
                    [
                        ("Bien joué !", "Nice one!"),
                        ("Continue !", "Keep going!"),
                        ("C'est bien, garde ce rythme.", "Good, keep this pace."),
                    ],
                    chaleureux=[
                        ("Super, continue comme ça !", "Great, keep it up!"),
                        ("C'est un plaisir de te voir remonter.", "Love seeing you climb."),
                    ],
                    taquin=[("Je prends, merci !", "I'll take it, thanks!"), ("Ça monte, ça monte !", "Up we go!")],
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
                + persona(
                    "down",
                    [
                        ("Accroche-toi, on va la reprendre.", "Hang on, we'll get it back."),
                        ("Pas grave, reste concentré.", "No worries, stay focused."),
                        ("Respire, la course est longue.", "Breathe, it's a long race."),
                    ],
                    chaleureux=[
                        ("Ce n'est rien, tu vas la reprendre.", "It's nothing, you'll get it back."),
                        ("On garde le moral, la course est longue.", "Chin up, it's a long race."),
                    ],
                    taquin=[
                        ("Il te l'a empruntée, on va la récupérer.", "He borrowed it, we'll take it back."),
                        ("Laisse-le croire qu'il est plus rapide.", "Let him think he's quicker."),
                    ],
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
                msg += " " + persona(
                    "start_up",
                    [
                        ("Superbe !", "Superb!"),
                        ("Continue comme ça !", "Keep it up!"),
                        ("Excellent premier tour !", "Excellent first lap!"),
                    ],
                    chaleureux=[
                        ("Magnifique départ, bravo !", "Beautiful start, well done!"),
                        ("Quel départ, continue !", "What a start, keep going!"),
                    ],
                    taquin=[
                        ("Ils dorment encore derrière.", "They're still asleep back there."),
                        (
                            "Départ canon, les autres cherchent encore leur première.",
                            "Rocket start, the others are still looking for first gear.",
                        ),
                    ],
                )
        elif d < 0:
            msg = L(
                f"Premier tour difficile, tu as perdu {-d if d < -1 else L('une', 'one')} place{'s' if d < -1 else ''}, tu es P{pos}.",
                f"Tough first lap, you lost {-d} place{'s' if d < -1 else ''}, you're P{pos}.",
            )
            if not disc:
                msg += " " + persona(
                    "start_down",
                    [
                        ("Pas grave, on va les reprendre.", "No worries, we'll get them back."),
                        ("La course est longue, reste calme.", "It's a long race, stay calm."),
                    ],
                    chaleureux=[
                        ("Ce n'est que le début, on va remonter ensemble.", "It's only the start, we'll climb back together."),
                        ("Respire, tu as tout le temps de les reprendre.", "Breathe, you've got all the time to get them back."),
                    ],
                    taquin=[
                        ("Tu leur as laissé de l'avance, c'est gentil.", "You gave them a head start, that's kind."),
                        ("Bon, on va dire que c'était un échauffement.", "Right, let's call that a warm-up."),
                    ],
                )
        elif evenements.incidents_depuis(getattr(self, "t0", time.monotonic())):
            # 08/12 : « premier tour propre » juste après un tête-à-queue. Propre = sans sortie, sans contact
            msg = L(f"Premier tour agité, mais tu gardes ta place, P{pos}.", f"Eventful first lap, but you hold your place, P{pos}.")
        else:
            msg = L(f"Premier tour propre, tu gardes ta place, P{pos}.", f"Clean first lap, you hold your place, P{pos}.")
            if not disc:
                msg += " " + persona(
                    "start_clean",
                    [("Maintenant, on attaque !", "Now let's attack!")],
                    chaleureux=[("Parfait, maintenant on attaque !", "Perfect, now let's attack!")],
                    taquin=[("Bon, les présentations sont faites, on attaque.", "Right, introductions done, let's attack.")],
                )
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
        every = 4 if long_lap else 8  # rare (08/12 : un vrai ingé ne commente pas chaque tour)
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
                persona(
                    "lap",
                    [
                        (f"Super tour, {ds} {sec} de mieux que le précédent !", f"Great lap, {d:.1f} seconds quicker than the last one!"),
                        (f"Gros tour ! {ds} {sec} de mieux.", f"Big lap! {d:.1f} seconds quicker."),
                        (f"Excellent, tu as gagné {ds} {sec} sur ce tour.", f"Excellent, you found {d:.1f} seconds on that lap."),
                    ],
                    chaleureux=[
                        (
                            f"Superbe tour, {ds} de mieux que le précédent, bravo !",
                            f"Superb lap, {d:.1f} better than the last one, well done!",
                        ),
                        (f"Quel tour ! {ds} de mieux, c'est magnifique.", f"What a lap! {d:.1f} better, beautiful."),
                    ],
                    taquin=[
                        (f"{ds} de mieux, le chrono commence à avoir peur.", f"{d:.1f} quicker, the stopwatch is getting scared."),
                        (
                            f"Tiens, {ds} de mieux, tu avais oublié le frein à main ?",
                            f"Oh, {d:.1f} quicker, had you left the handbrake on?",
                        ),
                    ],
                )
            )
        elif prev and abs(last - prev) < 0.4:
            lines.append(
                persona(
                    "reg",
                    [
                        ("Belle régularité, continue sur ce rythme.", "Nice and consistent, keep this pace."),
                        ("Très régulier, c'est parfait.", "Very consistent, that's perfect."),
                        ("Même chrono que le tour d'avant, super régularité.", "Same time as last lap, great consistency."),
                    ],
                    chaleureux=[
                        ("Quelle régularité, c'est un vrai plaisir.", "Such consistency, a real pleasure."),
                        ("Régulier comme une horloge, bravo.", "Steady as clockwork, well done."),
                    ],
                    taquin=[
                        ("Même chrono, tu as un métronome dans le baquet ?", "Same time again, got a metronome in the seat?"),
                        ("Régulier, on pourrait régler les montres sur toi.", "So consistent we could set our watches by you."),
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
                persona(
                    "trouble",
                    [
                        (
                            "On a eu un coup dur, mais tu remontes. Continue comme ça !",
                            "We had a tough moment, but you're coming back. Keep it up!",
                        ),
                        (
                            "Oublie l'incident, regarde devant, tu vas plus vite qu'eux.",
                            "Forget the incident, look ahead, you're quicker than them.",
                        ),
                        (
                            "Belle réaction après le pépin, je sens que tu vas remonter.",
                            "Great reaction after the trouble, I can feel you climbing back.",
                        ),
                    ],
                    chaleureux=[
                        ("Malgré le coup dur, tu remontes, continue !", "Despite the setback, you're climbing, keep going!"),
                        (
                            "L'incident est derrière toi, tu fais une belle course.",
                            "The incident's behind you, you're having a great race.",
                        ),
                    ],
                    taquin=[
                        ("Le pépin ? Quel pépin ? Tu remontes déjà.", "The trouble? What trouble? You're already climbing."),
                        ("Tu as décidé de faire le spectacle, j'aime bien.", "You decided to put on a show, I like it."),
                    ],
                )
            )
        if pos != getattr(self, "podium_said", None):  # « P3, tu es sur le podium » : une fois par place, pas à chaque fois
            if pos == 1:
                lines.append(
                    persona(
                        "lead",
                        [("Tu es en tête, garde la tête froide !", "You're leading, stay cool!")],
                        chaleureux=[("Tu es en tête, magnifique, garde la tête froide !", "You're leading, wonderful, stay cool!")],
                        taquin=[
                            (
                                "Tu es en tête, tout le monde regarde tes feux arrière.",
                                "You're leading, everyone's looking at your tail lights.",
                            )
                        ],
                    )
                )
                self.podium_said = pos
            elif pos and pos <= 3:
                lines.append(
                    persona(
                        "podium",
                        [(f"P{pos}, tu es sur le podium, garde la tête froide !", f"P{pos}, you're on the podium, stay cool!")],
                        chaleureux=[
                            (
                                f"P{pos}, tu es sur le podium, bravo, on garde ça !",
                                f"P{pos}, you're on the podium, well done, let's keep it!",
                            )
                        ],
                        taquin=[
                            (
                                f"P{pos}, sur le podium, mets le champagne au frais, mais pas trop vite.",
                                f"P{pos}, on the podium, chill the champagne, but not too fast.",
                            )
                        ],
                    )
                )
                self.podium_said = pos
            else:
                self.podium_said = None
        if not lines:
            return  # rien de vrai à dire : on se tait (plus de « reste concentré » pour meubler, 08/12)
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


# départ de la course en cours (place sur la grille, moment du départ) : pour le mot de fin de strategy.py
RACE: dict = {"start": None, "t0": None}


def finish_line(pos: int | None) -> str | None:
    """Le mot du drapeau à damier, selon la course : places gagnées ou perdues, podium, course agitée.
    (08/12 : « Superbe course, merci pour le boulot » après deux tête-à-queue et une 16e place.)"""
    start = RACE.get("start")
    if not pos:
        return None
    rough = evenements.incidents_depuis(RACE["t0"]) >= 2 if RACE.get("t0") else False
    if RACE.get("t0") and RACE.get("logged") != RACE["t0"]:  # durée réelle (13/12 : annoncé 2 h 24, damier après ~1 h 45)
        RACE["logged"] = RACE["t0"]  # une seule fois (13/12 : la ligne revenait 30 fois)
        print(f"  Course : damier {round((time.monotonic() - RACE['t0']) / 60, 1)} min après le départ")
        if not evenements.incidents_depuis(RACE["t0"], {"contact", "tete_a_queue"}):
            try:  # trophée « Course propre » : arrivée sans contact ni tête-à-queue
                import trophees

                trophees.count("propres")
            except Exception:
                pass
    head = L(f"Drapeau à damier ! Tu finis P{pos}.", f"Chequered flag! You finish P{pos}.")
    if pos == 1:
        return persona(
            "win",
            [("Drapeau à damier ! Victoire, bravo, superbe course !", "Chequered flag! You win it, superb race!")],
            chaleureux=[
                (
                    "Drapeau à damier ! Victoire ! Quelle course, toute l'équipe est fière de toi !",
                    "Chequered flag! You win! What a race, the whole team is proud of you!",
                )
            ],
            taquin=[
                (
                    "Drapeau à damier ! Victoire ! Les autres ont regardé ta course de derrière.",
                    "Chequered flag! You win! The others watched your race from behind.",
                )
            ],
        )
    podium = (
        persona(
            "podium_end",
            [(" Sur le podium !", " On the podium!")],
            chaleureux=[(" Sur le podium, bravo !", " On the podium, well done!")],
            taquin=[(" Sur le podium, pense à sourire pour la photo !", " On the podium, remember to smile for the photo!")],
        )
        if pos <= 3
        else ""
    )
    if not start:
        return head + (podium or L(" Bien joué.", " Well done."))
    d = start - pos
    if d >= 3:
        tail = persona(
            "end_up3",
            [(f" {d} places de gagnées, belle remontée !", f" {d} places gained, great comeback!")],
            chaleureux=[(f" {d} places de gagnées, quelle remontée, bravo !", f" {d} places gained, what a comeback, well done!")],
            taquin=[(f" {d} places de gagnées, ils ne t'ont pas vu passer.", f" {d} places gained, they never saw you go by.")],
        )
    elif d == 1:
        tail = persona(
            "end_up1",
            [(" Une place de gagnée, bien joué.", " One place gained, well done.")],
            chaleureux=[(" Une place de gagnée, très bien joué !", " One place gained, really well done!")],
            taquin=[(" Une place de gagnée, c'est toujours ça de pris.", " One place gained, always worth having.")],
        )
    elif d > 0:
        tail = persona(
            "end_up2",
            [(f" {d} places de gagnées, bien joué.", f" {d} places gained, well done.")],
            chaleureux=[(f" {d} places de gagnées, superbe !", f" {d} places gained, superb!")],
            taquin=[(f" {d} places de gagnées, tu as fait tes courses.", f" {d} places gained, you did your shopping.")],
        )
    elif d == 0 and rough:
        tail = persona(
            "end_held_rough",
            [(" Place conservée malgré les accrochages.", " Place held despite the incidents.")],
            chaleureux=[
                (
                    " Place conservée malgré les accrochages, bravo pour le sang-froid.",
                    " Place held despite the incidents, well done keeping cool.",
                )
            ],
            taquin=[(" Place conservée, et la carrosserie a souffert pour toi.", " Place held, and the bodywork took one for the team.")],
        )
    elif d == 0:
        tail = persona(
            "end_held",
            [(" Place conservée, course solide.", " Place held, solid race.")],
            chaleureux=[(" Place conservée, belle course solide.", " Place held, a nice solid race.")],
            taquin=[(" Place conservée, mission accomplie sans faire de vagues.", " Place held, mission done without making waves.")],
        )
    elif rough:
        tail = persona(
            "end_down_rough",
            [
                (
                    " Course compliquée, mais tu es allé au bout. On en reparle au débrief.",
                    " Tough race, but you brought it home. We'll go over it in the debrief.",
                )
            ],
            chaleureux=[
                (
                    " Course compliquée, mais tu as tenu jusqu'au bout. On en reparle au débrief.",
                    " Tough race, but you held on to the end. We'll talk it over in the debrief.",
                )
            ],
            taquin=[
                (
                    " Course agitée, on en reparle au débrief, avec un café.",
                    " Eventful race, we'll go over it in the debrief, with a coffee.",
                )
            ],
        )
    else:
        tail = persona(
            "end_down",
            [(" Pas notre meilleure course, on regardera ça au débrief.", " Not our best race, we'll look at it in the debrief.")],
            chaleureux=[
                (
                    " Pas notre meilleure course, mais on apprend, on regarde ça ensemble au débrief.",
                    " Not our best race, but we learn, we'll look at it together in the debrief.",
                )
            ],
            taquin=[
                (" Pas la course du siècle, on regardera ça au débrief.", " Not the race of the century, we'll look at it in the debrief.")
            ],
        )
    return head + tail + podium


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

    def ready(self, s) -> bool:
        """Vraiment prêt pour « tout est chaud » (Laurent, 22/12 : annoncé avec des freins sous 200 °C et des pneus à 75 °C).
        Pneus à moins de 12 °C de l'idéal, et freins avant encore à la moitié du seuil maintenant : un seul gros
        freinage fait un pic, mais les freins retombent vite s'ils ne sont pas vraiment chauds."""
        opt = s.tyre_opt if 40 <= (s.tyre_opt or 0) <= 150 else 80.0
        tyres = [t for t in s.tyre_temp if t > -50]
        if tyres and sum(tyres) / len(tyres) < max(self.limits(s)[0], opt - 12.0):
            return False
        brakes = [b for b in s.brake_temp[:2] if b > -50]
        return not brakes or sum(brakes) / len(brakes) >= self.limits(s)[1] * 0.5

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
            if (tc or bc) and time.monotonic() - getattr(self, "said_t", -1e9) < 300:
                return  # déjà prévenu il y a moins de 5 min (pause du jeu, garage, reprise) : pas deux fois (08/12)
            if tc or bc:
                self.said_t = time.monotonic()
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
            if not self.ready(s):
                return  # pas encore vraiment chaud : on attend (rien dit si ça n'arrive jamais avant TIMEOUT)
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


def car_sentence(car_class: str, car: str = "", alone: bool = False, game: str = "") -> str:
    if not car_class:
        return L(
            "Je ne vois pas encore ta voiture. Va au garage ou monte dans la voiture.",
            "I can't see your car yet. Go to the garage or get in the car.",
        )
    if game == "ac1" and car:  # AC1 ne fournit pas de classes : utiliser le nom complet de la voiture
        return L(f"Tu es en {car}.", f"You're in the {car}.")
    from setups import series_tag

    if alone:
        # seul dans sa catégorie (« Innovative », Garage 56…) : « Tu es en Innovative » ne dit rien, et le nom de la
        # voiture est celui de l'écurie (« Hendrick Motorsport 2023 #24:LM ») : on ne dit rien (08/12)
        return ""
    import re

    if re.fullmatch(r"P\d+", class_name(car_class) or ""):
        # RaceRoom : catégorie « P1 » -> « Tu es en P1 » sonne comme une position (15/12) : on dit la voiture
        return (
            L(f"Tu es en catégorie {class_name(car_class)}, sur la {car}.", f"You're in the {class_name(car_class)} class, in the {car}.")
            if car
            else ""
        )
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
            msg = car_sentence(s.car_class, s.car, alone=getattr(s, "class_alone", False), game=getattr(s, "game", ""))
            if msg:
                say(None, msg)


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
            self.flat_said = [False] * 4
        if getattr(s, "game", "") == "iracing":
            self._iracing(s, say)
            return
        me = next((c for c in s.cars if c.get("me")), None)
        moving = me is not None and me.get("spd", 0) > 5 and not s.in_pits
        if self.dents is None or not moving:
            # au garage / au stand / voiture remise en piste : on prend les valeurs sans rien annoncer
            self.dents, self.flat, self.wheel_off, self.part_off = list(s.dents), list(s.flat), list(s.wheel_off), s.part_off
            if s.in_pits:
                self.flat_said = [False] * 4  # nouvelle roue possible : on pourra reparler de crevaison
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
            self._where = self._where_txt(s)  # 20/12 (pilote) : où la voiture est touchée et son état en %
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
                        L("Contact ! Gros dégâts à la carrosserie.", "Contact! Heavy body damage.")
                        + self._where
                        + L(" On répare au prochain arrêt.", " We'll fix it at the next stop.")
                        if worst >= 2
                        # AC EVO, AMS2 : le jeu dit « bosse légère », pas s'il y a vraiment des dégâts (11/12 : « pas de
                        # dégâts » était un peu faux)
                        else L("Contact, dégâts légers.", "Contact, light damage.") + self._where,
                        urgent=worst >= 2,
                    )
                if worst >= 2:
                    self.repair = True
        self.dents = [max(a, b) for a, b in zip(self.dents, s.dents)]  # pire niveau vu : pas de 2e alerte si ça oscille
        # crevaisons, roues
        said = getattr(self, "flat_said", None)
        if said is None:
            said = self.flat_said = [False] * 4  # une fois par roue, jusqu'au prochain passage au stand
        for i in range(4):
            if s.flat[i] and not self.flat[i] and said[i]:
                pass  # 14/12 : le jeu montre la crevaison par à-coups : « Crevaison avant droite » répété 2 fois
            elif s.flat[i] and not self.flat[i]:
                said[i] = True
                say(
                    None,
                    L(f"Crevaison {WHEEL_NAME(i)} ! Rentre au stand, doucement.", f"Puncture {WHEEL_NAME(i)}! Box, take it easy."),
                    urgent=True,
                )
                self.repair = self.all = True
                self._big_hit = time.monotonic()
            if s.wheel_off[i] and not self.wheel_off[i]:
                say(None, L(f"Roue {WHEEL_NAME(i)} perdue ! Rentre au stand.", f"Lost the {WHEEL_NAME(i)} wheel! Box now."), urgent=True)
                self.repair = self.all = True
                self._big_hit = time.monotonic()  # 27/12 : « Roue perdue ! » puis « Contact, pas de dégâts. »
        self.flat, self.wheel_off = list(s.flat), list(s.wheel_off)
        if s.part_off and not self.part_off:
            say(None, L("Une pièce s'est détachée de la voiture.", "A part has come off the car."), urgent=True)
        self.part_off = s.part_off
        if s.in_pits and s.pit_state == 3:
            self.repair, self.choice, self.all = False, None, False  # arrêté au stand : on considère que c'est réglé
        self._poll_api(say)
        self._verdict(say)
        self._apply(s)

    IR_WAIT = 2.0  # s : iRacing met le temps de réparation à jour un peu après le choc

    def _iracing(self, s, say) -> None:
        """iRacing : un choc = points d'incident qui montent ; les dégâts = temps de réparation au stand qui monte
        (obligatoire : la voiture est vraiment touchée ; facultatif : surtout la carrosserie). 26/12, joueur iRacing."""
        inc, rep, opt = getattr(s, "ir_incidents", 0), getattr(s, "ir_repair", 0.0), getattr(s, "ir_repair_opt", 0.0)
        now = time.monotonic()
        meat = bool(getattr(s, "meatball", False))
        if meat and not getattr(self, "_meat", False):
            # 28/12 (joueur iRacing : « les drapeaux ») : drapeau noir à rond orange, la voiture doit être réparée
            say(
                None,
                L(
                    "Drapeau noir à rond orange : rentre au stand pour réparer, c'est obligatoire.",
                    "Meatball flag: box to repair the car, it's mandatory.",
                ),
                urgent=True,
            )
        self._meat = meat
        prev = getattr(self, "_ir", None)
        self._ir = (inc, rep, opt)
        self.repair = rep > 0.5 or opt > 5  # « comment est la voiture ? » et le plan d'arrêt
        self.all = rep > 0.5
        s.repair = self.repair if self.choice is None else self.choice
        s.no_repair = self.choice is False
        s.repair_all = s.repair and self.all
        if prev is None or s.in_pits or inc < prev[0] or (rep < prev[1] - 0.5 and opt < prev[2] - 0.5):
            self._ir_hit = None  # début de séance, au stand, ou réparé : on repart de là
            return
        if inc > prev[0] and getattr(self, "_ir_hit", None) is None:
            self._ir_hit = (now, inc - prev[0], prev[1], prev[2])  # choc : on attend la mise à jour des dégâts
        elif getattr(self, "_ir_hit", None) is not None:
            t0, pts, rep0, opt0 = self._ir_hit
            self._ir_hit = (t0, pts + max(0, inc - prev[0]), rep0, opt0)
        hit = getattr(self, "_ir_hit", None)
        if hit is None or now - hit[0] < self.IR_WAIT:
            if hit is None and (rep > prev[1] + 0.5 or opt > prev[2] + 3):
                self._ir_hit = (now, 0, prev[1], prev[2])  # dégâts sans incident compté (frottement)
            return
        t0, pts, rep0, opt0 = hit
        self._ir_hit = None
        finished = s.game_phase == 8 or getattr(s, "finish_status", 0) == 1
        if rep > rep0 + 0.5 and not finished:
            say(
                None,
                L(
                    f"Contact ! Dégâts sérieux : {rep:.0f} secondes de réparation obligatoire au stand.",
                    f"Contact! Serious damage: {rep:.0f} seconds of mandatory repair in the pits.",
                ),
                urgent=True,
            )
        elif opt > opt0 + 3 and not finished:
            say(
                None,
                L(
                    f"Contact, dégâts légers : {opt:.0f} secondes de réparation si tu passes au stand.",
                    f"Contact, light damage: {opt:.0f} seconds of repair if you pit.",
                ),
            )
        elif pts >= 4:
            say(None, L("Contact ! Pas de dégâts.", "Contact! No damage."))
        elif 0 < pts < 4 and not finished:
            say(None, self._ir_incident_txt(pts, inc, getattr(s, "ir_incident_limit", None)))

    @staticmethod
    def _ir_incident_txt(pts: int, inc: int, limit) -> str:
        """28/12 (joueur iRacing) : les sorties de piste (1x) et pertes de contrôle (2x), avec le total d'incidents
        et, s'il y a une limite, combien il en reste avant la pénalité."""
        what = (
            L("Hors piste, 1 incident.", "Off track, 1x.")
            if pts == 1
            else L(f"Perte de contrôle, {pts} incidents.", f"Loss of control, {pts}x.")
        )
        if limit:
            left = limit - inc
            tot = L(f" Tu en es à {inc} sur {limit}.", f" You're at {inc} out of {limit}.")
            if 0 < left <= 4:
                tot += L(f" Attention, plus que {left} avant la pénalité.", f" Careful, only {left} left before the penalty.")
            return what + tot
        return what + L(f" Tu en es à {inc}.", f" You're at {inc}x.")

    def _where_txt(self, s) -> str:
        """« Avant gauche. Voiture à 94 %. » : les zones qui viennent d'être touchées, et l'état général."""
        try:
            from overlays import damage_pct, damage_where, damage_zones

            before = damage_zones(SimpleNamespace(game=getattr(s, "game", "lmu"), dents=self.dents, part_off=self.part_off))
            now = damage_zones(s)
            where = damage_where(now, before)
            pct = damage_pct(now)
            out = (" " + where[0].upper() + where[1:] + ".") if where else ""
            return out + (L(f" Voiture à {pct} %.", f" Car at {pct} %.") if pct < 100 else "")
        except Exception:
            return ""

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
        w = self.wear or {}
        susp = [v for v in (w.get("susp") or []) if isinstance(v, (int, float))]
        if time.monotonic() - getattr(self, "_big_hit", -99) < 30 or any(getattr(self, "flat", None) or []):
            return  # roue perdue ou crevaison juste annoncée : « pas de dégâts » serait faux (les dégâts se relisent après)
        if (w.get("aero") or 0) >= 0.01 or any(v >= 0.01 for v in susp):
            # sous 10 % : rien à réparer
            say(None, L("Contact, dégâts légers.", "Contact, light damage.") + getattr(self, "_where", ""))
        else:
            say(None, L("Contact, pas de dégâts.", "Contact, no damage."))

    def _apply(self, s) -> None:
        # plus aucun dégât lisible (voiture réparée ou remise à neuf) : plus rien à réparer
        if self.repair and self.wear is not None and not any(s.flat) and not any(s.wheel_off) and max(s.dents or [0]) == 0:
            aero = self.wear.get("aero") or 0
            susp = [v for v in (self.wear.get("susp") or []) if isinstance(v, (int, float))]
            if aero < 0.05 and all(v < 0.05 for v in susp):
                self.repair = self.all = False
        # suspensions lues dans LMU (écran Réparation) : l'overlay pneus les montre dans chaque coin (20/12)
        susp = (self.wear or {}).get("susp") if self.wear else None
        s.susp_dmg = [v if isinstance(v, (int, float)) else None for v in susp[:4]] if susp else None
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
        if getattr(s, "done", False) or getattr(s, "in_garage", False):
            # 26/12 (Laurent, AC EVO, Brands Hatch) : « la piste se refroidit, 20 degrés, 10 de moins » après le damier,
            # en revenant au menu (le jeu redonne une température par défaut) : plus rien après l'arrivée ni au garage
            self._tt_key = None
            return
        if getattr(self, "_tt_key", None) != key:
            self._tt_key, self._tt_ref, self._tt_t0 = key, None, time.monotonic()
            return
        last, self._tt_last = getattr(self, "_tt_last", None), tt
        if last is not None and abs(tt - last) >= 3:
            # 27/12 (Laurent, AC EVO, Brands Hatch Indy) : « la piste se refroidit, 25 degrés, 5 de moins » en quittant
            # la course avant la fin : la vraie piste change peu à peu, un saut d'un coup vient du menu du jeu
            self._tt_ref, self._tt_ref_t = tt, time.monotonic()
            return
        if self._tt_ref is None:
            if time.monotonic() - self._tt_t0 > 60:  # la valeur se stabilise au début de la séance
                self._tt_ref, self._tt_ref_t = tt, time.monotonic()
            return
        d = tt - self._tt_ref
        if abs(d) >= 5:
            now = time.monotonic()
            quick = now - getattr(self, "_tt_ref_t", 0.0) < 180
            self._tt_ref, self._tt_ref_t = tt, now
            if quick:
                # 5 °C en moins de 3 min : pas la météo, une sortie de séance ou un changement de jeu
                # (11/12, AC EVO : « la piste se refroidit » 5 fois de suite, de 25 à 3 °C, en quittant la course)
                return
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


# ======================================================================= neutralisations (iRacing)
class Caution:
    """Neutralisation (caution NASCAR, FCY) en course : un point stratégie automatique.
    Stands ouverts ou non (si le jeu le dit), essence jusqu'à l'arrivée, tours restants, puis combien rentrent."""

    def __init__(self) -> None:
        self.on = False

    def update(self, s, plan, say) -> None:
        if s.session != "course" or not s.on_track or s.done:
            self.on = False
            return
        now = time.monotonic()
        if s.pit_state == 3:  # arrêt au stand : nouveaux pneus
            self.stint_lap = s.laps_done
        if s.game_phase != 6:
            if self.on and now - getattr(self, "green_t", now) > 20:  # vraie fin (pas un battement du drapeau)
                self.on = False
            self.green_t = getattr(self, "green_t", now) if self.on else now
            if not self.on:
                return
            return
        self.green_t = now
        if not self.on:
            self.on, self.t, self.said, self.open_t, self.counted = True, now, False, None, False
            self.open_said = False
        if not self.said and now - self.t > 4:
            self.said = True
            parts = [L("Caution, on fait le point.", "Caution, here's the picture.")]
            if s.pits_open is not None:
                parts.append(
                    L("Stands ouverts.", "Pits are open.") if s.pits_open else L("Stands fermés pour l'instant.", "Pits closed for now.")
                )
                self.open_said = bool(s.pits_open)
            parts.append(self._fuel(s, plan))
            parts.append(self._tyres(s, plan))
            if plan.laps_to_finish:
                n = math.ceil(plan.laps_to_finish)
                parts.append(L(f"Il reste environ {n} tour{'s' if n > 1 else ''}.", f"About {n} lap{'s' if n > 1 else ''} to go."))
            say(None, " ".join(x for x in parts if x))
            return
        if self.said and s.pits_open and self.open_t is None:
            self.open_t = now
            if not self.open_said:
                say(None, L("Les stands sont ouverts. ", "Pits are open. ") + self._fuel(s, plan))
        if self.open_t and not self.counted and now - self.open_t > 25:
            self.counted = True
            n = sum(1 for c in s.cars if c.get("pits") and not c.get("me"))
            if n:
                say(
                    None,
                    L(
                        f"{n} voiture{'s' if n > 1 else ''} au stand pendant la caution.",
                        f"{n} car{'s' if n > 1 else ''} pitting under the caution.",
                    ),
                )

    def _tyres(self, s, plan) -> str:
        """Âge des pneus (tours depuis le dernier arrêt) et règle simple : essence OK + pneus de plus de 10 tours
        + encore de la course = pneus neufs possibles."""
        age = s.laps_done - getattr(self, "stint_lap", 0)
        if age < 3:
            return ""
        txt = L(f"Tes pneus ont {age} tours.", f"Your tyres have {age} laps.")
        fuel_ok = plan.ready and plan.stops_needed == 0
        if fuel_ok and age >= 10 and (plan.laps_to_finish or 0) > 10:
            txt += L(
                " Essence bonne : rentre pour des pneus neufs si tu veux, sinon reste dehors pour garder ta place.",
                " Fuel is fine: pit for fresh tyres if you want, otherwise stay out to keep track position.",
            )
        elif fuel_ok:
            txt += L(" Reste dehors.", " Stay out.")
        return txt

    @staticmethod
    def _fuel(s, plan) -> str:
        if not plan.ready:
            return ""
        if plan.stops_needed == 0:
            return L("L'essence suffit jusqu'à l'arrivée.", "Fuel is good to the end.")
        if plan.fuel_to_add:
            litres = math.ceil(plan.fuel_to_add)
            if s.pits_open:
                return L(
                    f"Il te faut {litres} litres pour finir : c'est le moment de rentrer.",
                    f"You need {litres} litres to finish: this is the time to pit.",
                )
            return L(
                f"Il te faudra {litres} litres pour finir, prépare-toi à rentrer.",
                f"You'll need {litres} litres to finish, get ready to pit.",
            )
        return ""


class LastLap:
    """« Dernier tour ! » en franchissant la ligne pour le dernier tour (27/12, joueur : « il n'annonce pas le dernier
    tour »). Course aux tours : il reste 1 tour. Course au temps : le chrono est à zéro et pas encore de damier pour toi."""

    def __init__(self) -> None:
        self.key = None
        self.laps = None

    def update(self, s, say) -> None:
        if s.session != "course" or not s.on_track or s.done or s.in_pits:
            self.laps = s.laps_done if s.on_track else None
            return
        self._debris(s, say)
        prev, self.laps = self.laps, s.laps_done
        if (
            getattr(s, "game", "") == "iracing"
            and getattr(s, "white_flag", False)
            and prev is not None
            and self.key != (s.track, s.session_code)
        ):
            self.key = (s.track, s.session_code)
            say(None, L("Dernier tour !", "Last lap!"), urgent=True)
            return
        if prev is None or s.laps_done != prev + 1:
            return  # on n'annonce qu'au passage de la ligne
        last = (s.max_laps and s.laps_done == s.max_laps - 1) or (
            not s.max_laps and s.time_left is not None and s.time_left <= 0 and s.laps_done >= 1
        )
        if getattr(s, "game", "") == "iracing":
            last = bool(getattr(s, "white_flag", False))  # iRacing le dit lui-même : drapeau blanc
        key = (s.track, s.session_code, s.laps_done)
        if last and self.key != key[:2] and getattr(s, "game", "") != "iracing":
            self.key = key[:2]
            say(None, L("Dernier tour !", "Last lap!"), urgent=True)

    def _debris(self, s, say) -> None:
        """iRacing : drapeau « débris » (27/12, joueur : « il n'annonce pas les débris sur la route »).
        LMU ne donne pas cette information."""
        d = bool(getattr(s, "debris", False))
        if d and not getattr(self, "_deb", False) and time.monotonic() - getattr(self, "_deb_t", -1e9) > 60:
            self._deb_t = time.monotonic()
            say(None, L("Attention, débris sur la piste !", "Careful, debris on track!"), urgent=True)
        self._deb = d


class PaceCar:
    """Départ et cautions derrière la pace car (iRacing) : file et voiture à suivre, free pass, wave-around,
    pace car qui rentre, vert."""

    def __init__(self) -> None:
        self.last = None
        self.cand = None
        self.flags = 0
        self.otg = False
        self.phase = None

    def update(self, s, say) -> None:
        if s.session != "course" or not s.on_track or s.done:
            self.last, self.phase = None, s.game_phase
            return
        now = time.monotonic()
        p = s.pace if s.game_phase in (4, 6) else None
        if p:
            key = (p["line"], p["follow"])
            if key != self.last:
                if self.cand != key:
                    self.cand, self.cand_t = key, now
                elif now - self.cand_t > 2.0:  # stable 2 s : on annonce
                    self.last = key
                    print(f"  Pace car : rang {p['row']} file {p['line']} derrière {p['follow']} (drapeaux {p['flags']})")
                    side = L("intérieure", "inside") if p["line"] == 0 else L("extérieure", "outside")
                    who = L("la pace car", "the pace car") if p["follow"] == "pace" else L(f"la {p['follow']}", f"the number {p['follow']}")
                    say(None, L(f"File {side}, derrière {who}.", f"{side.capitalize()} line, behind {who}."))
            new = p["flags"] & ~self.flags
            if new & 0x02:
                say(None, L("Tu as le free pass : tu récupères ton tour.", "You got the free pass: you get your lap back."), urgent=True)
            if new & 0x04:
                say(
                    None,
                    L(
                        "Wave around : tu passes la pace car et tu repars en fin de file.",
                        "Wave around: go past the pace car and join the end of the line.",
                    ),
                    urgent=True,
                )
            if new & 0x01:
                say(None, L("Tu pars en fin de file.", "You start at the end of the line."))
            self.flags = p["flags"]
        else:
            self.flags = 0
        if s.one_to_green and not self.otg and s.game_phase in (4, 6):
            say(
                None,
                L("La pace car rentre à la fin de ce tour, prépare la relance.", "Pace car is in this lap, get ready for the restart."),
            )
        self.otg = s.one_to_green
        if self.phase == 4 and s.game_phase == 5:  # départ donné
            say(None, L("Vert, vert, vert ! C'est parti !", "Green, green, green! Go!"), urgent=True)
            self.last = None
        if s.game_phase == 5:
            self.last = None
        self.phase = s.game_phase


# ======================================================================= 13. voie des stands
class PitLane:
    """Limiteur oublié à l'entrée des stands, et trafic qui arrive quand tu ressors.
    Le point de sortie de chaque circuit est appris à la première sortie (stands.json)."""

    LIMIT = 17.0  # m/s (~60 km/h) : au-dessus, le limiteur aurait dû être mis
    # AC1 enclenche parfois le limiteur automatiquement; sa limite réelle n’est pas exposée.
    AC1_LIMIT = 24.5  # ~88 km/h, au-dessus de la limite standard de 80 km/h avec marge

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
        # 1) vitesse : limite réelle du circuit si le jeu la donne (iRacing), sinon le limiteur
        limit = self.AC1_LIMIT if getattr(s, "game", "") == "ac1" else self.LIMIT
        lim = getattr(s, "pit_limit", None)
        if lim:
            dt = now - self.t_in
            if s.speed > lim + 0.8 and dt > 1.5:  # ~3 km/h de marge, et le temps de finir de freiner
                if not self.lim1:
                    self.lim1 = True
                    say(
                        None,
                        L(
                            f"Trop vite dans les stands ! Limite {round(lim * 3.6)} kilomètres heure.",
                            f"Too fast in the pit lane! Limit {round(lim * 3.6)} k p h.",
                        ),
                        urgent=True,
                    )
                elif dt > 5.0 and not self.lim2 and s.speed > lim + 1.5:
                    self.lim2 = True
                    say(None, L("Toujours trop vite, tu vas prendre une pénalité !", "Still too fast, you'll get a penalty!"), urgent=True)
        elif not self.stopped and s.limiter is False and s.speed > limit:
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
