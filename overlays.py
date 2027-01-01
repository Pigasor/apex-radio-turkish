"""
Overlays en jeu (fiche 6, étape 1) : de petites fenêtres posées au-dessus du jeu.

- « radio » : la dernière phrase d'Apex en texte, quelques secondes ;
- « delta » : l'écart au meilleur tour, avec le tour en cours, le meilleur et le dernier ;
- « relatif » : les 2 voitures devant et derrière toi sur la piste, avec l'écart en secondes ;
- « essence » : ce qui reste, conso par tour, tours restants, tour de l'arrêt ;
- « compteur » : rapport, vitesse, régime avec témoins de passage, pédales, TC / ABS / répartition de freinage ;
- « pneus » : température et usure des 4 pneus ;
- « classement » : les premiers de chaque catégorie, et toi au milieu de la tienne ;
- « carte » : le circuit avec toutes les voitures ;
- « radar » : vue de dessus des voitures autour de toi (radar.py), caché quand personne n'est proche.

Chaque bloc est une fenêtre pywebview sans bordure, toujours au-dessus, qui affiche une petite page du tableau de bord
local (/ov?b=radio). Sous Windows, on la rend semi-transparente, « traversable » par la souris (les clics vont au jeu)
et sans prise de focus (le jeu garde le clavier). LMU doit être en fenêtré sans bordure.

Hors Windows (CI, tests) : seule la partie données (`data`) et réglages sert.
"""

from __future__ import annotations

import json
import math
import sys
import threading
import time

BLOCKS = {
    # nom : (largeur, hauteur) en pixels à l'échelle 1
    "delta": (300, 154),  # + temps restant et tour (20/12)
    "radio": (600, 32),
    "relatif": (380, 150),
    "essence": (300, 108),
    "compteur": (340, 130),
    "pneus": (360, 172),  # + le cadre des dégâts autour des pneus (20/12)
    "classement": (340, 300),
    "carte": (300, 300),
    "radar": (260, 260),
    "tuto": (640, 120),  # étape du tuto en cours (23/12, Laurent : « un pop-up par-dessus l'écran ») ; pas de case
    "inputs": (320, 116),  # courbes gaz / frein / volant des dernières secondes (17/12, demande de Laurent)
}
RADAR_RANGES = (20, 30, 50)
DEFAULT = {
    "radio": False,
    "delta": False,
    "relatif": False,
    "essence": False,
    "compteur": False,
    "pneus": False,
    "classement": False,
    "carte": False,
    "radar": False,
    "inputs": False,
    "radar_range": 30,  # m : distance de vue
    "radar_hide": True,  # caché quand aucune voiture n'est dans le radar
    "radar_label": "pos",  # « pos » : position dans la catégorie sur chaque voiture ; « none » : rien
    "radar_colors": "cls",
    "delta_ref": "session",  # delta au meilleur tour de la séance (« session ») ou au record (« record »), 23/12  # « cls » : couleur de la catégorie ; « danger » : gris, rose seulement les voitures collées
    "scale": 1.0,
    "alpha": 0.85,  # opacité de la fenêtre (0,4 à 1)
    "hold": 10,  # secondes d'affichage d'une phrase (0 = toujours la dernière)
    "track_only": True,
    "pos": {},
    "sizes": {},  # taille de chaque bloc (×), réglée à la molette en « mode déplacer »
}

# Win32
GWL_EXSTYLE = -20
WS_EX_LAYERED = 0x00080000
WS_EX_TRANSPARENT = 0x00000020
WS_EX_TOOLWINDOW = 0x00000080
WS_EX_NOACTIVATE = 0x08000000
WS_EX_APPWINDOW = 0x00040000  # « fenêtre d'application » : la fait apparaître dans Alt+Tab et la barre des tâches
LWA_ALPHA = 0x2
SW_HIDE, SW_SHOWNOACTIVATE = 0, 4
HWND_TOPMOST = -1
SWP_NOMOVE, SWP_NOSIZE, SWP_NOACTIVATE, SWP_FRAMECHANGED = 0x2, 0x1, 0x10, 0x20


def clean(cfg: dict | None) -> dict:
    """Réglages valides, complétés par les valeurs par défaut."""
    c = dict(DEFAULT)
    c["pos"] = {}
    c["sizes"] = {}
    if isinstance(cfg, dict):
        for k in (*BLOCKS, "track_only", "radar_hide"):
            if k in cfg and k != "tuto":
                c[k] = bool(cfg[k])
        try:
            r = int(cfg.get("radar_range", c["radar_range"]))
            c["radar_range"] = r if r in RADAR_RANGES else 30
        except (TypeError, ValueError):
            pass
        if cfg.get("radar_label") in {"pos", "none"}:
            c["radar_label"] = cfg["radar_label"]
        if cfg.get("radar_colors") in {"cls", "danger"}:
            c["radar_colors"] = cfg["radar_colors"]
        if cfg.get("delta_ref") in {"session", "record"}:
            c["delta_ref"] = cfg["delta_ref"]
        try:
            c["scale"] = min(1.6, max(0.7, float(cfg.get("scale", c["scale"]))))
            c["alpha"] = min(1.0, max(0.4, float(cfg.get("alpha", c["alpha"]))))
            c["hold"] = 10  # plus de réglage (11/12) : 10 s, comme une phrase de radio qu'on a le temps de lire
        except (TypeError, ValueError):
            pass
        sizes = cfg.get("sizes") if isinstance(cfg.get("sizes"), dict) else {}
        # plus de réglage « Taille » général (11/12) : chaque bloc se règle à la molette sur l'écran. L'ancienne taille
        # générale est reportée sur chaque bloc, pour que rien ne change de taille à l'écran
        old = c["scale"]
        for b in BLOCKS:
            try:
                v = float(sizes.get(b, 1.0)) * old
                if b in sizes or abs(old - 1.0) > 1e-6:
                    c["sizes"][b] = round(min(2.5, max(0.5, v)), 2)
            except (TypeError, ValueError):
                pass
        c["scale"] = 1.0
        pos = cfg.get("pos") if isinstance(cfg.get("pos"), dict) else {}
        for b in BLOCKS:
            p = pos.get(b)
            if isinstance(p, (list, tuple)) and len(p) == 2:
                try:
                    c["pos"][b] = [int(p[0]), int(p[1])]
                except (TypeError, ValueError):
                    pass
    return c


def last_radio(radio: list, now: float, hold: float) -> dict | None:
    """Dernière phrase d'Apex à afficher (pas les questions du pilote), ou None si elle est trop vieille."""
    for m in radio or []:
        if m.get("me"):
            continue
        w = m.get("w")
        age = (now - w) if w else None
        if hold and (age is None or age > hold):
            return None
        return {"text": m.get("text", ""), "urgent": bool(m.get("urgent")), "age": round(age) if age is not None else None}
    return None


def _ref_time(ref, f: float) -> float | None:
    """Temps de passage du tour de référence à la fraction f du tour (interpolé)."""
    n = len(ref)
    x = (f % 1.0) * n
    i = int(x)
    a = ref[i] if i < n else None
    if a is None:
        return None
    b = ref[i + 1] if i + 1 < n else None
    return a + (b - a) * (x - i) if b is not None and b >= a else a


def _ref_gap(ref, f_me: float, f_car: float, lap: float) -> float | None:
    """Secondes pour aller de f_me à f_car en suivant le tour de référence (vitesse réelle virage par virage),
    mis à l'échelle de ton rythme actuel. 20/12 (Laurent) : écarts différents de ceux de son dashboard."""
    # ref[i] = temps à l'entrée de la case i : le tour complet, c'est la dernière case plus sa durée
    total = ref[-1] + max(0.0, ref[-1] - ref[-2]) if ref and ref[-1] else None
    t_me, t_car = _ref_time(ref, f_me), _ref_time(ref, f_car)
    if not total or t_me is None or t_car is None:
        return None
    dt = (t_car - t_me) % total
    return dt * (lap / total) if lap else dt


def session_left(snap) -> dict | None:
    """Ce qui reste de la séance (20/12, Laurent : sans le HUD du jeu, plus de temps restant ni de tours en qualif et en
    course) : {"t": secondes, "lap": tour en cours, "est": tours en tout (estimé, course)} pour une séance au temps,
    {"lap": n, "of": total} pour une course au nombre de tours."""
    lap = (getattr(snap, "laps_done", 0) or 0) + 1
    t = getattr(snap, "time_left", None)
    if isinstance(t, (int, float)) and 0 <= t < 48 * 3600:
        out = {"t": round(t), "lap": lap}
        avg = getattr(snap, "last_lap", None) or getattr(snap, "best_lap", None)
        if getattr(snap, "session", "") == "course" and isinstance(avg, (int, float)) and avg > 20:
            out["est"] = lap + math.ceil(t / avg)  # le tour en cours finit, puis ce que le chrono laisse
        return out
    m = getattr(snap, "max_laps", None)
    if isinstance(m, int) and 0 < m < 10000:
        return {"lap": min(m, lap), "of": m}
    return None


def relative(snap, n: int = 2, ref: list | None = None) -> list[dict]:
    """Les `n` voitures juste devant et juste derrière toi SUR LA PISTE (toutes classes), avec l'écart en secondes.
    Avec un tour de référence (temps de passage), l'écart suit la vraie vitesse le long du tour ; sinon, estimé à partir
    de la distance et de ton temps au tour. Devant : écart négatif ; derrière : positif."""
    cars = getattr(snap, "cars", None) or []
    me = next((c for c in cars if c.get("me")), None)
    if not me:
        return []
    lap = getattr(snap, "best_lap", None) or getattr(snap, "last_lap", None) or 100.0
    if ref and (len(ref) < 20 or any(x is None for x in ref)):
        ref = None
    my_laps = me.get("laps") or 0.0
    rows = []
    for c in cars:
        if c.get("me") or c.get("pits") or c.get("dnf"):
            continue
        d = ((c.get("f") or 0.0) - (me.get("f") or 0.0) + 0.5) % 1.0 - 0.5  # -0,5..0,5 tour : devant si > 0
        lapdiff = round((c.get("laps") or 0.0) - my_laps - d)  # +1 : un tour d'avance sur toi (il te prend un tour)
        gap = -d * lap
        if ref:
            fm, fc = me.get("f") or 0.0, c.get("f") or 0.0
            g = _ref_gap(ref, fm, fc, lap) if d > 0 else _ref_gap(ref, fc, fm, lap)
            if g is not None and g < lap * 0.6:
                gap = -g if d > 0 else g
        rows.append(
            {
                "d": d,
                "gap": round(gap, 1),
                "p": c.get("p"),
                "name": c.get("name") or "",
                "cls": c.get("cls") or "",
                "lap": lapdiff,
            }
        )
    ahead = sorted((r for r in rows if r["d"] > 0), key=lambda r: r["d"])[:n][::-1]
    behind = sorted((r for r in rows if r["d"] <= 0), key=lambda r: -r["d"])[:n]
    meinfo = {"d": 0.0, "gap": None, "p": me.get("p"), "name": me.get("name") or "", "cls": me.get("cls") or "", "lap": 0, "me": True}
    out = ahead + [meinfo] + behind
    for r in out:
        r.pop("d", None)
    return out


def fuel(snap, plan: dict) -> dict:
    """Bloc essence : litres (et énergie virtuelle), conso, tours restants, tour de l'arrêt."""
    plan = plan or {}
    cap = getattr(snap, "fuel_capacity", 0.0) or 0.0
    f = getattr(snap, "fuel", 0.0) or 0.0
    return {
        "fuel": round(f, 1),
        "pct": round(100 * f / cap) if cap else None,
        "energy": round(100 * snap.energy) if getattr(snap, "energy", None) is not None else None,
        "fpl": plan.get("fuel_per_lap"),
        "epl": plan.get("energy_per_lap"),  # énergie virtuelle par tour (0..1)
        "range": plan.get("range_laps"),
        "box": plan.get("box_lap"),
        "stops": plan.get("stops_needed"),
        "by": plan.get("limited_by") or "",
    }


def dash(snap) -> dict:
    """Compteur : rapport, vitesse (km/h), régime, pédales, TC / ABS / répartition de freinage."""
    cs = getattr(snap, "car_state", None) or {}
    return {
        "gear": getattr(snap, "gear", 0),
        "kmh": round((getattr(snap, "speed", 0.0) or 0.0) * 3.6),
        "rpm": cs.get("rpm"),
        "rpm_max": cs.get("rpm_max"),
        "thr": cs.get("thr"),
        "brk": cs.get("brk"),
        "tc": cs.get("tc"),
        "tccut": cs.get("tccut"),
        "abs": cs.get("abs"),
        "bias": cs.get("bias"),
        "limiter": bool(getattr(snap, "limiter", False)),
    }


def dash_fast(d: dict, m: dict) -> dict:
    """Compteur complété par la lecture rapide (50 fois/s) : vitesse, pédales, rapport, régime."""
    d = dict(d)
    if m.get("speed") is not None:
        d["kmh"] = round(m["speed"] * 3.6)
    for k in ("thr", "brk", "gear", "rpm", "rpm_max"):
        v = m.get(k)
        if v is not None:
            d[k] = round(float(v), 2) if k in {"thr", "brk"} else int(v)
    return d


def tyres(snap) -> dict:
    """Pneus : température (°C) et ses 3 zones (gauche, centre, droite) si le jeu les donne, usure (% restant),
    pression (kPa), température idéale."""
    # LMU envoie 0 K (-273 °C) tant que la voiture n'a pas roulé : pas de valeur plutôt qu'un faux -273°
    temp = [round(t) if t > -50 else 0 for t in (getattr(snap, "tyre_temp", None) or [0] * 4)]
    zones = getattr(snap, "tyre_zones", None)
    ok = isinstance(zones, list) and len(zones) == 4 and all(isinstance(z, list | tuple) and len(z) == 3 for z in zones)
    press = getattr(snap, "tyre_pressure", None) or [0] * 4
    # ACC et AC EVO ne donnent pas l'usure (toujours 100 %) : on ne l'affiche pas plutôt qu'un faux « 100 % »
    no_wear = getattr(snap, "game", "lmu") in {"acc", "acevo"}
    return {
        "temp": temp,
        "zones": [[round(v) if -30 < v < 250 and temp[i] else temp[i] for v in zones[i]] for i in range(4)]
        if ok
        else [[t] * 3 for t in temp],
        "wear": [None] * 4 if no_wear else [round(100 * w) for w in (getattr(snap, "tyre_wear", None) or [1] * 4)],
        "brake": [round(v) if v is not None and -50 < v < 1500 else None for v in (getattr(snap, "brake_temp", None) or [None] * 4)],
        "press": [round(p) if 0 < p < 1000 else None for p in press],
        "opt": getattr(snap, "tyre_opt", 0) or 85,
        # dégâts (20/12, Laurent : on ne voit pas où la voiture est touchée) : 8 zones de carrosserie (0, 1, 2),
        # crevaison et roue perdue par roue
        "dmg": damage_zones(snap),
        # suspensions (LMU seulement, de 0 à 1) : un ressort dans chaque coin de l'overlay ; None = le jeu ne le donne pas
        "susp": [None if v is None else round(max(0.0, min(1.0, float(v))), 2) for v in sd][:4]
        if (sd := getattr(snap, "susp_dmg", None))
        else None,
        "flat": [bool(x) for x in (list(getattr(snap, "flat", None) or []) + [False] * 4)[:4]],
        "off": [bool(x) for x in (list(getattr(snap, "wheel_off", None) or []) + [False] * 4)[:4]],
    }


def damage_zones(snap) -> list[int]:
    """Dégâts de carrosserie dans l'ordre de l'overlay (comme TinyPedal) : ligne par ligne, de gauche à droite et de
    l'avant vers l'arrière : avant gauche, avant, avant droit, gauche, droite, arrière gauche, arrière, arrière droit.
    0 rien, 1 léger, 2 gros, 3 pièce arrachée. Ordre LMU / rF2 de mDentSeverity repris de TinyPedal (GPL v3) :
    0 avant, 1 avant gauche, 2 gauche, 3 arrière gauche, 4 arrière, 5 arrière droit, 6 droite, 7 avant droit."""
    d = [max(0, min(2, int(x or 0))) for x in (list(getattr(snap, "dents", None) or []) + [0] * 8)[:8]]
    game = getattr(snap, "game", "lmu")
    if game in ("lmu", "rf2"):
        rear = 3 if getattr(snap, "part_off", False) is True else d[4]  # LMU : seul l'aileron arrière peut partir
        return [d[1], d[0], d[7], d[2], d[6], d[3], rear, d[5]]
    if game in ("acc", "acevo", "ac1"):  # avant, droite, arrière, gauche, centre
        return [0, d[0], 0, d[3], d[1], 0, d[2], 0]
    return [0, d[0], 0, 0, 0, 0, d[4], 0]  # AMS2, RaceRoom : avant / arrière seulement


def damage_pct(zones: list[int]) -> int:
    """État général de la carrosserie en % (100 = intacte), comme TinyPedal : 8 zones notées 0 à 2."""
    return round(100 - sum(min(2, z) for z in zones) / 16 * 100)


ZONE_NAMES = (
    ("avant gauche", "front left"),
    ("avant", "front"),
    ("avant droit", "front right"),
    ("flanc gauche", "left side"),
    ("flanc droit", "right side"),
    ("arrière gauche", "rear left"),
    ("arrière", "rear"),
    ("arrière droit", "rear right"),
)


def damage_where(zones: list[int], before: list[int] | None = None) -> str:
    """« avant gauche, flanc droit » : zones touchées (seulement celles qui ont empiré depuis `before`)."""
    from i18n import L

    out = []
    for k, z in enumerate(zones):
        if z and (before is None or z > before[k]):
            fr, en = ZONE_NAMES[k]
            out.append(L(fr, en) + (L(" (aileron arraché)", " (wing off)") if z >= 3 else ""))
    return ", ".join(out)


def inputs(snap) -> dict:
    """Pédales et volant (le tableau de bord les complète 50 fois par seconde avec la lecture rapide)."""
    cs = getattr(snap, "car_state", None) or {}
    return {"thr": cs.get("thr") or 0.0, "brk": cs.get("brk") or 0.0, "steer": 0.0, "gear": getattr(snap, "gear", 0)}


def inputs_fast(d: dict, m: dict) -> dict:
    d = dict(d)
    for k in ("thr", "brk", "steer"):
        v = m.get(k)
        if v is not None:
            d[k] = round(max(-1.0, min(1.0, float(v))), 3)
    if m.get("gear") is not None:
        d["gear"] = int(m["gear"])
    if m.get("f") is not None:
        d["f"] = round(float(m["f"]), 4)  # position sur le tour : pour les courbes du tour de référence
    return d


_REF: dict = {}


def ref_inputs(key: str | None) -> dict:
    """Tour de référence de l'overlay « inputs » (17/12, demande de Laurent) : le même que la page Comparer
    propose d'office, le plus rapide des tours importés d'autres pilotes, sinon ton meilleur tour.
    Frein / gaz (0-100) et volant (-100..100) sur NBIN cases le long du tour."""
    if not key:
        return {}
    from reflap import LAPS, RefLap

    f = LAPS / RefLap._file(key).name
    try:
        mt = f.stat().st_mtime
    except OSError:
        return {}
    if _REF.get("k") == (key, mt):
        return _REF["v"]
    try:
        d = json.loads(f.read_text(encoding="utf-8"))
    except Exception:
        return {}
    shared = sorted(d.get("shared") or [], key=lambda x: x.get("lap") or 9e9)
    lap = shared[0] if shared else d.get("best")
    out = {}
    if lap and lap.get("b") and lap.get("t"):
        out = {
            "who": (lap.get("driver") or "?") if shared else "",  # vide = ton meilleur tour
            "lap": lap.get("lap"),
            "b": lap["b"],
            "t": lap["t"],
            "s": lap.get("s"),
        }
    _REF.update(k=(key, mt), v=out)
    return out


def standings(snap, per_class: int = 3) -> list[dict]:
    """Classement multiclasse : par catégorie (dans l'ordre de la course), les `per_class` premiers ;
    dans TA catégorie, aussi la voiture devant toi, toi et celle derrière. Écart (s) avec toi dans ta catégorie."""
    cars = [c for c in (getattr(snap, "cars", None) or []) if not c.get("dnf")]
    if not cars:
        return []
    gaps = {r.get("name"): r.get("gap") for r in (getattr(snap, "rivals", None) or [])}
    groups: dict = {}
    for c in sorted(cars, key=lambda c: c.get("p") or 999):
        groups.setdefault(c.get("cls") or "", []).append(c)
    out = []
    for cls, lst in groups.items():
        mine = next((k for k, c in enumerate(lst) if c.get("me")), None)
        keep = set(range(min(per_class, len(lst))))
        if mine is not None:
            keep |= {k for k in (mine - 1, mine, mine + 1) if 0 <= k < len(lst)}
        rows = []
        last = -1
        for k in sorted(keep):
            c = lst[k]
            if last >= 0 and k > last + 1:
                rows.append({"gapline": True})
            g = gaps.get(c.get("name")) if mine is not None and not c.get("me") else None
            rows.append({"cp": k + 1, "name": c.get("name") or "", "me": bool(c.get("me")), "pits": bool(c.get("pits")), "gap": g})
            last = k
        out.append({"cls": cls, "n": len(lst), "rows": rows})
    return out


def yellow_sectors(snap) -> list:
    """Secteurs sous drapeau jaune pour la carte (tous en FCY / safety car)."""
    if snap is None:
        return []
    if (getattr(snap, "fcy_state", 0) or 0) > 0 or getattr(snap, "yellow", False):
        return [1, 2, 3]
    return sorted(int(x) for x in (getattr(snap, "yellow_sectors", None) or []) if x in (1, 2, 3))


def map_cars(snap) -> list[dict]:
    """Carte : position de chaque voiture (x, z), catégorie, et toi."""
    return [
        {
            "x": round(c.get("x", 0.0), 1),
            "z": round(c.get("z", 0.0), 1),
            "cls": c.get("cls") or "",
            "me": bool(c.get("me")),
            "pits": bool(c.get("pits")),
        }
        for c in (getattr(snap, "cars", None) or [])
        if not c.get("dnf") and "x" in c
    ]


def driving(snap) -> bool:
    """Vraiment en piste : dans la voiture et pas arrêté au garage (25/12, Laurent : « c'est chiant de les avoir
    quand t'es dans le menu »). Au garage de LMU, on est dans les menus de la séance (setup, stratégie, départ)."""
    if not getattr(snap, "on_track", False):
        return False
    return not (getattr(snap, "in_garage", False) and float(getattr(snap, "speed", 0) or 0) < 2)


def data(snap, times: dict, radio: list, cfg: dict, now: float | None = None, plan: dict | None = None, ref=None) -> dict:
    """Ce qu'affichent les petites pages des overlays (/api/ov)."""
    now = time.time() if now is None else now
    return {
        "on_track": bool(getattr(snap, "on_track", False)),
        "delta": (times or {}).get("delta"),
        "delta_ref": (times or {}).get("delta_ref"),
        "cur": getattr(snap, "lap_time", None),
        "best": getattr(snap, "best_lap", None),
        "last": getattr(snap, "last_lap", None),
        "left": session_left(snap),
        "radio": last_radio(radio, now, cfg.get("hold", 10)),
        "rel": relative(snap, ref=ref) if cfg.get("relatif") else [],
        "fuel": fuel(snap, plan) if cfg.get("essence") else None,
        "dash": dash(snap) if cfg.get("compteur") else None,
        "inp": inputs(snap) if cfg.get("inputs") else None,
        "tyres": tyres(snap) if cfg.get("pneus") else None,
        "stand": standings(snap) if cfg.get("classement") else [],
        "cars": map_cars(snap) if cfg.get("carte") else [],
        "ysec": yellow_sectors(snap) if cfg.get("carte") else [],
        "scale": cfg.get("scale", 1.0),
        "scales": {b: block_scale(cfg, b) for b in BLOCKS},
        "rcfg": {"label": cfg.get("radar_label", "pos"), "colors": cfg.get("radar_colors", "cls")},
    }


def block_scale(cfg: dict, name: str) -> float:
    """Taille d'un bloc (molette en « mode déplacer ») ; la taille générale reste à 1 depuis le 11/12."""
    return round(cfg.get("scale", 1.0) * (cfg.get("sizes") or {}).get(name, 1.0), 3)


class _Api:
    """Appelé par la page de l'overlay (window.pywebview.api) pour ajuster la hauteur de sa fenêtre."""

    def __init__(self, mgr, name: str) -> None:
        self._mgr, self._name = mgr, name

    def fit(self, h) -> None:
        try:
            self._mgr.fit(self._name, int(h))
        except Exception:
            pass

    def zoom(self, step) -> None:
        try:
            self._mgr.zoom(self._name, float(step))
        except Exception:
            pass


class Overlays:
    def __init__(self, base_url: str, cfg: dict, save, get_state) -> None:
        self.base = base_url
        self.cfg = clean(cfg)
        self._save = save  # sauve les réglages (dict) dans config.json
        self._state = get_state  # -> (snap, radio)
        self.wins: dict = {}
        self.moving = False
        self.hidden = False  # « tout cacher » (raccourci Ctrl+Maj+O)
        self.started = False
        self._lock = threading.Lock()
        self.radar = None  # radar.Radar (app.py) : pour cacher le radar quand personne n'est proche
        self.tuto = None  # () -> bool (app.py) : le tuto est en cours, on montre son bloc par-dessus le jeu

    # ------------------------------------------------------------ réglages
    def ui(self) -> dict:
        return {**self.cfg, "moving": self.moving, "hidden": self.hidden, "available": sys.platform == "win32" and self.started}

    def set(self, new: dict) -> dict:
        old = self.cfg
        merged = {**old, **(new or {})}
        merged["pos"] = old.get("pos", {})
        merged["sizes"] = old.get("sizes", {})
        self.cfg = clean(merged)
        self._save(self.cfg)
        if self.started:
            threading.Thread(target=self._sync, daemon=True).start()
        return self.ui()

    def toggle_move(self) -> dict:
        self.moving = not self.moving
        if not self.moving:
            self._store_positions()
        for name in list(self.wins):
            self._style(name)
        return self.ui()

    def toggle_hidden(self) -> dict:
        self.hidden = not self.hidden
        return self.ui()

    # ------------------------------------------------------------ fenêtres
    def start(self) -> None:
        """À appeler une fois la fenêtre principale ouverte (boucle pywebview lancée)."""
        if self.started or sys.platform != "win32":
            return
        self.started = True
        threading.Thread(target=self._loop, daemon=True, name="overlays").start()
        threading.Thread(target=self._hotkey, daemon=True, name="overlays-hotkey").start()

    def _default_pos(self, name: str) -> list:
        import ctypes

        sw = ctypes.windll.user32.GetSystemMetrics(0)  # largeur de l'écran principal (triple écran « surround » = 3 écrans)
        w, _h = self._size(name)
        s = self.cfg["scale"]
        dw = int(BLOCKS["delta"][0] * s)
        if name == "relatif":  # à gauche du delta
            return [sw // 2 - dw // 2 - int(20 * s) - w, 30]
        if name == "essence":  # à droite du delta
            return [sw // 2 + dw // 2 + int(20 * s), 30]
        if name in {"compteur", "pneus"}:  # en bas au centre, côte à côte
            cw = int(BLOCKS["compteur"][0] * s)
            sh = ctypes.windll.user32.GetSystemMetrics(1)
            y = sh - int(200 * s)
            return [sw // 2 - cw - int(10 * s), y] if name == "compteur" else [sw // 2 + int(10 * s), y]
        if name == "classement":  # à gauche
            return [sw // 2 - int(900 * s), int(150 * s)]
        if name == "carte":  # à droite
            return [sw // 2 + int(600 * s), int(150 * s)]
        if name == "inputs":  # en bas, à gauche du compteur
            sh = ctypes.windll.user32.GetSystemMetrics(1)
            cw = int(BLOCKS["compteur"][0] * s)
            return [sw // 2 - cw - int(30 * s) - w, sh - int(200 * s)]
        if name == "tuto":  # en haut au centre, sous le delta
            return [sw // 2 - w // 2, int(200 * s)]
        if name == "radar":  # au centre, sous ta voiture
            sh = ctypes.windll.user32.GetSystemMetrics(1)
            return [sw // 2 - w // 2, sh // 2 + int(40 * s)]
        return [sw // 2 - w // 2, 30 if name == "delta" else int(170 * s)]

    def _size(self, name: str) -> tuple:
        w, h = BLOCKS[name]
        s = block_scale(self.cfg, name)
        return int(w * s), int(h * s)

    def zoom(self, name: str, step: float) -> None:
        """Agrandit / réduit un bloc (molette ou boutons − / + en « mode déplacer »)."""
        if not self.moving or name not in BLOCKS:
            return
        cur = (self.cfg.get("sizes") or {}).get(name, 1.0)
        new = round(min(2.5, max(0.5, cur + (0.1 if step > 0 else -0.1))), 2)
        if new == cur:
            return
        self.cfg.setdefault("sizes", {})[name] = new
        self._save(self.cfg)
        rec = self.wins.get(name)
        if rec:
            w, _ = self._size(name)
            rec["h"] = int(rec["h"] * new / cur)
            try:
                rec["win"].resize(w, rec["h"])
            except Exception:
                pass

    def _create(self, name: str) -> None:
        import webview

        w, h = self._size(name)
        x, y = self.cfg["pos"].get(name) or self._default_pos(name)
        win = webview.create_window(
            f"Apex Radio overlay {name}",
            f"{self.base}/ov?b={name}",
            js_api=_Api(self, name),
            width=w,
            height=h,
            x=x,
            y=y,
            frameless=True,
            on_top=True,
            focus=False,
            easy_drag=True,
            resizable=False,
            background_color="#000000",
            hidden=True,
        )
        self.wins[name] = {"win": win, "hwnd": None, "shown": False, "h": h}

    def _hwnd(self, name: str) -> int | None:
        rec = self.wins.get(name)
        if not rec:
            return None
        if not rec["hwnd"]:
            import ctypes

            u = ctypes.windll.user32
            try:
                h = int(rec["win"].native.Handle.ToInt64())
            except Exception:
                h = u.FindWindowW(None, f"Apex Radio overlay {name}") or 0
            # toujours la fenêtre de premier niveau (GA_ROOT) : cacher seulement la vue web à l'intérieur laissait
            # un rectangle noir à l'écran (Laurent, 10/12)
            rec["hwnd"] = (u.GetAncestor(h, 2) or h) if h else None
        return rec["hwnd"]

    def _style(self, name: str) -> None:
        """Semi-transparent, sans focus, hors barre des tâches ; traversable par la souris sauf en « mode déplacer »."""
        h = self._hwnd(name)
        if not h:
            return
        import ctypes

        u = ctypes.windll.user32
        old = u.GetWindowLongW(h, GWL_EXSTYLE)
        # fenêtre « outil » sans drapeau « application » : ni Alt+Tab ni barre des tâches (10/12 : une entrée Alt+Tab
        # par overlay, comme TinyPedal ou RaceLab il ne faut pas)
        ex = (old | WS_EX_LAYERED | WS_EX_TOOLWINDOW | WS_EX_NOACTIVATE) & ~WS_EX_APPWINDOW
        ex = ex & ~WS_EX_TRANSPARENT if self.moving else ex | WS_EX_TRANSPARENT
        u.SetWindowLongW(h, GWL_EXSTYLE, ex)
        u.SetLayeredWindowAttributes(h, 0, int(255 * self.cfg["alpha"]), LWA_ALPHA)
        u.SetWindowPos(h, HWND_TOPMOST, 0, 0, 0, 0, SWP_NOMOVE | SWP_NOSIZE | SWP_NOACTIVATE | SWP_FRAMECHANGED)
        if (old ^ ex) & (WS_EX_TOOLWINDOW | WS_EX_APPWINDOW) and u.IsWindowVisible(h):
            # Windows ne retire une fenêtre déjà affichée d'Alt+Tab qu'après l'avoir cachée puis remontrée
            u.ShowWindow(h, SW_HIDE)
            u.ShowWindow(h, SW_SHOWNOACTIVATE)

    def _show(self, name: str, on: bool) -> None:
        rec = self.wins.get(name)
        h = self._hwnd(name)
        if not rec or not h:
            return
        import ctypes

        u = ctypes.windll.user32
        if rec["shown"] == on and bool(u.IsWindowVisible(h)) == on:
            return  # déjà dans le bon état (on vérifie la vraie fenêtre, pas seulement ce qu'on croit)
        if on:
            self._style(name)  # le style « outil » AVANT d'afficher : sinon la fenêtre entre dans Alt+Tab
        u.ShowWindow(h, SW_SHOWNOACTIVATE if on else SW_HIDE)  # sans voler le focus au jeu
        rec["shown"] = on

    def fit(self, name: str, h: int) -> None:
        rec = self.wins.get(name)
        if not rec or h <= 0 or abs(h - rec["h"]) < 2:
            return
        rec["h"] = h
        w, _ = self._size(name)
        try:
            rec["win"].resize(w, h)
        except Exception:
            pass

    def _store_positions(self) -> None:
        import ctypes
        from ctypes import wintypes

        for name in list(self.wins):
            h = self._hwnd(name)
            if not h:
                continue
            r = wintypes.RECT()
            if ctypes.windll.user32.GetWindowRect(h, ctypes.byref(r)):
                self.cfg["pos"][name] = [r.left, r.top]
        self._save(self.cfg)

    def _sync(self) -> None:
        """Crée les fenêtres des blocs cochés, cache les autres ; applique taille et transparence."""
        with self._lock:
            for name in BLOCKS:
                if name == "tuto":
                    continue  # pas de case : il suit le tuto (_loop)
                if not self.cfg.get(name) and name in self.wins:
                    # bloc décoché : on ferme sa fenêtre pour de bon (10/12 : des rectangles noirs restaient à l'écran)
                    rec = self.wins.pop(name)
                    try:
                        h = rec["hwnd"]
                        if h:
                            import ctypes

                            ctypes.windll.user32.ShowWindow(h, SW_HIDE)
                        rec["win"].destroy()
                    except Exception as e:
                        print(f"  Overlay {name} (fermeture) : {e.__class__.__name__}: {e}")
                    continue
                if self.cfg.get(name) and name not in self.wins:
                    try:
                        self._create(name)
                        time.sleep(0.5)
                        self._style(name)
                    except Exception as e:
                        print(f"  Overlay {name} : {e.__class__.__name__}: {e}")
                rec = self.wins.get(name)
                if rec:
                    w, _ = self._size(name)
                    try:
                        rec["win"].resize(w, rec["h"])
                    except Exception:
                        pass
                    self._style(name)

    def _loop(self) -> None:
        self._sync()
        while True:
            try:
                snap, radio = self._state()
                tuto = bool(self.tuto and self.tuto())
                if tuto and "tuto" not in self.wins:
                    with self._lock:
                        try:
                            self._create("tuto")
                            time.sleep(0.5)
                            self._style("tuto")
                        except Exception as e:
                            print(f"  Overlay tuto : {e.__class__.__name__}: {e}")
                for name in list(self.wins):
                    want = bool(self.cfg.get(name)) and not self.hidden
                    if name == "tuto":
                        want = tuto and (self.moving or not self.hidden)  # au garage aussi
                    elif self.moving:
                        want = bool(self.cfg.get(name))
                    elif self.cfg["track_only"] and not driving(snap):
                        want = False
                    elif name == "radio" and want:
                        want = last_radio(radio, time.time(), self.cfg["hold"]) is not None
                    elif name == "radar" and want and self.cfg["radar_hide"]:
                        want = self.radar is not None and self.radar.near()
                    self._show(name, want)
            except Exception as e:
                print(f"  Overlays : {e.__class__.__name__}: {e}")
                time.sleep(5)
            time.sleep(0.3)

    def _hotkey(self) -> None:
        """Ctrl+Maj+O : tout cacher / tout montrer (raccourci Windows global, le jeu garde le focus)."""
        import ctypes
        from ctypes import wintypes

        u = ctypes.windll.user32
        if not u.RegisterHotKey(None, 0xA9E, 0x0002 | 0x0004 | 0x4000, ord("O")):  # Ctrl | Maj | sans répétition
            print("  Overlays : raccourci Ctrl+Maj+O déjà pris par une autre appli")
            return
        msg = wintypes.MSG()
        while u.GetMessageW(ctypes.byref(msg), None, 0, 0) != 0:
            if msg.message == 0x0312:  # WM_HOTKEY
                self.toggle_hidden()
