"""
Débrief automatique : un rapport par session (essais, qualif, course).

Chaque tour bouclé est noté (temps, secteurs, validité, position, essence, arrêt).
Le rapport est réécrit à chaque tour dans debriefs/ (rien n'est perdu si tu fermes l'appli),
au format JSON + une page HTML lisible depuis le tableau de bord (bouton DÉBRIEFS).
"""

from __future__ import annotations

import html
import json
import re
import statistics
import time
from pathlib import Path

import i18n
from i18n import L

HERE = Path(__file__).parent
from paths import DATA  # noqa: E402

DIR = DATA / "debriefs"
END_HOOKS: list = []  # appelés une fois au damier d'une course (envoi des trophées au site : app.py)
COSTLY = None  # fonction() -> les virages où tu perds le plus sur la séance (reflap.RefLap.costly, branché par app.py)


def game_of(track: str) -> str:
    """Le jeu d'un circuit enregistré (le nom finit par « (AC EVO) » ou « (AMS2) » hors LMU)."""
    return (
        "acevo"
        if track.endswith("(AC EVO)")
        else "ams2"
        if track.endswith("(AMS2)")
        else "r3e"
        if track.endswith("(R3E)")
        else "acc"
        if track.endswith("(ACC)")
        else "rf2"
        if track.endswith("(rF2)")
        else "ac1"
        if track.endswith("(AC1)")
        else "iracing"
        if track.endswith("(iRacing)")
        else "lmu"
    )


def radio_line(x: str) -> str:
    """Une ligne de la radio du débrief : tes questions sont gardées avec « Toi : » devant, mis dans la langue de
    l'appli à l'affichage (24/12, Yoshitaka : « Toi » restait en français dans le débrief en italien)."""
    return L("Toi :", "You:") + x[5:] if x.startswith("Toi : ") else x


def fmt(t):
    if not t:
        return "–"
    m, r = divmod(t, 60)
    return f"{int(m)}:{r:06.3f}"


class Recorder:
    def __init__(self) -> None:
        self.key = None
        self.data = None
        self._laps_seen = None
        self._lap_fuel = None
        self._lap_pit = False
        self._lap_invalid = False
        self._ty = None  # pneus pendant le tour en cours (moyennes, maxima)
        self._fuel_low = None  # essence la plus basse vue depuis le dernier plein
        self._stops_prev = None  # compteur d'arrêts du jeu (LMU, rF2), quand il existe
        self._visit = False  # en train de passer au stand (pour ne compter qu'une fois)
        self._visit_until = 0.0

    def _stop_seen(self, s) -> bool:
        """Arrêt au stand vu pendant ce tour, et compté une seule fois par visite dans data["stops"].
        Signes : voie des stands (in_pits), plein (l'essence remonte d'au moins 1 l depuis son plus bas
        du tour) ou compteur d'arrêts du jeu (LMU, rF2). Compté ici et pas sur les tours : le jeu ne donne
        souvent pas de temps aux tours d'entrée et de sortie des stands, et ces tours ne sont pas gardés."""
        el = getattr(s, "elapsed", None)
        now = el if isinstance(el, (int, float)) and el > 0 else time.monotonic()
        fuel = getattr(s, "fuel", None)
        refuel = False
        if isinstance(fuel, (int, float)):
            if self._fuel_low is None or fuel < self._fuel_low:
                self._fuel_low = fuel
            refuel = fuel > self._fuel_low + 1.0
        n = getattr(s, "pit_stops", None)
        counter = isinstance(n, int) and isinstance(self._stops_prev, int) and n > self._stops_prev
        if isinstance(n, int):
            self._stops_prev = n
        if refuel or counter:
            self._visit_until = now + 90  # le plein dure : une seule visite
        signal = bool(s.in_pits) or refuel or counter
        if signal and not self._visit:
            self.data["stops"] = self.data.get("stops", 0) + 1
        self._visit = bool(s.in_pits) or now < self._visit_until
        if refuel:
            self._fuel_low = fuel  # nouveau plein : on repart de là
        return signal

    # --------------------------------------------------------------- pneus
    def _tyre_sample(self, s) -> None:
        """Pneus et freins mesurés pendant le tour (en piste, hors stand) : moyenne et maximum par roue.
        Demande d'un pilote d'endurance (18/12) : garder l'usure et les températures de toute la session."""
        if s.in_pits:
            return
        t, p, b = list(s.tyre_temp or []), list(s.tyre_pressure or []), list(s.brake_temp or [])
        if len(t) != 4 or not any(x > 0 for x in t):
            return
        a = self._ty
        if a is None:
            a = self._ty = {"n": 0, "t": [0.0] * 4, "tmax": [0.0] * 4, "p": [0.0] * 4, "bmax": [0.0] * 4}
        a["n"] += 1
        for i in range(4):
            a["t"][i] += t[i]
            a["tmax"][i] = max(a["tmax"][i], t[i])
            if len(p) == 4:
                a["p"][i] += p[i]
            if len(b) == 4:
                a["bmax"][i] = max(a["bmax"][i], b[i])

    def _tyre_lap(self, s) -> dict | None:
        a, self._ty = self._ty, None
        wear = list(s.tyre_wear or [])
        out = {}
        if len(wear) == 4:
            out["wear"] = [round(100 * w, 1) for w in wear]  # % restant (100 = neuf)
        if a and a["n"]:
            n = a["n"]
            out["t"] = [round(x / n) for x in a["t"]]
            out["tmax"] = [round(x) for x in a["tmax"]]
            if any(a["p"]):
                out["p"] = [round(x / n, 1) for x in a["p"]]
            if any(a["bmax"]):
                out["bmax"] = [round(x) for x in a["bmax"]]
        if getattr(s, "tyre_opt", 0):
            out["opt"] = round(s.tyre_opt)
        return out or None

    # --------------------------------------------------------------- session
    def _start(self, s) -> None:
        stamp = time.strftime("%Y-%m-%d_%Hh%M")
        name = re.sub(r"[^A-Za-z0-9_-]+", "_", f"{stamp}_{s.track}_{s.session}").strip("_")
        self.key = (s.track, s.car, s.session_code)
        self.data = {
            "file": name,
            "date": time.strftime("%d/%m/%Y %H:%M"),
            "track": s.track,
            "car": s.car,
            "class": s.car_class,
            "session": s.session,
            "laps": [],
            "start_pos": s.class_position or s.position,
            "end_pos": None,
            "issues": [],
            "tyres": [],
            "radio": [],
            "incidents": 0,
            "setup": None,
            "stops": 0,
        }
        self._laps_seen = s.laps_done
        self._lap_fuel = s.fuel
        self._ty = None
        self._fuel_low = s.fuel
        self._stops_prev = getattr(s, "pit_stops", None)
        self._visit = bool(s.in_pits)  # départ depuis le stand : pas un arrêt
        self._visit_until = 0.0
        self.data["stops"] = 0

    def update(self, s, lt, beh, eng, setup_label=None) -> None:
        if not s.on_track or not s.track:
            return
        key = (s.track, s.car, s.session_code)
        if key != self.key or (self._laps_seen is not None and s.laps_done < self._laps_seen):
            self._start(s)
        seen = self._stop_seen(s)  # toujours appelé : il compte les visites
        self._lap_pit |= s.in_pits or seen
        self._lap_invalid |= s.lap_invalid
        try:
            self._tyre_sample(s)
        except (TypeError, ValueError, AttributeError):
            pass
        if s.done and s.session == "course" and self.data and self.data["laps"] and not self.data.get("posted"):
            self.data["posted"] = True  # fin de course : débrief envoyé tout seul au salon de l'équipe (si webhook)
            for hook in END_HOOKS:  # (trophées à renvoyer au site, siteapex)
                try:
                    hook()
                except Exception:
                    pass
            try:
                import share, threading

                if share.webhook():
                    txt = summary_text(self.data)
                    threading.Thread(target=share.post, args=(txt,), daemon=True).start()
            except Exception:
                pass
        if s.laps_done == self._laps_seen:
            return
        # un tour vient d'être bouclé
        self._laps_seen = s.laps_done
        if s.laps_done >= 1:
            # tour sans temps (entrée / sortie des stands, tour annulé par le jeu) : gardé quand même,
            # sinon l'arrêt et le tour disparaissent du débrief (retour d'un pilote, 19/12)
            timed = bool(s.last_lap)
            used = (self._lap_fuel - s.fuel) if self._lap_fuel is not None and self._lap_fuel >= s.fuel else None
            self.data["laps"].append(
                {
                    "n": s.laps_done,
                    "time": s.last_lap if timed else None,
                    "sectors": s.sectors if timed else None,
                    "valid": timed and not self._lap_invalid and not self._lap_pit,
                    "pit": self._lap_pit,
                    "pos": s.class_position or s.position,
                    "fuel_used": used,
                    "fuel": s.fuel,
                    "compound": s.compound,
                    "rain": round(s.raining, 2),
                    "ty": self._tyre_lap(s),
                }
            )
        else:
            self._ty = None
        self._lap_fuel, self._lap_pit, self._lap_invalid = s.fuel, s.in_pits, s.lap_invalid
        self.data["end_pos"] = s.class_position or s.position
        self.data["issues"] = [i["text"] + " — " + i["tip"] for i in beh.issues[:6]] if beh else []
        self.data["tyres"] = list(beh.tyre_tips[:4]) if beh else []
        self.data["radio"] = [m["text"] for m in list(eng.radio)[:60]][::-1] if eng else []
        self.data["record"] = (lt.ui(s) or {}).get("record") if lt else None
        self.data["setup"] = setup_label
        if COSTLY:
            try:
                self.data["virages"] = COSTLY() or self.data.get("virages")
            except Exception:
                pass
        self.save()

    def save(self) -> None:
        if not self.data or not self.data["laps"]:
            return
        DIR.mkdir(parents=True, exist_ok=True)
        (DIR / f"{self.data['file']}.json").write_text(json.dumps(self.data, ensure_ascii=False, indent=1), encoding="utf-8")
        (DIR / f"{self.data['file']}.html").write_text(render(self.data), encoding="utf-8")


# ------------------------------------------------------------------- listes
def listing() -> list[dict]:
    if not DIR.exists():
        return []
    out = []
    for f in sorted(DIR.glob("*.json"), reverse=True):
        try:
            d = json.loads(f.read_text(encoding="utf-8"))
            valid = [l["time"] for l in d["laps"] if l["valid"]]
            out.append(
                {
                    "file": d["file"],
                    "date": d["date"],
                    "track": d["track"],
                    "session": d["session"],
                    "class": d.get("class", ""),
                    "laps": len(d["laps"]),
                    "best": min(valid) if valid else None,
                }
            )
        except Exception:
            continue
    return out


def index_page() -> str:
    rows = "".join(
        f'<a class="row" href="/debrief/{html.escape(x["file"])}"><b>{html.escape(x["date"])}</b>'
        f'<span>{html.escape(x["track"])}</span><span>{html.escape(i18n.session(x["session"]))}</span>'
        f'<span>{x["laps"]} {L("tours", "laps")}</span><span class="mono">{fmt(x["best"])}</span></a>'
        for x in listing()
    )
    empty = (
        "<p class=muted>"
        + L(
            "Pas encore de session enregistrée. Fais quelques tours avec Apex Radio ouvert.",
            "No session recorded yet. Do a few laps with Apex Radio running.",
        )
        + "</p>"
    )
    return _page(L("Débriefs", "Debriefs"), f"<h1>{L('DÉBRIEFS', 'DEBRIEFS')}</h1><div class='list'>{rows or empty}</div>")


# ------------------------------------------------------------------- rendu
def _quad(v, fmt_one="{:.0f}", hot=None) -> str:
    """4 valeurs (AVG, AVD, ARG, ARD) en carré : « avant g · d / arrière g · d »."""
    if not v or len(v) != 4:
        return ""

    def one(x):
        txt = fmt_one.format(x)
        return f"<span style='color:#FF2E88'>{txt}</span>" if hot and hot(x) else txt

    return f"{one(v[0])} · {one(v[1])}<br>{one(v[2])} · {one(v[3])}"


EVERY = 10  # section Pneus : un relevé tous les 10 tours


def tyres_html(d: dict) -> str:
    """Section « Pneus » : usure, températures, pressions et freins tour par tour, et résumé par relais
    (entre deux passages au stand). Vide pour les anciens débriefs (pas de mesures pneus)."""
    laps = [l for l in d.get("laps", []) if l.get("ty")]
    if not laps:
        return ""
    has_wear = any(l["ty"].get("wear") and min(l["ty"]["wear"]) < 99.95 for l in laps)
    has_p = any(l["ty"].get("p") for l in laps)
    has_b = any(l["ty"].get("bmax") for l in laps)
    opt = next((l["ty"].get("opt") for l in reversed(laps) if l["ty"].get("opt")), None)
    hot = (lambda x: x > opt + 15) if opt else None
    # relais : nouveaux pneus = l'usure remonte ; sans usure (ACC, AC EVO) : coupé après le tour d'entrée au stand
    stints, cur, prev = [], [], None
    for l in laps:
        w, pw = l["ty"].get("wear"), prev["ty"].get("wear") if prev else None
        if cur and has_wear and w and pw and max(w) > max(pw) + 0.5:
            stints.append(cur)
            cur = []
        elif cur and not has_wear and prev and prev.get("pit") and not l.get("pit"):
            stints.append(cur)
            cur = []
        cur.append(l)
        prev = l
    if cur:
        stints.append(cur)
    srows = []
    for k, st in enumerate(stints, 1):
        w = [l["ty"].get("wear") for l in st if l["ty"].get("wear")]
        rate = None
        if has_wear and len(w) >= 2:
            rate = [round((w[0][i] - w[-1][i]) / (len(w) - 1), 2) for i in range(4)]
        temps = [l["ty"]["t"] for l in st if l["ty"].get("t")]
        tavg = [round(sum(x[i] for x in temps) / len(temps)) for i in range(4)] if temps else None
        comp = next((l.get("compound") for l in st if l.get("compound")), "") or ""
        srows.append(
            f"<tr><td>{k}</td><td>{st[0]['n']}–{st[-1]['n']}</td><td>{html.escape(str(comp))}</td>"
            + (f"<td class='mono'>{_quad(w[-1], '{:.0f} %') if w else ''}</td>" if has_wear else "")
            + (f"<td class='mono'>{_quad(rate, '{:.2f}') if rate else ''}</td>" if has_wear else "")
            + f"<td class='mono'>{_quad(tavg, '{:.0f}°', hot)}</td></tr>"
        )
    shead = (
        f"<tr><th>{L('Relais', 'Stint')}</th><th>{L('Tours', 'Laps')}</th><th>{L('Gomme', 'Compound')}</th>"
        + (
            f"<th>{L('Usure à la fin (% restant)', 'Wear at the end (% left)')}</th><th>{L('Usure par tour (%)', 'Wear per lap (%)')}</th>"
            if has_wear
            else ""
        )
        + f"<th>{L('Température moyenne', 'Average temperature')}</th></tr>"
    )
    # un relevé tous les 10 tours + le dernier tour de chaque relais (retour du pilote d'endurance, 18/12 :
    # chaque tour, c'est trop) ; tout s'affiche pour une séance courte. Le JSON garde quand même chaque tour.
    ends = {st[-1]["n"] for st in stints}
    shown = laps if len(laps) <= 12 else [l for l in laps if l["n"] % EVERY == 0 or l["n"] in ends]
    rows = "".join(
        f"<tr class='{'' if l['valid'] else 'inv'}'><td>{l['n']}{' 🔧' if l.get('pit') else ''}</td>"
        + (f"<td class='mono'>{_quad(l['ty'].get('wear'), '{:.1f}')}</td>" if has_wear else "")
        + f"<td class='mono'>{_quad(l['ty'].get('t'), '{:.0f}°', hot)}</td>"
        + f"<td class='mono'>{_quad(l['ty'].get('tmax'), '{:.0f}°', hot)}</td>"
        + (f"<td class='mono'>{_quad(l['ty'].get('p'), '{:.0f}')}</td>" if has_p else "")
        + (f"<td class='mono'>{_quad(l['ty'].get('bmax'), '{:.0f}°')}</td>" if has_b else "")
        + "</tr>"
        for l in shown
    )
    head = (
        f"<tr><th>{L('Tour', 'Lap')}</th>"
        + (f"<th>{L('Usure (% restant)', 'Wear (% left)')}</th>" if has_wear else "")
        + f"<th>{L('Temp. moyenne', 'Avg temp.')}</th><th>{L('Temp. max', 'Max temp.')}</th>"
        + (f"<th>{L('Pression (kPa)', 'Pressure (kPa)')}</th>" if has_p else "")
        + (f"<th>{L('Freins max', 'Brakes max')}</th>" if has_b else "")
        + "</tr>"
    )
    note = L(
        "Chaque case : avant gauche · avant droit, puis arrière gauche · arrière droit. "
        "Moyennes et maxima mesurés en piste (hors stand) pendant le tour. 🔧 = passage au stand.",
        "Each cell: front left · front right, then rear left · rear right. "
        "Averages and maxima measured on track (not in the pits) during the lap. 🔧 = pit stop.",
    )
    if len(shown) < len(laps):
        note += " " + L(
            f"Un relevé tous les {EVERY} tours, plus le dernier tour de chaque relais.",
            f"One reading every {EVERY} laps, plus the last lap of each stint.",
        )
    if opt:
        note += " " + L(f"En rose : plus de {opt + 15}° (idéal ≈ {opt}°).", f"In pink: above {opt + 15}° (ideal ≈ {opt}°).")
    if not has_wear:
        note += " " + L("Ce jeu ne donne pas l'usure des pneus.", "This game doesn't give tyre wear.")
    return (
        f"<h2>{L('Pneus', 'Tyres')}</h2>"
        + (f"<div class='scroll'><table>{shead}{''.join(srows)}</table></div>" if len(stints) > 1 or has_wear else "")
        + f"<div class='scroll' style='margin-top:18px'><table>{head}{rows}</table></div><p class='muted'>{note}</p>"
    )


def stop_count(d: dict) -> int:
    """Arrêts au stand : le compteur du débrief, sinon (anciens débriefs) les tours marqués 🔧."""
    marked = sum(1 for l in d["laps"] if l.get("pit"))
    return d["stops"] if isinstance(d.get("stops"), int) else marked


def render(d: dict) -> str:
    laps = d["laps"]
    valid = [l for l in laps if l["valid"]]
    times = [l["time"] for l in valid]
    best = min(times) if times else None
    clean = [t for t in times if best and t < best * 1.07]
    avg = statistics.mean(clean) if clean else None
    spread = statistics.pstdev(clean) if len(clean) > 1 else None
    fuel = [l["fuel_used"] for l in laps if l["valid"] and l.get("fuel_used")]
    pits = stop_count(d)
    gained = (d["start_pos"] - d["end_pos"]) if d.get("start_pos") and d.get("end_pos") else None

    def tile(label, value, sub=""):
        return f"<div class='tile'><div class='lab'>{label}</div><div class='val'>{value}</div><div class='sub'>{sub}</div></div>"

    tiles = "".join(
        [
            tile(L("Tours", "Laps"), len(laps), L(f"{len(valid)} valides", f"{len(valid)} valid")),
            tile(
                L("Meilleur tour", "Best lap"),
                fmt(best),
                L(f"record circuit {fmt(d.get('record'))}", f"track record {fmt(d.get('record'))}"),
            ),
            tile(
                L("Moyenne (tours propres)", "Average (clean laps)"),
                fmt(avg),
                L(f"régularité ± {spread:.2f} s", f"consistency ± {spread:.2f} s") if spread else "",
            ),
            tile(
                L("Essence / tour", "Fuel / lap"),
                f"{statistics.mean(fuel):.2f} L" if fuel else "–",
                L(f"{pits} passage(s) au stand", f"{pits} pit visit(s)"),
            ),
            tile(
                "Position",
                f"P{d['end_pos']}" if d.get("end_pos") else "–",
                (f"{'+' if gained > 0 else ''}{gained} " + L("place(s)", "place(s)") if gained else L("même place", "same place"))
                if gained is not None
                else "",
            ),
        ]
    )

    # graphique des temps au tour
    chart = ""
    if len(times) >= 2:
        W, H, pad = 900, 220, 34
        lo, hi = min(times), min(max(times), min(times) * 1.08)
        hi = hi if hi > lo else lo + 1
        xs = [l["n"] for l in valid]
        x0, x1 = min(xs), max(xs) if max(xs) > min(xs) else min(xs) + 1
        P = lambda n, t: (pad + (n - x0) / (x1 - x0) * (W - 2 * pad), H - pad - (min(t, hi) - lo) / (hi - lo) * (H - 2 * pad))
        pts = " ".join(f"{P(l['n'], l['time'])[0]:.1f},{P(l['n'], l['time'])[1]:.1f}" for l in valid)
        dots = "".join(
            f"<circle cx='{P(l['n'], l['time'])[0]:.1f}' cy='{P(l['n'], l['time'])[1]:.1f}' r='4' fill='{'#FFE500' if l['time'] == best else '#00E5FF'}'><title>{L('Tour', 'Lap')} {l['n']} : {fmt(l['time'])}</title></circle>"
            for l in valid
        )
        pit_lines = "".join(
            f"<line x1='{P(l['n'], lo)[0]:.1f}' x2='{P(l['n'], lo)[0]:.1f}' y1='{pad}' y2='{H - pad}' stroke='#FF2E88' stroke-dasharray='4 4'/>"
            for l in laps
            if l["pit"] and x0 <= l["n"] <= x1
        )
        chart = (
            f"<h2>{L('Temps au tour', 'Lap times')}</h2><svg viewBox='0 0 {W} {H}' role='img' aria-label='{L('Temps au tour', 'Lap times')}'>"
            f"<line x1='{pad}' x2='{W - pad}' y1='{H - pad}' y2='{H - pad}' stroke='#1E2A38'/>"
            f"<text x='4' y='{pad}' fill='#9AA6B8' font-size='12'>{fmt(hi)}</text><text x='4' y='{H - pad}' fill='#9AA6B8' font-size='12'>{fmt(lo)}</text>"
            f"{pit_lines}<polyline points='{pts}' fill='none' stroke='#00E5FF' stroke-width='2'/>{dots}</svg>"
            "<p class='muted'>"
            + L(
                "Jaune : meilleur tour · tirets roses : passage au stand · tours invalides ou sans temps non affichés.",
                "Yellow: best lap · pink dashes: pit visit · invalid or untimed laps not shown.",
            )
            + "</p>"
        )

    rows = "".join(
        f"<tr class='{'' if l['valid'] else 'inv'}'><td>{l['n']}</td><td class='mono'>{fmt(l['time'])}</td>"
        + ("".join(f"<td class='mono'>{x:.3f}</td>" for x in l["sectors"]) if l["sectors"] else "<td></td>" * 3)
        + f"<td>P{l['pos']}</td><td class='mono'>{(l['fuel_used'] or 0):.2f}</td><td>{L('stand', 'pit') if l['pit'] else (L('sans temps', 'untimed') if l['time'] is None else (L('invalide', 'invalid') if not l['valid'] else ''))}</td></tr>"
        for l in laps
    )
    # rythme par tranche de 5 tours propres (régularité, usure)
    pace = ""
    clean_laps = [l for l in valid if best and l["time"] < best * 1.05]
    if len(clean_laps) >= 5:
        prows, prev = [], None
        for k in range(0, len(clean_laps) - 4, 5):
            blk = clean_laps[k : k + 5]
            m = statistics.median(l["time"] for l in blk)
            sd = statistics.pstdev(l["time"] for l in blk)
            trend = (
                ""
                if prev is None
                else (
                    f"<span style='color:#FF2E88'>+{m - prev:.2f} s</span>"
                    if m - prev > 0.05
                    else f"<span style='color:#3DFFA2'>{m - prev:.2f} s</span>"
                    if m - prev < -0.05
                    else "="
                )
            )
            reg = L("très régulier", "very consistent") if sd < 0.3 else L("irrégulier", "inconsistent") if sd > 0.8 else L("correct", "ok")
            prows.append(
                f"<tr><td>{L('Tours', 'Laps')} {blk[0]['n']}–{blk[-1]['n']}</td><td class='mono'>{fmt(m)}</td><td>{trend}</td>"
                f"<td class='mono'>± {sd:.2f} s</td><td>{reg}</td></tr>"
            )
            prev = m
        pace = (
            L(
                "<h2>Rythme par tranche de 5 tours</h2><table><tr><th>Tours</th><th>Rythme médian</th><th>Évolution</th><th>Régularité</th><th></th></tr>",
                "<h2>Pace per 5-lap block</h2><table><tr><th>Laps</th><th>Median pace</th><th>Trend</th><th>Consistency</th><th></th></tr>",
            )
            + "".join(prows)
            + "</table><p class='muted'>"
            + L(
                "Évolution rose = plus lent que la tranche d'avant (usure, essence, trafic).",
                "Pink trend = slower than the previous block (wear, fuel, traffic).",
            )
            + "</p>"
        )
    costly = ""
    if d.get("virages"):

        def corner(v):
            nom = v.get("nom")
            name = (nom[1] if i18n.en() else nom[0][:1].upper() + nom[0][1:]) if nom else ""
            return L(f"Virage {v['id']}", f"Turn {v['id']}") + (f" · {name}" if name else "")

        items = "".join(
            f"<li><b>{html.escape(corner(v))}</b> : "
            + L(
                f"{i18n.dec(format(v['perte'], '.2f'))} s perdues par tour en moyenne, sur {v['tours']} tours",
                f"{v['perte']:.2f} s lost per lap on average, over {v['tours']} laps",
            )
            + "</li>"
            for v in d["virages"]
        )
        costly = (
            f"<h2>{L('Où tu perds du temps', 'Where you lose time')}</h2><ul>{items}</ul><p class='muted'>"
            + L(
                "Par rapport à ton meilleur passage de la séance dans chaque virage (tours propres, sans drapeau jaune). "
                "Apex te le rappelle au briefing de la prochaine course ici.",
                "Compared to your best pass through each corner this session (clean laps, no yellow flag). "
                "Apex reminds you at the briefing of your next race here.",
            )
            + "</p>"
        )
    issues = "".join(f"<li>{html.escape(x)}</li>" for x in d.get("issues", []) + d.get("tyres", []))
    radio = "".join(f"<li>{html.escape(radio_line(x))}</li>" for x in d.get("radio", []))
    body = f"""
<a href="/debriefs" class="back">← {L('tous les débriefs', 'all debriefs')}</a>
<h1>{L('DÉBRIEF', 'DEBRIEF')} · {html.escape(d['track'])}</h1>
<p class="muted">{html.escape(d['date'])} · {html.escape(d['car'])} · {html.escape(i18n.session(d['session']))}{' · setup ' + html.escape(d['setup']) if d.get('setup') else ''}</p>
<div class="tiles">{tiles}</div>
{chart}
{pace}
{costly}
<h2>{L('Comportement de la voiture', 'Car behaviour')}</h2><ul>{issues or '<li class="muted">' + L('Rien de répétitif signalé.', 'Nothing recurring reported.') + '</li>'}</ul>
{tyres_html(d)}
<h2>{L('Tours', 'Laps')}</h2><div class="scroll"><table><tr><th>{L('Tour', 'Lap')}</th><th>{L('Temps', 'Time')}</th><th>S1</th><th>S2</th><th>S3</th><th>Pos.</th><th>{L('Essence', 'Fuel')}</th><th></th></tr>{rows}</table></div>
<h2>Radio</h2><ul class="radio">{radio}</ul>"""
    summary = summary_text(d)
    share_html = (
        f"""<div style="margin:14px 0"><button class="share" data-share="{html.escape(summary, quote=True)}">📋 """
        f"""{L('Partager sur Discord', 'Share on Discord')}</button>{_team_btn(summary)}</div>"""
    )
    body = body.replace("<div class=\"tiles\">", share_html + "<div class=\"tiles\">", 1)
    js = (
        """<style>.share{font:inherit;font-size:13px;padding:6px 14px;border-radius:999px;border:1px solid var(--line);background:transparent;color:inherit;cursor:pointer;margin-right:6px}
.share:hover{border-color:#00E5FF}.share.ok{border-color:#3DFFA2;color:#3DFFA2}</style><script>
document.addEventListener("click", async e => {
  const b = e.target.closest(".share:not(.team)"); if (!b) return;
  const t = b.dataset.share, old = b.textContent; let ok = false;
  try { await navigator.clipboard.writeText(t); ok = true; } catch (_) {
    const a = document.createElement("textarea"); a.value = t; document.body.appendChild(a); a.select();
    try { ok = document.execCommand("copy"); } catch (__) {} a.remove(); }
  b.textContent = ok ? "✓ """
        + L(
            "Copié ! Discord s'ouvre sur le forum chronos : ouvre le sujet de ton circuit (ou crée-le) et colle (Ctrl+V)",
            "Copied! Discord opens the lap times forum: open your track's post (or create it) and paste (Ctrl+V)",
        )
        + """" : old;
  if (ok) fetch("/api/share/open", { method: "POST", body: JSON.stringify({ kind: "chronos", game: "GAMEID" }) });
  b.classList.toggle("ok", ok); setTimeout(() => { b.textContent = old; b.classList.remove("ok"); }, 5000);
});</script>"""
        + TEAM_JS
    )
    js = js.replace("GAMEID", game_of(str(d.get("track", ""))))
    return _page(L(f"Débrief {d['track']}", f"Debrief {d['track']}"), body + js)


def summary_text(d: dict) -> str:
    """Résumé de la séance, prêt à coller (ou envoyé) dans Discord."""
    laps = d["laps"]
    times = [l["time"] for l in laps if l["valid"]]
    best = min(times) if times else None
    clean = [t for t in times if best and t < best * 1.07]
    avg = statistics.mean(clean) if clean else None
    pits = stop_count(d)
    gained = (d["start_pos"] - d["end_pos"]) if d.get("start_pos") and d.get("end_pos") else None
    pos = f"P{d['end_pos']}" if d.get("end_pos") else ""
    gtxt = f" ({'+' if gained > 0 else ''}{gained})" if gained else ""
    return (
        f"🏁 {L('Débrief', 'Debrief')} · {d['track']} · {i18n.session(d['session']).capitalize()}"
        + (f"\n🚗 {d['car']}" if d.get("car") else "")
        + (f"\n🏆 {pos}{gtxt}" if pos else "")
        + f"\n⏱️ {L('Meilleur tour', 'Best lap')} {fmt(best)}"
        + (f" · {L('moyenne', 'average')} {fmt(avg)}" if avg else "")
        + f"\n🔁 {len(laps)} {L('tours', 'laps')} · {pits} {L('arrêt(s)', 'stop(s)')}"
        + f"\n📅 {d['date']} · Apex Radio"
    )


def _team_btn(text: str) -> str:
    """Bouton « envoyer à mon équipe » si un webhook d'équipe est enregistré (⚙️ Discord)."""
    try:
        import share

        if not share.webhook():
            return ""
    except Exception:
        return ""
    return f""" <button class="share team" data-team="{html.escape(text, quote=True)}">🚀 {L('Équipe', 'Team')}</button>"""


TEAM_JS = """<script>
document.addEventListener("click", async e => {
  const b = e.target.closest(".team"); if (!b) return;
  const old = b.textContent; b.textContent = "…";
  let ok = false;
  try { const r = await fetch("/api/share/text", { method: "POST", body: JSON.stringify({ text: b.dataset.team }) }); ok = (await r.json()).ok; } catch (_) {}
  b.textContent = ok ? "✓ OK" : "✗"; b.classList.toggle("ok", ok); setTimeout(() => { b.textContent = old; b.classList.remove("ok"); }, 4000);
});</script>"""


def _page(title: str, body: str) -> str:
    return f"""<!doctype html><html lang="{i18n.LANG}"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">
<title>{html.escape(title)}</title>
<link rel="icon" href="/favicon.ico">
<link href="https://fonts.googleapis.com/css2?family=Orbitron:wght@900&family=JetBrains+Mono:wght@400;700&family=Inter:wght@400;600&display=swap" rel="stylesheet">
<style>
:root{{--bg:#06070B;--panel:#0B0F16;--line:#1A2330;--text:#E8EDF5;--muted:#9AA6B8;--accent:#00E5FF}}
body{{margin:0;background:var(--bg);color:var(--text);font:15px/1.5 Inter,"Segoe UI",sans-serif;padding:24px;max-width:1100px;margin:auto}}
h1{{font-family:Orbitron,sans-serif;color:var(--accent);letter-spacing:.1em;text-shadow:0 0 14px rgba(0,229,255,.6);font-size:26px}}
h2{{font-size:13px;letter-spacing:.14em;color:var(--muted);text-transform:uppercase;margin-top:28px}}
.muted{{color:var(--muted)}} .mono{{font-family:"JetBrains Mono",monospace}}
.tiles{{display:grid;grid-template-columns:repeat(auto-fit,minmax(170px,1fr));gap:12px}}
.tile{{background:var(--panel);border:1px solid var(--line);border-radius:12px;padding:12px 14px}}
.lab{{font-size:11px;letter-spacing:.12em;color:var(--muted);text-transform:uppercase}} .val{{font-family:"JetBrains Mono",monospace;font-size:26px;font-weight:700}} .sub{{color:var(--muted);font-size:13px}}
svg{{width:100%;background:var(--panel);border:1px solid var(--line);border-radius:12px}}
table{{width:100%;border-collapse:collapse;font-size:14px}} th{{color:var(--muted);text-align:left;font-size:12px;padding:6px}} td{{padding:5px 6px;border-top:1px solid var(--line)}}
tr.inv td{{color:var(--muted)}} .scroll{{overflow-x:auto}}
ul{{padding-left:20px}} .radio li{{color:var(--muted);margin:3px 0}}
a{{color:var(--accent)}} .back{{text-decoration:none}}
.list{{display:flex;flex-direction:column;gap:8px}} .row{{display:grid;grid-template-columns:160px 1fr 110px 90px 110px;gap:10px;background:var(--panel);border:1px solid var(--line);border-radius:10px;padding:10px 14px;color:var(--text);text-decoration:none}}
.row:hover{{border-color:var(--accent)}}
.nav{{display:flex;gap:8px;flex-wrap:wrap;margin-bottom:6px}} .nav a{{text-decoration:none;color:var(--text);border:1px solid var(--line);background:var(--panel);border-radius:999px;padding:6px 14px;font-size:13px;font-weight:600;letter-spacing:.04em}}
.nav a:hover{{border-color:var(--accent)}} .nav a.home{{color:#06070B;background:var(--accent);border-color:var(--accent)}} .nav a.nrec{{color:#FFE500}}
@media(max-width:700px){{.row{{grid-template-columns:1fr 1fr}}}}
/* style néon, comme les réglages : une couleur par cadre */
.tile,.rec,.row,svg{{--c:0,229,255;border-color:rgba(var(--c),.5)!important;background:linear-gradient(180deg,rgba(var(--c),.07),rgba(var(--c),.015) 60%),var(--panel)!important;
  box-shadow:0 0 12px rgba(var(--c),.15),inset 0 0 8px rgba(var(--c),.05)}}
.tile:nth-child(5n+2),.rec:nth-of-type(5n+2),.row:nth-child(5n+2){{--c:255,46,136}}
.tile:nth-child(5n+3),.rec:nth-of-type(5n+3),.row:nth-child(5n+3){{--c:168,85,247}}
.tile:nth-child(5n+4),.rec:nth-of-type(5n+4),.row:nth-child(5n+4){{--c:61,255,162}}
.tile:nth-child(5n+5),.rec:nth-of-type(5n+5),.row:nth-child(5n+5){{--c:255,210,63}}
.tile .lab{{color:rgb(var(--c));text-shadow:0 0 6px rgba(var(--c),.45)}}
.row:hover,.rec:hover{{box-shadow:0 0 20px rgba(var(--c),.35)}}
h2{{color:#A855F7;text-shadow:0 0 8px rgba(168,85,247,.45)}}
.nav a:hover{{box-shadow:0 0 10px rgba(0,229,255,.35)}} .nav a.home{{box-shadow:0 0 14px rgba(0,229,255,.45)}}
</style></head><body>
<nav class="nav"><a class="home" href="/">← {L('TABLEAU DE BORD', 'DASHBOARD')}</a><a class="nrec" href="/records">{L('RECORDS', 'RECORDS')}</a><a class="nrec" href="/trophees">🏆 {L('TROPHÉES', 'TROPHIES')}</a><a href="/debriefs">{L('DÉBRIEFS', 'DEBRIEFS')}</a><a href="/relais">{L('RELAIS', 'STINTS')}</a><a href="/pitwall">PITWALL</a><a href="/aide">{L('❓ AIDE', '❓ HELP')}</a></nav>
{body}<script src="/fsel.js"></script></body></html>"""


# ------------------------------------------------------------------- records par circuit
def _thumb(track: str) -> str:
    """Petit dessin du circuit (si la carte a été apprise)."""
    try:
        from trackmap import _fname

        pts = [p for p in json.loads(_fname(track).read_text(encoding="utf-8"))["points"] if p]
    except Exception:
        return "<div class='thumb muted'>" + L("pas de carte", "no map") + "</div>"
    xs, zs = [p[0] for p in pts], [p[1] for p in pts]
    x0, x1, z0, z1 = min(xs), max(xs), min(zs), max(zs)
    W, H, pad = 160, 100, 8
    k = min((W - 2 * pad) / max(1, x1 - x0), (H - 2 * pad) / max(1, z1 - z0))
    ox, oy = pad + ((W - 2 * pad) - (x1 - x0) * k) / 2, pad + ((H - 2 * pad) - (z1 - z0) * k) / 2
    path = " ".join(f"{(p[0] - x0) * k + ox:.1f},{(z1 - p[1]) * k + oy:.1f}" for p in pts[::2])
    return (
        f"<svg class='thumb' viewBox='0 0 {W} {H}' role='img' aria-label='{L("Tracé de", "Layout of")} {html.escape(track)}'>"
        f"<polygon points='{path}' fill='none' stroke='#00E5FF' stroke-width='3' stroke-linejoin='round'/></svg>"
    )


def _spark(pts: list) -> str:
    """Petit graphique : meilleur tour de chaque session sur ce circuit (plus bas = plus rapide)."""
    if len(pts) < 2:
        return (
            "<div class='muted' style='font-size:12px;margin-top:6px'>"
            + L("Progression : il faut au moins 2 sessions.", "Progress: needs at least 2 sessions.")
            + "</div>"
        )
    pts = pts[-12:]
    W, H, pad = 420, 70, 10
    ts = [p[1] for p in pts]
    lo, hi = min(ts), max(ts)
    hi = hi if hi - lo > 0.05 else lo + 0.5
    X = lambda i: pad + i * (W - 2 * pad) / (len(pts) - 1)
    Y = lambda v: pad + (v - lo) / (hi - lo) * (H - 2 * pad)
    line = " ".join(f"{X(i):.1f},{Y(v):.1f}" for i, (_, v, _) in enumerate(pts))
    dots = "".join(
        f"<circle cx='{X(i):.1f}' cy='{Y(v):.1f}' r='4' fill='{'#FFE500' if v == lo else '#00E5FF'}'>"
        f"<title>{html.escape(d)} · {html.escape(s)} : {fmt(v)}</title></circle>"
        for i, (d, v, s) in enumerate(pts)
    )
    gain = pts[0][1] - pts[-1][1]
    txt = (
        L(f"{gain:.2f} s gagnées depuis le {html.escape(pts[0][0])}", f"{gain:.2f} s gained since {html.escape(pts[0][0])}")
        if gain > 0.005
        else L(f"{-gain:.2f} s de plus que le {html.escape(pts[0][0])}", f"{-gain:.2f} s slower than on {html.escape(pts[0][0])}")
        if gain < -0.005
        else L("stable", "steady")
    )
    return (
        f"<svg class='spark' viewBox='0 0 {W} {H}' role='img' aria-label='{L("Progression des meilleurs tours", "Best lap progress")}'>"
        f"<polyline points='{line}' fill='none' stroke='#00E5FF' stroke-width='2'/>{dots}</svg>"
        f"<div class='muted' style='font-size:12px'>{L('Progression', 'Progress')} ({len(pts)} sessions) : {txt}</div>"
    )


def records_page() -> str:
    from alerts import class_name

    try:
        recs = json.loads((DATA / "records.json").read_text(encoding="utf-8"))
    except Exception:
        recs = {}
    # progression : meilleur tour de chaque session (pris dans les débriefs)
    prog = {}
    for x in reversed(listing()):
        if x.get("best") and "démo" not in x["track"].lower():
            prog.setdefault((x["track"], x.get("class", "")), []).append((x["date"][:5], x["best"], i18n.session(x["session"])))
    rows = []
    for key, r in sorted(recs.items(), key=lambda kv: kv[0].lower()):
        # clé « circuit | catégorie [| voiture] [| pluie] » (les anciens records n'ont pas la voiture)
        parts = key.split(" | ")
        track, cls = parts[0], parts[1] if len(parts) > 1 else ""
        wet = parts[-1] == "pluie" and len(parts) > 2  # record fait sur piste mouillée (gardé à part du sec)
        if "démo" in track.lower():
            continue
        sec = r.get("sectors") or []
        best = r.get("best_sectors") or []
        ideal = sum(best) if len(best) == 3 else None
        sec_html = " · ".join(f"S{i + 1} {x:.3f}" for i, x in enumerate(sec)) if sec else ""
        # message prêt à coller dans le Discord (forum ⏱️-chronos du jeu, un sujet par circuit)
        share = (
            f"🏁 {track}{' 🌧️' if wet else ''} · {class_name(cls)}"
            + (f" · {r.get('car')}" if r.get('car') else "")
            + f"\n⏱️ {fmt(r.get('lap'))}"
            + (f"  ({' · '.join(f'S{i + 1} {x:.3f}' for i, x in enumerate(sec))})" if sec else "")
            + (f"\n🎯 {L('Tour idéal', 'Ideal lap')} {fmt(ideal)}" if ideal else "")
            + f"\n📅 {r.get('date', '')} · Apex Radio"
        )
        game = game_of(track)
        rows.append(f"""<div class="rec" data-game="{game}">{_thumb(track)}
  <div class="info"><div class="tr">{html.escape(track)}{(" · 🌧️ " + L("pluie", "wet")) if wet else ""}</div>
    <div class="muted">{html.escape(class_name(cls))} · {html.escape(r.get('car', ''))} · {html.escape(r.get('date', ''))}</div>
    <div class="muted mono" style="font-size:13px">{sec_html}</div>{_spark([] if wet else prog.get((track, cls), []))}</div>
  <div class="best"><div class="lab">{L('Meilleur tour', 'Best lap')}</div><div class="val">{fmt(r.get('lap'))}</div>
    <div class="sub">{L('tour idéal', 'ideal lap')} {fmt(ideal)}</div>
    <button class="share" data-share="{html.escape(share, quote=True)}">📋 {L('Partager sur Discord', 'Share on Discord')}</button>{_team_btn(share)}</div></div>""")
    css = (
        """<style>.rec{display:grid;grid-template-columns:170px 1fr 180px;gap:16px;align-items:center;background:var(--panel);
border:1px solid var(--line);border-radius:12px;padding:12px 16px;margin-bottom:10px}.thumb{width:160px;height:100px;border:0;background:none;
display:flex;align-items:center;justify-content:center}
.spark{width:100%;max-width:420px;height:70px;margin-top:6px;border-radius:8px}.tr{font-size:18px;font-weight:600}.best{text-align:right}
.best .val{font-family:"JetBrains Mono",monospace;font-size:28px;font-weight:700;color:#FFE500;text-shadow:0 0 12px rgba(255,229,0,.5)}
.share{margin-top:8px;font:inherit;font-size:12px;padding:4px 10px;border-radius:999px;border:1px solid var(--line);background:transparent;color:inherit;cursor:pointer}
.share:hover{border-color:#FFE500}.share.ok{border-color:#3DFFA2;color:#3DFFA2}
@media(max-width:700px){.rec{grid-template-columns:1fr}.best{text-align:left}}</style>
<script>
function recFilter(v) {
  try { localStorage.setItem("apex_rec_game", v); } catch (_) {}
  let n = 0;
  document.querySelectorAll(".rec").forEach(r => { const on = v === "all" || r.dataset.game === v; r.hidden = !on; n += on; });
  const e = document.getElementById("recnone"); if (e) e.hidden = n > 0 || !document.querySelector(".rec");
}
document.addEventListener("DOMContentLoaded", () => {
  const sel = document.getElementById("recgame"); if (!sel) return;
  let v = "all"; try { v = localStorage.getItem("apex_rec_game") || "all"; } catch (_) {}
  sel.value = v; recFilter(sel.value); sel.onchange = () => recFilter(sel.value);
});
document.addEventListener("click", async e => {
  const b = e.target.closest(".share:not(.team)"); if (!b) return;
  const t = b.dataset.share, old = b.textContent;
  let ok = false;
  try { await navigator.clipboard.writeText(t); ok = true; } catch (_) {
    const a = document.createElement("textarea"); a.value = t; document.body.appendChild(a); a.select();
    try { ok = document.execCommand("copy"); } catch (__) {} a.remove(); }
  b.textContent = ok ? "✓ """
        + L(
            "Copié ! Discord s'ouvre sur le forum chronos : ouvre le sujet de ton circuit (ou crée-le) et colle (Ctrl+V)",
            "Copied! Discord opens the lap times forum: open your track's post (or create it) and paste (Ctrl+V)",
        )
        + """" : old;
  const g = (b.closest(".rec") || {}).dataset ? b.closest(".rec").dataset.game : "lmu";
  if (ok) fetch("/api/share/open", { method: "POST", body: JSON.stringify({ kind: "chronos", game: g || "lmu" }) });
  b.classList.toggle("ok", ok); setTimeout(() => { b.textContent = old; b.classList.remove("ok"); }, 5000);
});</script>"""
        + TEAM_JS
    )
    picker = (
        f"<p><label class='muted' for='recgame'>{L('Jeu', 'Game')} </label>"
        f"<select id='recgame' style='font:inherit;padding:4px 8px;border-radius:8px;background:var(--panel);color:inherit;border:1px solid var(--line)'>"
        f"<option value='all'>{L('Tous les jeux', 'All games')}</option><option value='lmu'>Le Mans Ultimate</option>"
        f"<option value='acevo'>Assetto Corsa EVO</option><option value='ams2'>Automobilista 2</option><option value='r3e'>RaceRoom</option><option value='acc'>ACC</option><option value='rf2'>rFactor 2</option><option value='ac1'>Assetto Corsa</option><option value='iracing'>iRacing</option></select></p>"
        f"<p class='muted' id='recnone' hidden>{L('Pas encore de record sur ce jeu.', 'No record on this game yet.')}</p>"
    )
    body = (
        css
        + L(
            "<h1>MEILLEURS TOURS</h1><p class='muted'>Ton record sur chaque circuit, par catégorie (tours valides uniquement).</p>",
            "<h1>BEST LAPS</h1><p class='muted'>Your record on each track, by class (valid laps only).</p>",
        )
        + picker
        + (
            "".join(rows)
            or "<p class='muted'>"
            + L(
                "Pas encore de record : fais quelques tours valides avec Apex Radio ouvert.",
                "No record yet: do a few valid laps with Apex Radio running.",
            )
            + "</p>"
        )
    )
    return _page(L("Meilleurs tours", "Best laps"), body)
