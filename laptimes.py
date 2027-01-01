"""
Chronos : records personnels par circuit et comparaison par secteurs.

- records.json garde, pour chaque circuit + catégorie, ton meilleur tour valide
  (avec ses secteurs), la voiture et la date, plus tes meilleurs secteurs isolés.
- Après chaque tour : écart secteur par secteur avec la voiture devant et
  derrière dans ta catégorie (sur leur dernier tour).
"""

from __future__ import annotations

import json
import time
from pathlib import Path

from telemetry import Snapshot
import annonces
import i18n
import conditions
from i18n import L as tr, dec

HERE = Path(__file__).parent
from paths import DATA  # noqa: E402

RECORDS = DATA / "records.json"
TRACES = DATA / "traces"  # temps de passage du tour record (pour le delta en direct)
BINS = 200
# delta de l'overlay : par rapport au meilleur tour de la SÉANCE (comme dans les jeux, et comme la ligne MEILLEUR de
# l'overlay), ou au RECORD de toujours sur ce circuit et cette voiture. 23/12, Laurent : « l'information n'est pas bonne »
# (le delta était calculé sur le record alors que l'overlay affiche le meilleur de la séance). Réglé par app.py.
DELTA_REF = "session"
COMPARE_EVERY = 5  # annonce de comparaison tous les 5 tours
MAX_SECTOR_GAP = 2.5  # au-delà, la comparaison n'a pas de sens (arrêt au stand, incident, trafic)
NOTABLE = 0.25  # écart de secteur (s) jugé important
RECORD_HOOKS: list = []  # appelés après l'enregistrement d'un nouveau record perso (envoi au site, siteapex.kick)
LAP_HOOKS: list = []  # appelés avec (snap, tour, secteurs) après chaque tour valide sur le sec (défi de la semaine)


def fmt_lap(t: float | None) -> str:
    if not t:
        return "–"
    m, r = divmod(t, 60)
    return f"{int(m)}:{r:06.3f}"


def _pb_mood() -> str:
    """Hors course, un mot selon la personnalité de l'ingé après un record perso (rien pour l'ingé pro)."""
    from phrases import persona

    m = persona(
        "pb",
        [],
        chaleureux=[
            ("Bravo, c'est magnifique !", "Well done, that's beautiful!"),
            ("Superbe, tu progresses !", "Superb, you're improving!"),
        ],
        taquin=[
            ("Le chrono n'en revient pas.", "The stopwatch can't believe it."),
            ("On va devoir racheter un chrono.", "We'll need a new stopwatch."),
        ],
    )
    return " " + m if m else ""


def _say_lap(t: float) -> str:
    m, r = divmod(t, 60)
    return dec(f"{int(m)} minute {r:.2f}") if m else dec(tr(f"{r:.2f} secondes", f"{r:.2f} seconds"))


MOIS = [
    ("janvier", "January"),
    ("février", "February"),
    ("mars", "March"),
    ("avril", "April"),
    ("mai", "May"),
    ("juin", "June"),
    ("juillet", "July"),
    ("août", "August"),
    ("septembre", "September"),
    ("octobre", "October"),
    ("novembre", "November"),
    ("décembre", "December"),
]


def _say_date(d: str) -> str:
    try:
        j, m, a = d.split("/")
        fr_m, en_m = MOIS[int(m) - 1]
        if i18n.LANG == "en":
            return f"{en_m} {int(j)}"
        return f"{int(j)} {tr(fr_m, en_m)}"
    except Exception:
        return d


def _dixiemes(x: float) -> str:
    d = round(abs(x) * 10)
    if d == 0:
        return tr("moins d'un dixième", "less than a tenth")
    if d >= 10:
        return dec(tr(f"{abs(x):.1f} seconde{'s' if abs(x) >= 2 else ''}", f"{abs(x):.1f} seconds"))
    return tr(f"{d} dixième{'s' if d > 1 else ''}", f"{d} tenth{'s' if d > 1 else ''}")


def close_to_best(lap: float, best: float) -> bool:
    """29/12 (journal d'un joueur : « 7 minute 1,64, à 338,5 secondes du record ») : en essais et en qualif, on ne
    compare au record qu'un tour qui en est proche. Un tour avec un passage au garage, une sortie ou un tête-à-queue,
    un vrai ingé n'en parle pas."""
    return best <= lap <= best + max(5.0, 0.06 * best)


class LapTimes:
    def __init__(self) -> None:
        try:
            self.records = json.loads(RECORDS.read_text(encoding="utf-8"))
        except Exception:
            self.records = {}
        self._laps_seen = None
        self._invalid = False
        self._in_pits = False
        self._lap_count = 0
        self.last = {}  # dernière analyse pour l'UI / les questions
        self.trace = [None] * BINS  # tour en cours : temps de passage par case
        self.ref = None  # tour de référence choisi (DELTA_REF), sinon l'autre
        self.ref_kind = ""
        self.rec_ref = None  # temps de passage du record (fichier traces)
        self.ses_ref = None  # temps de passage du meilleur tour de la séance
        self.ref_key = None
        self.session_best = None
        self.delta = None
        self._wet_lap = False  # clé du tour en cours : piste mouillée ?
        self._wet_n = [0, 0]  # [échantillons mouillés, total] sur le tour en cours
        self._mixed = False  # tour fini à moitié sec, à moitié mouillé : on ne le compare à rien
        self._wet_said = None
        # Vmax : vitesse max du tour en cours, celle du dernier tour, et la référence (3 premiers tours propres)
        self._vmax_cur = 0.0
        self._vmax_tow = False  # aspiration au moment de la Vmax (voiture juste devant)
        self._vmax_flag = False  # drapeau jaune / safety car pendant le tour
        self.vmax_last = None  # (km/h, aspiration ?)
        self.vmax_refs = []  # Vmax des premiers tours propres de la séance (km/h)

    # ------------------------------------------------------------- delta en direct
    def _trace_file(self, key: str) -> Path:
        import re

        return TRACES / (re.sub(r"[^A-Za-z0-9_-]+", "_", key).strip("_") + ".json")

    def _load_ref(self, s: Snapshot) -> None:
        self._migrate(s)
        key = self.key(s)
        if key == self.ref_key:
            return
        self.ref_key, self.ref, self.ref_kind, self.session_best = key, None, "", None
        self.rec_ref = self.ses_ref = None
        try:
            self.rec_ref = json.loads(self._trace_file(key).read_text(encoding="utf-8"))["t"]
        except Exception:
            pass
        self._pick_ref()

    def _pick_ref(self) -> None:
        """Référence du delta selon le réglage ; l'autre en secours (pas encore de tour dans la séance, pas de record)."""
        if DELTA_REF == "record":
            pick = [(self.rec_ref, "record"), (self.ses_ref, "session")]
        else:
            pick = [(self.ses_ref, "session"), (self.rec_ref, "record")]
        self.ref, self.ref_kind = next(((r, k) for r, k in pick if r), (None, ""))

    @staticmethod
    def _at(tr: list, f: float) -> float | None:
        x = f * BINS
        i = int(x)
        if i >= BINS:
            return None
        a = tr[i]
        b = tr[i + 1] if i + 1 < BINS else None
        if a is None:
            return None
        return a + (b - a) * (x - i) if b is not None and b >= a else a

    def _feed_trace(self, s: Snapshot) -> None:
        self._load_ref(s)
        if s.lap_time is None or s.in_pits:
            self.delta = None
            return
        self._pick_ref()  # le réglage a pu changer
        i = min(BINS - 1, int(s.lap_frac * BINS))
        if self.trace[i] is None:
            self.trace[i] = s.lap_time
        r = self._at(self.ref, s.lap_frac) if self.ref and s.lap_frac > 0.02 else None
        self.delta = round(s.lap_time - r, 2) if r is not None and abs(s.lap_time - r) < 30 else None

    def _close_trace(self, s: Snapshot, lap: float, valid: bool, is_record: bool) -> None:
        tr, self.trace = self.trace, [None] * BINS
        full = sum(1 for x in tr if x is not None) >= 40
        if not valid or not full:
            return
        tr[-1] = tr[-1] if tr[-1] is not None else lap
        # trous : on bouche par interpolation
        last = 0.0
        for i in range(BINS):
            if tr[i] is None:
                j = next((k for k in range(i + 1, BINS) if tr[k] is not None), None)
                nxt = tr[j] if j is not None else lap
                tr[i] = last + (nxt - last) / ((j or BINS) - i + 1)
            last = tr[i]
        if is_record:
            TRACES.mkdir(parents=True, exist_ok=True)
            self._trace_file(self.key(s)).write_text(json.dumps({"lap": lap, "t": [round(x, 3) for x in tr]}), encoding="utf-8")
            self.rec_ref = tr
        if self.session_best is None or lap < self.session_best:
            self.session_best = lap
            self.ses_ref = tr
        self._pick_ref()

    def key(self, s: Snapshot) -> str:
        # un record par circuit, catégorie ET voiture : une Ferrari qu'on ne conduit jamais n'est pas comparée au
        # record fait en Toyota. Au mouillé, à part : on ne compare pas un tour sous la pluie au record du sec.
        cls = s.car_class or "Inconnue"
        model = (getattr(s, "car_model", "") or s.car or "").replace(" | ", " ").strip()
        return f"{s.track} | {cls}" + (f" | {model}" if model and model != cls else "") + conditions.tag(self._wet_lap)

    def _old_key(self, s: Snapshot) -> str:
        """Clé des versions d'avant (circuit + catégorie seulement)."""
        return f"{s.track} | {s.car_class or 'Inconnue'}" + conditions.tag(self._wet_lap)

    def _migrate(self, s: Snapshot) -> None:
        """Ancien record « circuit + catégorie » : on le garde pour cette voiture seulement s'il a été fait avec elle."""
        key, old = self.key(s), self._old_key(s)
        if key == old or key in self.records or old not in self.records:
            return
        rec = self.records[old]
        if not s.car or rec.get("car") != s.car:
            return
        self.records[key] = self.records.pop(old)
        try:
            src = self._trace_file(old)
            if src.exists():
                src.replace(self._trace_file(key))
        except OSError:
            pass
        try:
            self._save()
        except OSError:
            pass

    def record(self, s: Snapshot) -> dict | None:
        self._migrate(s)
        return self.records.get(self.key(s))

    def _save(self) -> None:
        RECORDS.write_text(json.dumps(self.records, indent=2, ensure_ascii=False), encoding="utf-8")

    # ------------------------------------------------------------- analyse
    @staticmethod
    def compare(mine: list | None, other: dict | None) -> list | None:
        """Écart par secteur : négatif = tu es plus rapide."""
        if not mine or not other or not other.get("sectors") or other.get("in_pits"):
            return None
        d = [a - b for a, b in zip(mine, other["sectors"])]
        if any(abs(x) > MAX_SECTOR_GAP for x in d):
            return None
        return d

    def _now_invalid(self, s: Snapshot, say) -> None:
        """Tour invalidé : on le dit tout de suite (au virage où c'est arrivé), pas en passant la ligne."""
        tl = getattr(s, "tl_steps", 0) or 0
        if tl != getattr(self, "_tl", tl):
            self._tl_t = time.monotonic()  # avertissement « limites de piste » du jeu : déjà annoncé
        self._tl = tl
        if not s.lap_invalid or self._invalid or s.in_pits or getattr(self, "_told", False):
            return
        phase = getattr(s, "game_phase", 0) or 0
        if getattr(s, "session", "") == "course" and (0 < phase < 5 or (phase != 5 and not getattr(s, "laps_done", 0))):
            return  # avant le feu vert (grille, tour de formation) : AC EVO marque le tour invalide, 21/12 et 26/12

        now = time.monotonic()
        if now - getattr(self, "_lap_t0", 0.0) < 2.0:  # début de tour : l'info du tour d'avant traîne parfois
            return
        self._told = True
        if now - getattr(self, "_tl_t", -1e9) < 4.0:
            return
        where = ""
        beh = getattr(self, "beh", None)
        me = next((c for c in s.cars if c.get("me")), None)
        try:
            c = (beh.corner_at(me["f"], ahead=0.01) or beh.corner_at((me["f"] - 0.015) % 1)) if beh and me else None
        except Exception:
            c = None
        if c:
            where = tr(f" au virage {c}", f" at turn {c}")
        say(None, tr(f"Tour invalidé{where}. Attention aux limites de piste.", f"Lap invalidated{where}. Watch the track limits."))

    def update(self, s: Snapshot, say) -> None:
        if not s.on_track:
            return
        now_wet = conditions.wet(s)
        self._wet_n[0] += now_wet
        self._wet_n[1] += 1
        if self._wet_said is None or s.laps_done < 1:
            self._wet_said = now_wet  # tour de sortie : on prend l'état de la piste sans rien dire
        # la piste doit avoir changé pour de bon (20 s d'affilée, et pas au tout début de séance) : en début
        # de qualif, « la piste sèche » tombait parfois alors qu'il n'avait jamais plu (Fuji, 06/12)
        if now_wet == self._wet_said:
            self._wet_since = None
        elif getattr(self, "_wet_since", None) is None:
            self._wet_since = time.monotonic()
        if (
            now_wet != self._wet_said
            and not s.in_pits
            and s.laps_done >= 1
            and time.monotonic() - (getattr(self, "_wet_since", None) or time.monotonic()) >= 20
        ):
            self._wet_said = now_wet
            self._wet_since = None
            if annonces.chrono(s.session):
                say(
                    None,
                    tr(
                        "Piste mouillée : je compare tes chronos avec tes tours sous la pluie, pas avec le sec.",
                        "Wet track: I'm comparing your laps with your wet laps, not the dry ones.",
                    )
                    if now_wet
                    else tr("La piste sèche : on repart sur tes références du sec.", "Track's drying: back to your dry references."),
                )
        if s.laps_done == self._laps_seen:
            self._feed_trace(s)
            self._feed_vmax(s)
        if self._laps_seen is None or s.laps_done < self._laps_seen:
            if s.laps_done < (self._laps_seen or 0):
                self.vmax_refs, self.vmax_last = [], None  # nouvelle séance : nouvelle référence
            self._vmax_cur, self._vmax_tow, self._vmax_flag = 0.0, False, False
            self._laps_seen = s.laps_done
            self._invalid = self._in_pits = False
            self._wet_lap, self._wet_n = now_wet, [0, 0]
            self.trace = [None] * BINS
            return
        if s.laps_done == self._laps_seen:
            self._now_invalid(s, say)
            self._invalid |= s.lap_invalid
            self._in_pits |= s.in_pits
            return

        # un tour vient d'être bouclé : sec, mouillé ou mixte selon la part du tour roulée sur piste mouillée
        ratio = self._wet_n[0] / self._wet_n[1] if self._wet_n[1] else float(now_wet)
        self._wet_lap = ratio >= 0.5
        self._mixed = 0.15 < ratio < 0.85
        self._end_vmax(s)
        try:
            self._lap_done(s, say)
        finally:
            self._wet_lap, self._wet_n, self._mixed = now_wet, [0, 0], False  # le nouveau tour : état actuel
            self._load_ref(s)

    def _feed_vmax(self, s: Snapshot) -> None:
        if s.in_pits:
            return
        self._vmax_flag |= bool(getattr(s, "yellow", False) or getattr(s, "fcy_state", 0))
        kmh = (s.speed or 0.0) * 3.6
        if kmh > self._vmax_cur:
            self._vmax_cur = kmh
            # aspiration : une voiture moins de ~60 m devant dans la ligne droite
            me = next((c for c in (s.cars or []) if c.get("me")), None)
            gap = 60.0 / s.track_len if s.track_len else 0.012
            self._vmax_tow = bool(me) and any(
                not c.get("me") and 0 < ((c.get("f", 0) - me.get("f", 0)) % 1.0) < gap for c in (s.cars or [])
            )

    def _end_vmax(self, s: Snapshot) -> None:
        v, tow = self._vmax_cur, self._vmax_tow
        clean = v > 50 and not self._in_pits and not self._vmax_flag and s.laps_done > 1
        if v > 50 and not self._in_pits:
            self.vmax_last = (round(v), tow)
        if clean and not tow and len(self.vmax_refs) < 3:
            self.vmax_refs.append(v)
        self._vmax_cur, self._vmax_tow, self._vmax_flag = 0.0, False, False

    def vmax_ref(self):
        return round(sum(self.vmax_refs) / len(self.vmax_refs)) if len(self.vmax_refs) >= 2 else None

    def _lap_done(self, s: Snapshot, say) -> None:
        invalid, in_pits = self._invalid, self._in_pits
        told, self._told = getattr(self, "_told", False), False
        self._lap_t0 = time.monotonic()
        self._laps_seen = s.laps_done
        self._invalid = s.lap_invalid
        self._in_pits = s.in_pits
        self._lap_count += 1
        lap, sec = s.last_lap, s.sectors
        rec0 = self.record(s)
        is_rec = bool(lap) and not invalid and not in_pits and s.laps_done > 1 and not self._mixed and (rec0 is None or lap < rec0["lap"])
        if lap:
            self._close_trace(s, lap, not invalid and not in_pits, is_rec)
        if not lap or s.laps_done <= 1:
            return
        vs_old = [a - b for a, b in zip(sec, rec0["sectors"])] if (sec and rec0 and rec0.get("sectors")) else None

        et = s.elapsed
        talk = annonces.chrono(s.session)  # réglage « Chrono et secteurs » de cette séance
        rec = self.record(s)
        valid = not invalid and not in_pits

        # --- record perso (pas sur un tour mi-sec mi-mouillé : il ne vaut ni pour l'un ni pour l'autre)
        new_record = valid and not self._mixed and (rec is None or lap < rec["lap"])
        if new_record:
            old = rec["lap"] if rec else None
            new = {
                "lap": lap,
                "sectors": sec,
                "car": s.car,
                "date": time.strftime("%d/%m/%Y"),
                "best_sectors": (rec or {}).get("best_sectors") or sec,
            }
            self.records[self.key(s)] = new
            rec = new
            if old:
                try:  # journal des événements (montage vidéo, clips OBS)
                    import evenements

                    evenements.noter("record", temps=round(lap, 3))
                except Exception:
                    pass
                say(
                    None,
                    (
                        # en course, court comme à la radio pro : « Record perso, 1 minute 29,67. »
                        tr(f"Record perso, {_say_lap(lap)}.", f"Personal best, {_say_lap(lap)}.")
                        if s.session == "course"
                        else tr(
                            f"Nouveau record perso ici ! {_say_lap(lap)}, tu gagnes {_dixiemes(old - lap)}.",
                            f"New personal best here! {_say_lap(lap)}, {_dixiemes(old - lap)} quicker.",
                        )
                        + _pb_mood()
                    )
                    + (self._sector_bits(vs_old) if s.session != "course" and talk else ""),
                    elapsed=et,
                )
            elif self._lap_count > 1 and talk:
                # 24/12 (Yoshitaka, appli en italien) : avec la condition à l'intérieur de tr(), ces deux phrases
                # n'étaient jamais arrivées dans les traductions (restaient en français) : un tr() chacune.
                t = _say_lap(lap)
                if self._wet_lap:
                    msg = tr(f"Premier chrono de référence sur piste mouillée : {t}.", f"First wet-track reference lap: {t}.")
                else:
                    msg = tr(
                        f"Premier chrono de référence avec cette voiture sur ce circuit : {t}.",
                        f"First reference lap with this car on this track: {t}.",
                    )
                say(None, msg, elapsed=et)
        if valid and sec and rec and not self._mixed:
            best = rec.get("best_sectors") or sec
            rec["best_sectors"] = [min(a, b) for a, b in zip(best, sec)]
        if valid:
            self._save()
        if valid and not self._mixed and not self._wet_lap:
            for hook in LAP_HOOKS:
                try:
                    hook(s, lap, sec)
                except Exception:
                    pass
        if new_record:
            for hook in RECORD_HOOKS:
                try:
                    hook()
                except Exception:
                    pass

        # --- comparaison devant / derrière
        d_ahead = self.compare(sec, s.ahead) if valid else None
        d_behind = self.compare(sec, s.behind) if valid else None
        self.last = {
            "lap": lap,
            "sectors": sec,
            "valid": valid,
            "ahead": d_ahead,
            "behind": d_behind,
            "ahead_name": (s.ahead or {}).get("name"),
            "behind_name": (s.behind or {}).get("name"),
            "vs_record": [a - b for a, b in zip(sec, rec["sectors"])] if (sec and rec and rec.get("sectors")) else None,
        }

        if invalid and not in_pits and not told:
            say(None, tr("Tour invalidé, attention aux limites de piste.", "Lap invalidated, watch the track limits."), elapsed=et)
        elif not talk or self._mixed:
            pass  # pas d'annonce voulue dans cette séance, ou tour mixte sec / mouillé (comparer n'aurait pas de sens)
        elif valid and s.session in ("qualif", "essais", "warmup") and rec0 and close_to_best(lap, rec0["lap"]) and vs_old:
            # qualif / essais : où tu as gagné et perdu par rapport à ton record
            say(
                None,
                tr(
                    f"{_say_lap(lap)}, à {_dixiemes(lap - rec0['lap'])} du record.",
                    f"{_say_lap(lap)}, {_dixiemes(lap - rec0['lap'])} off your best.",
                )
                + self._sector_bits(vs_old),
                elapsed=et,
            )
        elif s.session == "course" and self._lap_count % COMPARE_EVERY == 0:
            text = self.summary("ahead") or self.summary("behind")
            if text:
                say(None, text, elapsed=et)

    # ------------------------------------------------------------- phrases
    @staticmethod
    def _sector_bits(d: list | None) -> str:
        if not d:
            return ""
        parts = []
        for i, x in enumerate(d):
            if abs(x) < 0.1:
                continue
            q = _dixiemes(x)
            pl = ("e" if "seconde" in q else "") + ("s" if q.endswith("s") else "")  # « 1,3 seconde perdue », « 3 dixièmes perdus »
            parts.append(
                tr(f"{q} gagné{pl} au secteur {i + 1}", f"{q} gained in sector {i + 1}")
                if x < 0
                else tr(f"{q} perdu{pl} au secteur {i + 1}", f"{q} lost in sector {i + 1}")
            )
        return (" " + ", ".join(parts).capitalize() + ".") if parts else ""

    def _one(self, deltas: list | None, who: str) -> str | None:
        if not deltas:
            return None
        lose = max(range(3), key=lambda i: deltas[i])
        gain = min(range(3), key=lambda i: deltas[i])
        total = sum(deltas)
        parts = []
        if deltas[lose] > 0.05:
            parts.append(
                tr(
                    f"tu perds {_dixiemes(deltas[lose])} dans le secteur {lose + 1}",
                    f"you lose {_dixiemes(deltas[lose])} in sector {lose + 1}",
                )
            )
        if deltas[gain] < -0.05:
            parts.append(
                tr(f"tu reprends {_dixiemes(deltas[gain])} dans le {gain + 1}", f"you gain {_dixiemes(deltas[gain])} in sector {gain + 1}")
            )
        if not parts:
            return tr(f"Même rythme que {who}.", f"Same pace as {who}.")
        tot = (
            tr(f"Au total tu gagnes {_dixiemes(total)} au tour.", f"Overall you gain {_dixiemes(total)} a lap.")
            if total < 0
            else tr(f"Au total tu perds {_dixiemes(total)} au tour.", f"Overall you lose {_dixiemes(total)} a lap.")
        )
        return tr(f"Sur {who}, ", f"Against {who}, ") + tr(" et ", " and ").join(parts) + ". " + tot

    def summary(self, which: str = "both") -> str:
        L = self.last
        if not L:
            return ""
        out = []
        if which in ("both", "ahead"):
            t = self._one(L.get("ahead"), tr("la voiture devant", "the car ahead"))
            if t:
                out.append(t)
        if which in ("both", "behind"):
            t = self._one(L.get("behind"), tr("la voiture derrière", "the car behind"))
            if t:
                out.append(t)
        return " ".join(out)

    def record_text(self, s: Snapshot) -> str:
        rec = self.record(s)
        if not rec:
            return tr("Pas encore de record sur ce circuit dans cette catégorie.", "No record on this track in this class yet.")
        out = tr(
            f"Ton record ici, c'est {_say_lap(rec['lap'])}, le {_say_date(rec['date'])}.",
            f"Your record here is {_say_lap(rec['lap'])}, set on {_say_date(rec['date'])}.",
        )
        if s.best_lap:
            d = s.best_lap - rec["lap"]
            out += (
                tr(" Tu es dessus aujourd'hui.", " You matched it today.")
                if abs(d) < 0.001
                else tr(f" Aujourd'hui tu es à {_dixiemes(d)}.", f" Today you're {_dixiemes(d)} off.")
            )
        bs = rec.get("best_sectors")
        if bs:
            out += tr(
                f" Avec tes meilleurs secteurs, le tour idéal serait {_say_lap(sum(bs))}.",
                f" With your best sectors, the ideal lap would be {_say_lap(sum(bs))}.",
            )
        return out

    def ui(self, s: Snapshot) -> dict:
        rec = self.record(s) or {}
        return {
            "record": rec.get("lap"),
            "record_sectors": rec.get("sectors"),
            "record_date": rec.get("date"),
            "ideal": sum(rec["best_sectors"]) if rec.get("best_sectors") else None,
            "last": self.last,
            "delta": self.delta,
            "delta_ref": self.ref_kind,
        }
