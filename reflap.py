"""
Tour de référence : ton meilleur tour propre, virage par virage (étape 1 des références).

Pour chaque voiture et chaque circuit, Apex garde ton meilleur tour valide : où tu commences à freiner,
ta vitesse la plus basse dans le virage et où tu remets les gaz. En roulant, elle compare chaque virage
à cette référence et te dit à la radio quand tu t'en éloignes nettement (« tu freines trop tôt, retarde ton point de freinage »).
Tout reste sur ton PC (Documents\\Apex Radio\\references).
"""

from __future__ import annotations

import json
import random
import re
import statistics
import threading
import time

from i18n import L, dec
from paths import DATA

REFS = DATA / "references"
LAPS = DATA / "laps"  # courbes des tours (meilleur + derniers) pour la page « Comparer mes tours »
NBIN = 500  # points par tour (tous les 0,2 % de tour : ~10 m sur un circuit de 5 km)
RECENT = 10  # derniers tours propres gardés
COSTLY = DATA / "virages.json"  # par voiture et circuit : les virages où tu perdais le plus, pour le briefing suivant
COSTLY_LAPS = 4  # tours propres (calmes) avant de classer les virages
COSTLY_MIN = 0.05  # s : en dessous, rien à signaler
BEEP_LEAD = 0.12  # s : bip de freinage joué un peu avant le point, le temps que le son arrive au casque


def _extra(trace, extra) -> dict:
    """Angle du volant (-100 à 100 %) et position de la voiture (x, z en m) sur les mêmes NBIN cases."""
    if not extra or len(extra) != len(trace):
        return {}
    acc = [[0.0, 0.0, 0.0, 0, 0] for _ in range(NBIN)]
    for x, e in zip(trace, extra):
        st, px, pz = e
        i = min(NBIN - 1, max(0, int(x[0] * NBIN)))
        a = acc[i]
        if st is not None:
            a[0] += st * 100
            a[3] += 1
        if px is not None and pz is not None:
            a[1] += px
            a[2] += pz
            a[4] += 1
    out = {}
    if sum(1 for a in acc if a[3]) >= NBIN * 0.6:
        out["s"] = [round(a[0] / a[3]) if a[3] else None for a in acc]
    if sum(1 for a in acc if a[4]) >= NBIN * 0.6:
        out["x"] = [round(a[1] / a[4], 1) if a[4] else None for a in acc]
        out["z"] = [round(a[2] / a[4], 1) if a[4] else None for a in acc]
    for k in out:  # cases vides : on recopie la dernière valeur connue
        arr, last = out[k], None
        for i in list(range(NBIN)) * 2:
            if arr[i] is None:
                if last is not None:
                    arr[i] = last
            else:
                last = arr[i]
    return out


def _curve(trace) -> dict | None:
    """Vitesse (km/h), frein et gaz (%) moyennés sur NBIN cases le long du tour (trous bouchés)."""
    acc = [[0.0, 0.0, 0.0, 0] for _ in range(NBIN)]
    for x in trace:
        i = min(NBIN - 1, max(0, int(x[0] * NBIN)))
        a = acc[i]
        a[0] += x[1] * 3.6
        a[1] += (x[2] or 0) * 100
        a[2] += (x[3] or 0) * 100
        a[3] += 1
    have = [i for i in range(NBIN) if acc[i][3]]
    if len(have) < NBIN * 0.6:
        return None
    out = {"v": [None] * NBIN, "b": [None] * NBIN, "t": [None] * NBIN}
    for i in have:
        n = acc[i][3]
        out["v"][i] = round(acc[i][0] / n, 1)
        out["b"][i] = round(acc[i][1] / n)
        out["t"][i] = round(acc[i][2] / n)
    for k in out:  # cases vides : on recopie la dernière valeur connue
        arr, last = out[k], None
        for i in list(range(NBIN)) * 2:
            if arr[i] is None:
                if last is not None:
                    arr[i] = last
            else:
                last = arr[i]
    return out


APPROACH = 0.06  # on cherche le freinage jusqu'à 6 % de tour avant le virage
EXIT = 0.04  # et la remise des gaz jusqu'à 4 % après
GAP = {"course": 240.0}  # s entre deux conseils (en course on parle moins : ~1 tous les 2 tours)
GAP_DEFAULT = 40.0
CUE_LEAD = 12.0  # s : le conseil est dit au plus tôt 12 s avant le virage (au tour suivant)
CUE_MIN = 3.0  # s : à moins de 3 s du virage, trop tard pour le dire


def _rel(f: float, start: float) -> float:
    """Distance (en fraction de tour, avec signe) entre la position f et le début du virage."""
    return (f - start + 0.5) % 1 - 0.5


def cue_text(msg: str, between: int = 0) -> str:
    """« Virage 5 : tu freines trop tôt… » → « Prochain virage : tu freines trop tôt… » (toutes les langues :
    on enlève ce qui précède le premier deux-points). Un virage à passer avant (chicane) : « Au virage d'après : »."""
    body = re.sub(r"^[^:]{1,30}?\s?:\s*", "", msg, count=1)
    head = L("Au virage d'après : ", "The corner after next: ") if between else L("Prochain virage : ", "Next corner: ")
    return head + body


_SAID: dict[str, list[int]] = {}  # formulations dites récemment, par type de conseil (RefLap._pick)


class RefLap:
    def __init__(self, behavior) -> None:
        self.beh = behavior
        self.lock = threading.Lock()
        self.key = None
        self.ref = None  # {"lap": s, "L": m, "corners": {id: {...}}}
        self.lap = None
        self.trace = []  # tour en cours : (f, vitesse m/s, frein, gaz)
        self.extra = []  # en parallèle : (volant -1..1, x, z) pour la page Comparer
        self.clean = False
        self.pending = None  # tour terminé, en attente de son chrono officiel
        self.done = set()  # virages déjà comparés sur ce tour
        self.last_cmp = {}  # virage -> écarts du dernier tour (pour « où je perds du temps »)
        self.said_at = -999.0
        self.said_corner = {}  # virage -> tour du dernier conseil
        self.cue = None  # conseil en attente : dit au tour suivant, juste avant le virage
        # « les 3 virages qui coûtent » : temps de chaque virage à chaque tour propre et calme de la séance
        self.stats: dict[str, list[float]] = {}
        self.stats_key = None
        self.stats_laps = 0
        self.stats_t0 = time.time()
        self.lap_calm = True
        self.pending_calm = False
        # bip au point de freinage (essais, coupé par défaut) : réglé par app.py
        self.brake_beep = False
        self.beep = None  # fonction qui joue le bip (voice.Voice.brake_beep)
        self.beeped: set[str] = set()
        self.prev_f = None
        self._bp = (None, [])

    # ------------------------------------------------------------- fichiers
    @staticmethod
    def _file(key: str):
        return REFS / (re.sub(r"[^A-Za-z0-9_-]+", "_", key).strip("_") + ".json")

    def _load(self, key: str) -> None:
        self.key, self.ref, self.last_cmp, self.said_corner = key, None, {}, {}
        try:
            self.ref = json.loads(self._file(key).read_text(encoding="utf-8"))
        except Exception:
            pass

    def _keep_lap(self, trace, lap: float, L_m: float, extra=None) -> None:
        """Garde la courbe de ce tour (et du meilleur) pour la page « Comparer mes tours »."""
        cur = _curve(trace)
        if not cur:
            return
        cur.update(_extra(trace, extra))
        try:
            f = LAPS / self._file(self.key).name
            try:
                d = json.loads(f.read_text(encoding="utf-8"))
            except Exception:
                game, track, car, cond = (self.key.split(" | ") + ["", "", "", ""])[:4]
                d = {"key": self.key, "game": game, "track": track, "car": car, "best": None, "recent": [], "wet": cond == "pluie"}
            item = {"lap": round(lap, 3), "date": time.strftime("%Y-%m-%d %H:%M"), "L": round(L_m, 1), **cur}
            d["recent"] = ([item] + d.get("recent", []))[:RECENT]
            if not d.get("best") or lap < d["best"]["lap"] - 0.005:
                d["best"] = item
            LAPS.mkdir(parents=True, exist_ok=True)
            f.write_text(json.dumps(d, separators=(",", ":")), encoding="utf-8")
        except Exception as e:
            print(f"  Tours : écriture impossible ({e.__class__.__name__})")

    def _save(self, ref: dict) -> None:
        try:
            REFS.mkdir(parents=True, exist_ok=True)
            self._file(self.key).write_text(json.dumps(ref, indent=1, ensure_ascii=False), encoding="utf-8")
        except Exception as e:
            print(f"  Référence : écriture impossible ({e.__class__.__name__})")

    # ------------------------------------------------------------- mesures
    def _corner(self, trace, c, L_m):
        """Freinage, vitesse mini et remise des gaz pour un virage, à partir des mesures du tour."""
        s = c["start"]
        ln = (c["end"] - s) % 1
        full = [(_rel(x[0], s),) + tuple(x[1:]) + (None, None, 0)[len(x) - 4 :] for x in trace]
        full = [p for p in full if -APPROACH <= p[0] <= ln + EXIT]
        pts = [p[:4] for p in full]
        if len(pts) < 10:
            return None
        brake, prev = None, 1.0
        for r, v, b, t in pts:
            if r > ln * 0.6:
                break
            if b > 0.2 and prev < 0.1:
                brake = r
                break
            prev = b
        inside = [p for p in pts if -0.01 <= p[0] <= ln]
        if not inside:
            return None
        k = min(range(len(inside)), key=lambda i: inside[i][1])
        rv, vmin = inside[k][0], inside[k][1]
        thr = next((r for r, v, b, t in pts if r > rv and t > 0.8), None)
        m = lambda r: None if r is None else round(r * L_m, 1)
        out = {"s": round(s, 4), "b": m(brake), "v": round(vmin * 3.6, 1), "t": m(thr)}
        out.update(self._line(full, rv, ln))
        return out

    @staticmethod
    def _line(full, rv, ln) -> dict:
        """Trajectoire au point de corde (vitesse mini) et en sortie : distance au bord de piste le plus proche
        (mPathLateral / mTrackEdge, en mètres, négatif = roues dehors) et vibreurs. Sert aux conseils de ligne,
        dits en mots de pilote (« tu ne vas pas chercher la corde »), jamais en mètres."""

        def room(p):
            pl, edge = p[4], p[5]
            if pl is None or edge is None or abs(edge) < 2:
                return None
            return abs(edge) - abs(pl)  # place jusqu'au bord, côté où se trouve la voiture

        apex = [p for p in full if abs(p[0] - rv) <= 0.004]
        exitp = [p for p in full if ln <= p[0] <= ln + EXIT]
        ra = [room(p) for p in apex if room(p) is not None]
        rx = [room(p) for p in exitp if room(p) is not None]
        if not ra or not rx:
            return {}
        return {
            "ae": round(min(ra), 2),
            "ac": int(any(p[6] >= 2 for p in apex)),
            "xe": round(min(rx), 2),
            "xc": int(any(p[6] >= 2 for p in exitp)),
            "as": 1 if (apex[len(apex) // 2][4] or 0) >= 0 else -1,
        }

    def _all_corners(self, trace, L_m):
        out = {}
        for c in self.beh.map.corners():
            r = self._corner(trace, c, L_m)
            if r:
                out[str(c["id"])] = r
        return out

    # ------------------------------------------------------------- en direct
    def feed(self, m: dict | None, s, say) -> None:
        if not m or not s or not s.track or not s.track_len:
            return
        with self.lock:
            import conditions

            # au mouillé : tour de référence et conseils à part (on ne compare pas un virage sous la pluie au sec)
            key = f"{getattr(s, 'game', 'lmu')} | {s.track} | {s.car or s.car_class}" + conditions.tag(conditions.wet(s))
            if key != self.key:
                self._load(key)
                self.lap, self.trace, self.extra, self.pending = None, [], [], None
            self._sync(s)
            self._resolve(s)
            if self.lap is None:
                self.lap = m["lap"]
            if m["lap"] != self.lap:
                if self.brake_beep and m["lap"] > self.lap and not (self.clean and len(self.trace) > 200 and self.trace[0][0] < 0.03):
                    why = "tour invalide ou passage au stand" if not self.clean else "tour incomplet"
                    print(f"  Bip de freinage : tour pas retenu ({why})")
                if m["lap"] > self.lap and self.clean and len(self.trace) > 200 and self.trace[0][0] < 0.03:
                    self.pending = (self.trace, getattr(self, "mid_last", None), time.monotonic(), s.track_len, self.extra)
                    self.pending_calm = self.lap_calm
                self.lap, self.trace, self.extra, self.done = m["lap"], [], [], set()
                self.lap_calm = True
                self.beeped = set()
                self.clean, self.lap_t0 = not m["pits"], time.monotonic()
            # « tour invalide » du jeu : lu 5 fois/s, il traîne un instant après la ligne (c'était l'ancien tour)
            if m["pits"] or (s.lap_invalid and time.monotonic() - getattr(self, "lap_t0", 0) > 1.5):
                self.clean = False
            if m["pits"]:
                return
            if 0.4 < m["f"] < 0.6:
                self.mid_last = s.last_lap  # chrono du tour PRÉCÉDENT : il changera quand ce tour-ci sera fini
            self.trace.append(
                (m["f"], m["speed"], m.get("brk") or 0.0, m.get("thr") or 0.0, m.get("pl"), m.get("edge"), m.get("curb") or 0)
            )
            me = next((o for o in (s.cars or []) if o.get("me")), None)
            st = m.get("steer")
            self.extra.append(
                (float(st) if isinstance(st, (int, float)) else None, me.get("x") if me else None, me.get("z") if me else None)
            )
            # bataille / trafic : une voiture à moins de ~150 m devant ou ~100 m derrière. On le retient quelques
            # secondes pour ne pas comparer un virage pris en défense, en attaque ou côte à côte.
            L_m, f = s.track_len, m["f"]
            if any(
                not o.get("me")
                and not o.get("pits")
                and o.get("spd", 0) > 5
                and (((o.get("f", 0) - f) % 1) * L_m < 150 or ((f - o.get("f", 0)) % 1) * L_m < 100)
                for o in (s.cars or [])
            ):
                self.close_t = time.monotonic()
            calm = not s.yellow and s.game_phase != 6 and not (s.session == "course" and s.laps_done < 2)
            if not calm:
                self.lap_calm = False  # drapeau jaune, neutralisation, premier tour : pas compté dans les virages qui coûtent
            if self.brake_beep and self.beep and s.session not in {"course", "qualif"} and not s.yellow:
                self._brake_cue(m["f"], m["speed"], L_m)
            elif self.brake_beep and s.session in {"course", "qualif"} and not getattr(self, "_beep_note", False):
                self._beep_note = True
                print(f"  Bip de freinage : seulement en essais (séance actuelle : {s.session})")
            import behavior

            if self.ref and self.clean and calm and behavior.COACH:
                self._compare(m["f"], s, say)
            if self.cue and calm:
                self._say_cue(m["f"], m["speed"], s, say)

    def _resolve(self, s) -> None:
        """Le chrono du tour arrive un peu après le passage de la ligne : on attend qu'il change."""
        if not self.pending:
            return
        trace, before, t0, L_m, extra = (tuple(self.pending) + (None,))[:5]
        if s.last_lap and s.last_lap != before:
            self.pending = None
            lap = s.last_lap
            if 20 < lap < 1200:
                self._keep_lap(trace, lap, L_m, extra)
                if self.pending_calm:
                    self._add_stats(trace, L_m)
            if not self.ref or lap < self.ref.get("lap", 9e9) - 0.005:
                corners = self._all_corners(trace, L_m)
                if self.brake_beep and len(corners) < max(1, len(self.beh.map.corners()) // 2):
                    print(f"  Bip de freinage : tour pas retenu ({len(corners)} virages mesurés sur {len(self.beh.map.corners())})")
                if len(corners) >= max(1, len(self.beh.map.corners()) // 2):
                    self.ref = {"lap": round(lap, 3), "L": round(L_m, 1), "date": time.strftime("%Y-%m-%d %H:%M"), "corners": corners}
                    self._save(self.ref)
                    print(f"  Référence : nouveau meilleur tour {lap:.3f} s ({self.key})")
        elif time.monotonic() - t0 > 12:
            self.pending = None

    def _say_cue(self, f: float, speed: float, s, say) -> None:
        """Le conseil gardé est dit au tour suivant, en arrivant sur le virage : à la sortie du virage d'avant, ou
        CUE_LEAD secondes avant s'il y a une longue ligne droite. Trop tard (moins de CUE_MIN s) : on laisse tomber."""
        q = self.cue
        if self.lap is None or self.lap == q["lap"]:
            return  # même tour : on attend le prochain passage
        corners = self.beh.map.corners()
        c = next((x for x in corners if str(x["id"]) == q["cid"]), None)
        if c is None or self.lap - q["lap"] > 1:
            self.cue = None
            return
        r = _rel(f, c["start"])
        if r >= 0:
            self.cue = None  # déjà dans le virage (ou passé)
            return
        t = -r * s.track_len / max(speed or 0.0, 10.0)
        if t > CUE_LEAD:
            return
        if t < CUE_MIN:
            self.cue = None
            return
        if any(x is not c and 0 <= _rel(f, x["start"]) <= (x["end"] - x["start"]) % 1 for x in corners):
            return  # encore dans le virage d'avant : on attend d'en sortir
        # virages à passer avant celui-là (chicane, enchaînement) : « au virage d'après », au-delà on ne dit rien
        between = sum(1 for x in corners if x is not c and r < _rel(f, x["start"]) < 0)
        if between > 1:
            return
        self.cue = None
        self.said_at = time.monotonic()
        say(None, cue_text(q["msg"], between))

    def _compare(self, f: float, s, say) -> None:
        L_m = s.track_len
        for c in self.beh.map.corners():
            cid = str(c["id"])
            if cid in self.done:
                continue
            ln = (c["end"] - c["start"]) % 1
            r = _rel(f, c["start"])
            if not (ln + EXIT + 0.005 < r < ln + EXIT + 0.05):
                continue
            self.done.add(cid)
            # une voiture proche pendant ce virage (ou dans les 10 s avant) : on ne compare pas, le trafic fausse tout
            if time.monotonic() - getattr(self, "close_t", -1e9) < 10:
                continue
            ref = self.ref["corners"].get(cid)
            if not ref or abs(_rel(ref["s"], c["start"])) > 0.01:  # carte du circuit changée : on ne compare pas
                continue
            cur = self._corner(self.trace, c, L_m)
            if not cur:
                continue
            d = {
                "early": (ref["b"] - cur["b"]) if ref["b"] is not None and cur["b"] is not None else 0.0,
                "dv": cur["v"] - ref["v"],
                "late": (cur["t"] - ref["t"]) if ref["t"] is not None and cur["t"] is not None else 0.0,
                "line": self._line_diff(ref, cur),
            }
            if d["dv"] < -30 or abs(d["early"]) > 80 or d["late"] > 80:  # incident, voiture devant, ralentissement
                continue
            self.last_cmp[cid] = d
            msg = self._advice(cid, d)
            import behavior

            if s.session == "course" and not behavior.COACH_RACE:
                continue  # réglage : pas de conseils virage en course (toujours dispo si tu demandes)
            now = time.monotonic()
            if self.cue:
                continue  # un conseil attend déjà d'être dit
            if not msg or now - self.said_at < GAP.get(s.session, GAP_DEFAULT):
                continue
            if self.lap - self.said_corner.get(cid, -99) < 3:
                continue
            # dit au tour suivant, juste avant ce virage (retour d'un joueur, 17/12 : dit tout de suite, il arrivait
            # 2 virages plus loin, et « virage 5 » ne parle à personne)
            self.said_corner[cid] = self.lap
            self.cue = {"cid": cid, "msg": msg, "lap": self.lap}

    @staticmethod
    def _line_diff(ref: dict, cur: dict) -> str | None:
        """Ce qui change dans la trajectoire par rapport au meilleur tour : "corde", "vibreur", "large", "largeur"."""
        if "ae" not in ref or "ae" not in cur:
            return None  # référence enregistrée avant les conseils de ligne
        if cur["xe"] < -0.8 and ref["xe"] > -0.3:
            return "large"  # roues dehors en sortie, pas à la référence
        if ref["as"] == cur["as"] and cur["ae"] - ref["ae"] > 1.2 and ref["ae"] < 1.0:
            return "vibreur" if ref["ac"] and not cur["ac"] else "corde"
        if ref["xe"] < 0.8 and cur["xe"] - ref["xe"] > 1.5:
            return "largeur"  # n'utilise pas toute la largeur en sortie
        return None

    @staticmethod
    def _pick(kind: str, opts: list[str]) -> str:
        """Une des formulations, jamais une des deux dernières dites pour ce type de conseil (retour de Laurent, 17/12 :
        « on entend toujours la même chose »)."""
        last = _SAID.get(kind, [])
        idx = [i for i in range(len(opts)) if i not in last] or list(range(len(opts)))
        i = random.choice(idx)
        _SAID[kind] = ([i] + last)[:2]
        return opts[i]

    @staticmethod
    def _advice(cid: str, d: dict) -> str | None:
        # Toutes les phrases commencent par « Virage N : » : sobriete._TECH les garde pour les essais (pas en course).
        e, dv, late = round(d["early"]), round(d["dv"]), round(d["late"])
        line = d.get("line")
        pick = RefLap._pick
        if line == "large":
            return pick(
                "large",
                [
                    L(
                        f"Virage {cid} : tu sors trop large, tu mets les roues dehors en sortie. Patiente un peu avant de remettre les gaz.",
                        f"Turn {cid}: you're running wide on exit, wheels off. Wait a touch before getting on the power.",
                    ),
                    L(
                        f"Virage {cid} : les roues sortent de la piste en sortie. Attends d'avoir redressé pour accélérer fort.",
                        f"Turn {cid}: wheels off on the exit. Wait until the wheel is straighter before full throttle.",
                    ),
                    L(
                        f"Virage {cid} : trop large à la sortie, garde la voiture sur la piste, une demi-seconde de patience aux gaz.",
                        f"Turn {cid}: too wide on exit, keep it on track, a little more patience on the throttle.",
                    ),
                ],
            )
        if line and (dv <= -2 or late >= 10):
            if line == "vibreur":
                return pick(
                    "vibreur",
                    [
                        L(
                            f"Virage {cid} : va chercher le vibreur à la corde, comme à ton meilleur tour.",
                            f"Turn {cid}: use the apex kerb, like on your best lap.",
                        ),
                        L(
                            f"Virage {cid} : à ton meilleur tour tu mordais le vibreur intérieur, reprends-le.",
                            f"Turn {cid}: on your best lap you clipped the inside kerb, use it again.",
                        ),
                        L(
                            f"Virage {cid} : tu peux couper un peu plus, le vibreur à la corde passe bien.",
                            f"Turn {cid}: you can cut a bit more, the apex kerb is fine to use.",
                        ),
                    ],
                )
            if line == "corde":
                return pick(
                    "corde",
                    [
                        L(
                            f"Virage {cid} : tu es loin de la corde, resserre ta trajectoire.",
                            f"Turn {cid}: you're missing the apex, tighten your line.",
                        ),
                        L(
                            f"Virage {cid} : tu passes trop loin de l'intérieur, rapproche-toi de la corde.",
                            f"Turn {cid}: too far from the inside, get closer to the apex.",
                        ),
                        L(
                            f"Virage {cid} : corde manquée, vise plus près de l'intérieur.",
                            f"Turn {cid}: apex missed, aim closer to the inside.",
                        ),
                    ],
                )
            if line == "largeur":
                return pick(
                    "largeur",
                    [
                        L(
                            f"Virage {cid} : utilise toute la largeur en sortie, tu pourras remettre les gaz plus tôt.",
                            f"Turn {cid}: use all the track on exit, you'll get on the power earlier.",
                        ),
                        L(
                            f"Virage {cid} : laisse la voiture aller jusqu'au bord en sortie, tu accéléreras plus tôt.",
                            f"Turn {cid}: let the car run out to the edge on exit, you'll be on the power sooner.",
                        ),
                        L(
                            f"Virage {cid} : il reste de la piste en sortie, sers-t'en pour ouvrir plus tôt.",
                            f"Turn {cid}: there's track left on exit, use it to open up earlier.",
                        ),
                    ],
                )
        # en mots d'ingénieur, jamais en mètres ni en km/h (« tu freines 26 m plus tôt » ne sonne pas pro)
        if e >= 15 and dv < 3:
            big = e >= 30
            return pick(
                "tot",
                [
                    L(
                        f"Virage {cid} : tu freines {'beaucoup ' if big else ''}trop tôt, il y a du temps à prendre. Retarde ton point de freinage.",
                        f"Turn {cid}: you're braking {'way ' if big else ''}too early, there's time there. Push your braking point later.",
                    ),
                    L(
                        f"Virage {cid} : tu peux freiner plus tard, tu laisses du temps à l'entrée.",
                        f"Turn {cid}: you can brake later, you're leaving time on entry.",
                    ),
                    L(
                        f"Virage {cid} : freinage {'nettement ' if big else ''}en avance sur ta référence, attaque plus tard.",
                        f"Turn {cid}: braking {'well ' if big else ''}ahead of your reference, go in deeper.",
                    ),
                    L(
                        f"Virage {cid} : décale ton freinage {'bien ' if big else ''}plus loin, la voiture le supporte.",
                        f"Turn {cid}: move your braking point {'well ' if big else ''}later, the car can take it.",
                    ),
                    L(
                        f"Virage {cid} : tu es sur les freins avant ton repère habituel, garde le pied droit un peu plus longtemps.",
                        f"Turn {cid}: you're on the brakes before your usual marker, stay flat a little longer.",
                    ),
                ],
            )
        if e <= -15 and dv <= -4:
            return pick(
                "tard",
                [
                    L(
                        f"Virage {cid} : tu freines trop tard et tu perds de la vitesse au point de corde. Freine un peu plus tôt, tu sortiras plus vite.",
                        f"Turn {cid}: you're braking too late and losing apex speed. Brake a touch earlier, you'll exit faster.",
                    ),
                    L(
                        f"Virage {cid} : tu en mets trop à l'entrée, la vitesse de passage chute. Reviens à ton point de freinage habituel.",
                        f"Turn {cid}: you're overdoing the entry, the minimum speed drops. Go back to your usual braking point.",
                    ),
                    L(
                        f"Virage {cid} : freinage trop tardif, tu arrives trop vite et tu ressors lentement. Un peu plus tôt, ce sera plus rapide.",
                        f"Turn {cid}: braking too late, you arrive too fast and exit slow. A bit earlier will be quicker.",
                    ),
                    L(
                        f"Virage {cid} : tu plonges trop tard, la voiture ne tourne plus. Anticipe ton freinage.",
                        f"Turn {cid}: you're diving in too late, the car won't turn. Brake a little sooner.",
                    ),
                ],
            )
        if dv <= -6:
            big = dv <= -12
            return pick(
                "passage",
                [
                    L(
                        f"Virage {cid} : tu passes {'nettement ' if big else ''}moins vite qu'à ton meilleur tour. Porte plus de vitesse au point de corde.",
                        f"Turn {cid}: you're {'much ' if big else ''}slower than your best lap through there. Carry more speed to the apex.",
                    ),
                    L(
                        f"Virage {cid} : vitesse de passage en dessous de ta référence. Relâche le frein plus tôt et laisse rouler la voiture.",
                        f"Turn {cid}: minimum speed below your reference. Release the brake earlier and let the car roll.",
                    ),
                    L(
                        f"Virage {cid} : tu es trop lent au milieu du virage, fais-lui confiance, la voiture peut en prendre plus.",
                        f"Turn {cid}: too slow mid-corner, trust it, the car can take more.",
                    ),
                    L(
                        f"Virage {cid} : tu freines trop fort, tu arrives à la corde au ralenti. Garde plus d'élan.",
                        f"Turn {cid}: you're over-braking, you reach the apex crawling. Keep more momentum.",
                    ),
                    L(
                        f"Virage {cid} : il manque de la vitesse au point de corde, lâche les freins un peu plus tôt.",
                        f"Turn {cid}: missing speed at the apex, come off the brakes a bit earlier.",
                    ),
                ],
            )
        if late >= 20:
            return pick(
                "gaz",
                [
                    L(
                        f"Virage {cid} : tu remets les gaz trop tard. Ouvre plus tôt pour mieux sortir.",
                        f"Turn {cid}: you're late on the throttle. Get on it earlier for a better exit.",
                    ),
                    L(
                        f"Virage {cid} : sortie timide, tu peux accélérer plus tôt qu'en ce moment.",
                        f"Turn {cid}: hesitant exit, you can get on the power sooner.",
                    ),
                    L(
                        f"Virage {cid} : dès que tu vois la sortie, remets les gaz, tu attends trop.",
                        f"Turn {cid}: as soon as you see the exit, get on the throttle, you're waiting too long.",
                    ),
                    L(
                        f"Virage {cid} : la corde est passée, tu peux déjà accélérer, progressivement.",
                        f"Turn {cid}: once past the apex you can already get on the power, smoothly.",
                    ),
                ],
            )
        return None

    # ------------------------------------------------------------- bip au point de freinage (essais)
    def _brake_points(self) -> list[tuple[float, str]]:
        """Où tu commençais à freiner sur ton meilleur tour, virage par virage (position dans le tour)."""
        if self._bp[0] is not self.ref:
            pts = []
            ref = self.ref or {}
            L_ref = ref.get("L") or 0
            for cid, c in (ref.get("corners") or {}).items():
                if c.get("b") is not None and c.get("s") is not None and L_ref:
                    pts.append(((c["s"] + c["b"] / L_ref) % 1, str(cid)))
            self._bp = (self.ref, sorted(pts))
            if self.brake_beep:  # 29/12 (un joueur : « je n'entends pas le bip ») : dire dans le journal s'il est prêt
                print(f"  Bip de freinage : {len(pts)} points de freinage pris sur ton meilleur tour")
        return self._bp[1]

    def _brake_cue(self, f: float, speed: float, L_m: float) -> None:
        """Un petit bip quand tu arrives au point où tu freinais sur ton meilleur tour (une fois par virage et par tour)."""
        prev, self.prev_f = self.prev_f, f
        pts = self._brake_points()
        if not pts or prev is None or not L_m or speed < 15:
            return
        step = (f - prev) % 1
        if step > 0.02:
            return  # saut (retour au stand, téléportation) : pas de bip
        lead = speed * BEEP_LEAD / L_m
        for fb, cid in pts:
            target = (fb - lead) % 1
            if cid not in self.beeped and 0 < (target - prev) % 1 <= step:
                self.beeped.add(cid)
                try:
                    self.beep()
                except Exception:
                    pass

    # ------------------------------------------------------------- virages qui coûtent
    def _sync(self, s) -> None:
        """Nouvelle séance (autre voiture, circuit, séance, ou tours qui repartent de zéro) : on repart de zéro."""
        sk = (self.key, getattr(s, "session_code", None))
        laps = getattr(s, "laps_done", 0) or 0
        if sk != self.stats_key or laps < self.stats_laps:
            self.stats_key, self.stats, self.stats_t0 = sk, {}, time.time()
        self.stats_laps = laps

    def _zone_times(self, trace, L_m) -> dict[str, float]:
        """Temps passé dans chaque virage (du début du freinage à la sortie), d'après la vitesse sur la courbe du tour."""
        cur = _curve(trace)
        if not cur or not L_m:
            return {}
        v, out, step = cur["v"], {}, L_m / NBIN
        for c in self.beh.map.corners():
            n = int((((c["end"] - c["start"]) % 1) + APPROACH + EXIT) * NBIN)
            i0 = int(((c["start"] - APPROACH) % 1) * NBIN)
            out[str(c["id"])] = sum(step / max((v[(i0 + k) % NBIN] or 0) / 3.6, 1.0) for k in range(n))
        return out

    def _add_stats(self, trace, L_m) -> None:
        for cid, t in self._zone_times(trace, L_m).items():
            self.stats.setdefault(cid, []).append(t)
        self._save_costly()

    def costly(self, n: int = 3) -> list[dict]:
        """Les virages où tu perds le plus, en moyenne, par rapport à ton meilleur passage de la séance."""
        out = []
        for cid, ts in list(self.stats.items()):
            if len(ts) >= COSTLY_LAPS:
                loss = statistics.median(ts) - min(ts)
                if loss >= COSTLY_MIN:
                    out.append((loss, cid, len(ts)))
        out.sort(reverse=True)
        names = {}
        try:
            import cornernames

            names = dict(cornernames.ACTIVE or {})
        except Exception:
            pass
        return [
            {"id": cid, "perte": round(loss, 2), "tours": k, "nom": list(names[int(cid)]) if int(cid) in names else None}
            for loss, cid, k in out[:n]
        ]

    def _save_costly(self) -> None:
        top = self.costly()
        if not top or not self.key:
            return
        try:
            try:
                d = json.loads(COSTLY.read_text(encoding="utf-8"))
            except Exception:
                d = {}
            d[self.key] = {"t": round(time.time()), "date": time.strftime("%Y-%m-%d %H:%M"), "corners": top}
            COSTLY.parent.mkdir(parents=True, exist_ok=True)
            COSTLY.write_text(json.dumps(d, ensure_ascii=False, indent=1), encoding="utf-8")
        except Exception as e:
            print(f"  Virages : écriture impossible ({e.__class__.__name__})")

    def session_text(self) -> str:
        """« Où je perds du temps ? » : le virage qui te coûte le plus sur la séance."""
        top = self.costly(1)
        if not top:
            return ""
        a, x = top[0]["id"], dec(f"{top[0]['perte']:.1f}")
        if top[0]["perte"] < 0.15:
            return L(
                f"Sur la séance, c'est au virage {a} que tu perds le plus, mais à peine : un dixième par tour.",
                f"Over the session, turn {a} is where you lose the most, but barely: a tenth a lap.",
            )
        if top[0]["perte"] >= 2:
            return L(
                f"Sur la séance, c'est au virage {a} que tu perds le plus : {x} secondes par tour en moyenne.",
                f"Over the session, turn {a} is where you lose the most: {x} seconds a lap on average.",
            )
        return L(
            f"Sur la séance, c'est au virage {a} que tu perds le plus : {x} seconde par tour en moyenne.",
            f"Over the session, turn {a} is where you lose the most: {x} seconds a lap on average.",
        )

    def last_time_text(self, s) -> str:
        """Briefing : là où tu perdais le plus la dernière fois sur ce circuit avec cette voiture."""
        try:
            import conditions

            key = f"{getattr(s, 'game', 'lmu')} | {s.track} | {s.car or s.car_class}" + conditions.tag(conditions.wet(s))
            with self.lock:
                if key == self.key:
                    self._sync(s)
                t0 = self.stats_t0 if key == self.key else time.time()
            e = json.loads(COSTLY.read_text(encoding="utf-8")).get(key) or {}
        except Exception:
            return ""
        ids = [c["id"] for c in e.get("corners", [])][:3]
        if not ids or e.get("t", 0) >= t0:
            return ""  # rien, ou c'est déjà cette séance-ci
        if len(ids) == 1:
            return L(
                f"La dernière fois ici, c'est au virage {ids[0]} que tu perdais le plus de temps.",
                f"Last time here, turn {ids[0]} is where you lost the most time.",
            )
        if len(ids) == 2:
            return L(
                f"La dernière fois ici, tu perdais le plus de temps au virage {ids[0]} et au virage {ids[1]}.",
                f"Last time here, you lost the most time at turn {ids[0]} and turn {ids[1]}.",
            )
        return L(
            f"La dernière fois ici, tu perdais le plus de temps au virage {ids[0]}, au virage {ids[1]} et au virage {ids[2]}.",
            f"Last time here, you lost the most time at turn {ids[0]}, turn {ids[1]} and turn {ids[2]}.",
        )

    # ------------------------------------------------------------- questions
    def report(self) -> str:
        with self.lock:
            if not self.ref:
                return L(
                    "Je n'ai pas encore de tour de référence pour cette voiture ici : fais un tour propre et valide.",
                    "I don't have a reference lap for this car here yet: do a clean, valid lap.",
                )
            score = lambda d: max(d["early"] / 10, -d["dv"] / 3, d["late"] / 15, 1.5 if d.get("line") == "large" else 0)
            worst = sorted(((score(d), cid, d) for cid, d in self.last_cmp.items() if score(d) >= 1), reverse=True)[:3]
            if not worst:
                return L(
                    "Par rapport à ton meilleur tour, rien de net à signaler, tu es dans tes marques.",
                    "Compared to your best lap, nothing clear to report, you're on your marks.",
                )
            parts = []
            for _, cid, d in worst:
                ln = {
                    "corde": L("loin de la corde", "missing the apex"),
                    "vibreur": L("tu ne prends pas le vibreur à la corde", "not using the apex kerb"),
                    "large": L("tu sors trop large", "running wide on exit"),
                    "largeur": L("tu n'utilises pas toute la largeur en sortie", "not using all the track on exit"),
                }.get(d.get("line"))
                if ln:
                    parts.append(L(f"virage {cid}, {ln}", f"turn {cid}, {ln}"))
                elif d["early"] >= 10:
                    parts.append(L(f"virage {cid}, tu freines trop tôt", f"turn {cid}, braking too early"))
                elif d["dv"] <= -3:
                    parts.append(L(f"virage {cid}, pas assez de vitesse au point de corde", f"turn {cid}, not enough apex speed"))
                else:
                    parts.append(L(f"virage {cid}, tu remets les gaz trop tard", f"turn {cid}, late on the throttle"))
            return L("Par rapport à ton meilleur tour : ", "Compared to your best lap: ") + " ; ".join(parts) + "."
