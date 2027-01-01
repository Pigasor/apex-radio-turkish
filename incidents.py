"""
Incidents des autres pilotes : sorties de piste et voitures arrêtées.

- Sortie de piste : la voiture est plus loin du centre que le bord de piste (+1,5 m).
- Voiture arrêtée / très lente en piste (< 10 m/s hors des stands) : tête-à-queue, accident.
On n'annonce que ce qui est DEVANT toi (là où tu vas passer dans le demi-tour qui vient),
en virages par rapport à toi (« dans 2 virages »), et une seule fois par virage toutes les 25 secondes.
"""

from __future__ import annotations

import time

from i18n import L

MAX_CORNERS = 3  # voiture arrêtée annoncée seulement à 3 virages ou moins de toi
AHEAD = 0.25  # on annonce seulement ce qui est juste devant toi (25 % de tour)
GLOBAL_GAP = 30.0  # s : au plus une annonce d'incident toutes les 30 s (jaune compris)
ON_TRACK = 9.0  # m : la voiture arrêtée doit être SUR la piste (près de la trajectoire) pour être dangereuse
CONFIRM = 1.0  # s : l'incident doit durer un peu (pas un simple passage sur le vibreur)
OFF_LINE = 14.0  # m : vraiment loin de la trajectoire (les dégagements bitumés ne comptent pas sinon)
COOLDOWN = 25.0  # s : pas deux annonces pour le même virage
SLOW = 10.0  # m/s : voiture quasi arrêtée
PARKED_SPD = 3.0  # m/s : au-dessus, la voiture a roulé
PARKED_AFTER = 20.0  # s : vue tout ce temps sans jamais rouler = garée (stand, abandon)
YELLOW_AHEAD = 0.22  # tour : un drapeau jaune n'est dit que s'il est à moins de ~1/5 de tour devant toi
YELLOW_HOLD = 10.0  # s : un jaune n'est dit que s'il dure (les sorties courtes, l'affichage de LMU suffit ; idée d'un joueur, 28/11)


class Incidents:
    def __init__(self, behavior) -> None:
        self.beh = behavior  # pour retrouver le numéro du virage
        self.since = {}  # id voiture -> (début, type)
        self.said = {}  # virage -> heure de la dernière annonce
        self.active = []  # pour la carte : [{"x","z","kind"}]
        self.say = None
        self.moved = {}  # id voiture -> True si on l'a déjà vue rouler (une voiture garée au stand ne roule jamais)
        self.first = {}  # id voiture -> première fois qu'on l'a vue
        self.told = {}  # id voiture -> (x, z) où on l'a annoncée arrêtée (pas de rappel à chaque tour)

    def _where(self, f: float) -> str:
        c = self.beh.corner_at(f, ahead=0.015) if self.beh else None
        if c is None and self.beh:
            # hors virage : on donne le virage qui suit
            corners = self.beh.map.corners()
            nxt = min(corners, key=lambda k: (k["start"] - f) % 1, default=None)
            return L(f"avant le virage {nxt['id']}", f"before turn {nxt['id']}") if nxt else L("sur la piste", "on track")
        return L(f"au virage {c}", f"at turn {c}") if c else L("sur la piste", "on track")

    def _count(self, me_f: float | None, f: float) -> int | None:
        """Nombre de virages entre toi et la voiture (celui où elle est compris). None sans carte apprise."""
        corners = self.beh.map.corners() if self.beh else []
        if me_f is None or not corners:
            return None
        dist = (f - me_f) % 1
        starts = [c for c in corners if (c["start"] - me_f) % 1 <= dist]
        inside = self.beh.corner_at(f, ahead=0.015)
        n = len(starts)
        if inside is not None and all(c["id"] != inside for c in starts):
            n += 1
        return n

    def _rel(self, me_f: float | None, f: float) -> str:
        """Où est la voiture par rapport à TOI, en virages (idée d'un joueur, 13/12) : « au prochain virage »,
        « dans 2 virages », « juste devant, avant le prochain virage », « après le prochain virage »…
        On ajoute le nom du virage s'il en a un (« dans 2 virages, au Toe »), jamais son numéro.
        Sans carte apprise du circuit : comme avant (« au virage 5 »)."""
        corners = self.beh.map.corners() if self.beh else []
        if me_f is None or not corners:
            return self._where(f)
        dist = (f - me_f) % 1
        inside = self.beh.corner_at(f, ahead=0.015)
        ahead_starts = [c for c in corners if (c["start"] - me_f) % 1 <= dist]  # virages qui commencent entre toi et elle
        n = len(ahead_starts)
        import cornernames

        if inside is not None:
            if all(c["id"] != inside for c in ahead_starts):
                n += 1  # au freinage de ce virage (il commence juste après elle)
            n = max(n, 1)
            name = cornernames.ACTIVE.get(inside)
            where = L("au prochain virage", "at the next corner") if n == 1 else L(f"dans {n} virages", f"in {n} corners")
            return where + (L(f", {cornernames._a(name[0])}", f", {name[1]}") if name else "")
        nxt = min(corners, key=lambda k: (k["start"] - f) % 1)
        name = cornernames.ACTIVE.get(nxt["id"])
        if n == 0:
            if name:
                return L(f"juste devant toi, avant {name[0]}", f"just ahead, before {name[1]}")
            return L("juste devant toi, avant le prochain virage", "just ahead, before the next corner")
        if n == 1:
            where = L("après le prochain virage", "after the next corner")
        else:
            where = L(f"après {n} virages", f"after {n} corners")
        return where + (L(f", avant {name[0]}", f", before {name[1]}") if name else "")

    def _sector_start(self, sec: int):
        """Position dans le tour (0..1) où commence le secteur sec (1, 2, 3), d'après la carte apprise."""
        try:
            pts = self.beh.map.points()
            n = len(pts)
            for i in range(n):
                p, q = pts[i - 1], pts[i]
                if p and q and q[2] == sec - 1 and p[2] != sec - 1:
                    return i / n
        except Exception:
            pass
        return None

    def _yellow_dist(self, s, me, sec: int, stopped: list):
        """Distance (en tour) entre toi et le danger. None si on ne sait pas."""
        if not me or "f" not in me:
            return None
        if stopped:
            return min((c["f"] - me["f"]) % 1 for c in stopped)
        if me.get("s") == sec - 1:
            return 0.0  # tu es déjà dans ce secteur
        st = self._sector_start(sec)
        return None if st is None else (st - me["f"]) % 1

    def yellows(self, s) -> None:
        """Drapeaux jaunes locaux : « Drapeau jaune secteur 2, voiture arrêtée au virage 7 ! »."""
        secs = set(getattr(s, "yellow_sectors", []) or [])
        if not s.on_track or s.yellow or s.in_pits or not self.say:
            self._ysecs = secs
            return
        now = time.monotonic()
        # Un jaune n'est annoncé que s'il TIENT (YELLOW_HOLD = 10 s) : sorties courtes et jaunes « fantômes » du jeu ignorés.
        # Le danger immédiat (voiture arrêtée SUR la piste devant toi) reste annoncé tout de suite par update().
        # Et un secteur qui « clignote » en jaune au même endroit à chaque tour sans voiture arrêtée (remarque d'un
        # joueur au Mans, à Mulsanne) n'est plus annoncé après 2 fois : c'est une fausse info du jeu.
        first = self.__dict__.setdefault("_yfirst", {})
        for x in list(first):
            if x not in secs:
                del first[x]
        for x in secs:
            first.setdefault(x, now)
        done = self.__dict__.setdefault("_ydone", set())  # jaunes déjà traités (annoncés ou écartés) tant qu'ils durent
        done &= secs
        ghost = self.__dict__.setdefault("_yghost", {})  # secteur -> nombre de jaunes sans voiture arrêtée
        # un même secteur n'est pas réannoncé avant 45 s (course hors ligne à Portimão : 40 jaunes en 30 min, 23/11)
        new = [x for x in sorted(secs) if x not in done and now - first[x] >= YELLOW_HOLD and now - self.said.get(f"y{x}", -99) > 45]
        me = next((c for c in s.cars if c.get("me")), None)
        if me and me.get("spd", 99) < 15:
            # tu es toi-même arrêté ou au ralenti (sortie, tête-à-queue) : ce jaune, c'est sans doute pour toi
            self._ysecs = secs
            return
        import annonces

        if not annonces.get("jaunes"):
            self._ysecs = secs  # le pilote a coupé les annonces de drapeaux jaunes
            return
        ann = self.__dict__.setdefault("_yann", set())  # jaunes vraiment annoncés (pour « levés »)
        mine = me.get("s") if me else None
        for sec in new:
            # seulement les jaunes devant toi (ton secteur ou le suivant) : les autres sont sur la carte,
            # pas besoin de les dire à la radio
            if mine is not None and (sec - 1 - mine) % 3 not in (0, 1):
                done.add(sec)
                continue
            where = ""
            stopped = [
                c
                for c in s.cars
                if not c.get("me") and not c.get("pits") and c.get("s") == sec - 1 and (c.get("spd", 99) < SLOW or c.get("off"))
            ]
            # trop loin devant (retours de joueurs, course LGR du 27/11 : « des jaunes qui étaient loin ») :
            # on attend d'être à moins de ~1/5 de tour ; s'il est levé avant, on n'en parle jamais
            d = self._yellow_dist(s, me, sec, stopped)
            if d is not None and d > YELLOW_AHEAD:
                continue
            done.add(sec)
            if not stopped:
                # jaune sans voiture arrêtée trouvée : le jeu l'affiche déjà, la radio se tait (08/12, stream :
                # « le nombre de drapeaux jaunes annoncés, c'était horrible ». Seul le danger réel est dit)
                ghost[sec] = ghost.get(sec, 0) + 1
                continue
            if now - self.said.get("*", -99) < GLOBAL_GAP:
                continue  # un incident vient d'être annoncé : pas d'enchaînement de jaunes
            ann.add(sec)
            self.said[f"y{sec}"] = self.said["*"] = now
            if stopped and self.beh:
                if me:
                    stopped.sort(key=lambda c: (c["f"] - me["f"]) % 1)
                w = self._where(stopped[0]["f"])
                self.said[w] = now  # l'annonce « voiture arrêtée » ne se répète pas juste après
                n = self._count(me.get("f") if me else None, stopped[0]["f"])
                # 13/12 : plus de « dans 4 virages » : au-delà de MAX_CORNERS, juste « plus loin »
                far = n is not None and n > MAX_CORNERS
                r = L("plus loin", "further ahead") if far else self._rel(me.get("f") if me else None, stopped[0]["f"])
                where = L(f", voiture arrêtée {r}", f", car stopped {r}")
            mine = me.get("s") if me else None
            ahead = mine is not None and (sec - 1 - mine) % 3 in (0, 1)
            self.say(None, L(f"Jaune devant{where} !", f"Yellow ahead{where}!"), urgent=ahead)
        if getattr(self, "_yann", None) and not (secs & self._yann) and now - self.said.get("yclear", -99) > 45:
            # « levés » seulement si on avait annoncé un jaune (sinon « levés » tombait de nulle part)
            self._yann = set()
            self.said["yclear"] = now
            if annonces.get("jaunes_leves"):
                self.say(None, L("Drapeaux jaunes levés, la piste est dégagée.", "Yellows cleared, the track is clear."))
        self._ysecs = secs

    def update(self, s) -> None:
        self.yellows(s)
        key = (getattr(s, "track", ""), getattr(s, "session", ""), getattr(s, "session_code", None))
        if not s.on_track or key != getattr(self, "_key", None):
            self._key = key
            self.moved, self.first, self.told = {}, {}, {}  # nouvelle séance : les numéros de voiture changent
        # 28/12 (joueur) : aussi en qualif, une voiture arrêtée devant est aussi dangereuse qu'en course
        if not s.on_track or s.game_phase not in (5, 6) or s.in_pits:
            self.since.clear()
            self.active = []
            return
        now = time.monotonic()
        me = next((c for c in s.cars if c.get("me")), None)
        if me is None or me.get("spd", 99) < 15 or s.game_phase == 6:
            # départ, neutralisation, ou tu es toi-même au ralenti : tout le monde roule doucement
            self.since.clear()
            self.active = []
            return
        active, events = [], []
        for c in s.cars:
            if c.get("me") or c.get("pits") or "off" not in c:
                continue
            cid = c["id"]
            self.first.setdefault(cid, now)
            if c["spd"] > PARKED_SPD:
                self.moved[cid] = True
            if not self.moved.get(cid) and now - self.first[cid] > PARKED_AFTER:
                # 21/12 (AC EVO) : jamais vue rouler depuis qu'on est en piste : voiture garée au stand (ou abandon),
                # pas un accident. Sinon : « voiture arrêtée » à chaque fois qu'on approche des stands.
                continue
            off = c["off"]
            if off and self.beh and self.beh.map.saved:
                d = self.beh.map.dist_to_line(c["x"], c["z"], c["f"])
                off = d is not None and d > OFF_LINE
            # seuls les incidents dangereux : voiture arrêtée / très lente SUR la piste
            kind = None
            if c["spd"] < SLOW:
                d = self.beh.map.dist_to_line(c["x"], c["z"], c["f"]) if self.beh and self.beh.map.saved else None
                if d is None or d < ON_TRACK:
                    kind = "arrêt"
            if kind is None:
                self.since.pop(cid, None)
                self.told.pop(cid, None)
                continue
            w = self.told.get(cid)
            if w and (c["x"] - w[0]) ** 2 + (c["z"] - w[1]) ** 2 < 15**2:
                continue  # déjà annoncée arrêtée à cet endroit : une fois suffit (elle est sur la carte)
            start, k0 = self.since.get(cid, (now, kind))
            if k0 != kind and kind == "arrêt":
                start = now  # une sortie qui se termine à l'arrêt : on repart
            self.since[cid] = (start, kind)
            active.append({"x": c["x"], "z": c["z"], "kind": kind})
            if now - start >= CONFIRM:
                ahead = (c["f"] - me["f"]) % 1
                if ahead < AHEAD:
                    events.append((ahead, kind, c))
        self.active = active
        if not events or not self.say:
            return
        events.sort(key=lambda e: e[0])
        ahead, kind, c = events[0]
        where = self._where(c["f"])
        if now - self.said.get(where, -99) < COOLDOWN or now - self.said.get("*", -99) < GLOBAL_GAP:
            return
        n = self._count(me.get("f"), c["f"])
        if n is not None and n > MAX_CORNERS:
            return  # 13/12 : trop d'annonces (une vingtaine par course) : on attend d'être à 3 virages ou moins
        self.said[where] = self.said["*"] = now
        if kind == "arrêt":
            self.told[c["id"]] = (c["x"], c["z"])
        rel = self._rel(me.get("f"), c["f"])  # « dans 2 virages » plutôt que « au virage 9 »
        if kind == "arrêt":
            self.say(None, L(f"Attention, voiture arrêtée {rel} !", f"Caution, car stopped {rel}!"), urgent=True)
        else:
            self.say(None, L(f"Voiture hors piste {rel}, attention.", f"Car off {rel}, caution."), urgent=True)
