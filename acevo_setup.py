"""Setups d'AC EVO : fichiers .carsetup dans « Parties sauvegardées\\ACE\\Car Setups\\<voiture>\\<circuit> ».

Le jeu les écrit en protobuf (binaire). Champs relevés le 24/12/2026 sur la BMW M4 GT3 Evo de Laurent, à Brands Hatch,
avec les captures du garage (setup « test pour apex radio ») :
- 4 (une fois par roue : avant gauche, avant droit, arrière gauche, arrière droit) : 1 pression (psi), 2 carrossage (°),
  3 pincement (°) ; 4 lanceur (avant seulement, pas en clair : on n'y touche pas)
- 2 (par roue) : 1 raideur de suspension (N/m), 2.2 taux de butée (N) ; 2.1 amplitude de butée (pas en clair)
- 3 (par roue) : 1 butée lente, 3 détente lente (crans)
- 1 : 1 barres antiroulis [avant, arrière] (N/m), 2 rapport de direction, 3.1 répartition de freinage avant (%),
      3.2 multiplicateur de couple de freinage (%), 4.3 précharge du différentiel (Nm)
- 5 : 1 TC1, 3 ABS, 5 tours de télémétrie enregistrés
- 6 : 2 hauteur de caisse avant (mm), 3 arrière (mm), 5 angle de l'aileron arrière (°)
- 7 : 1 carburant (L)

Apex n'écrit qu'une COPIE (« APEX <circuit> Course.carsetup ») en ne changeant que ces nombres (4 octets chacun, à la même
place) : tout le reste du fichier est gardé octet pour octet, et un setup du joueur n'est jamais modifié.
Les bornes de chaque réglage ne sont pas dans le fichier : Apex fait de petits pas, et le joueur vérifie dans le garage.
"""

from __future__ import annotations

import json
import os
import re
import struct
import threading
import unicodedata
from pathlib import Path

import i18n
from i18n import L
from paths import DATA

STATE = DATA / "acevo_setups.json"  # setup choisi par voiture et circuit, fichiers APEX créés
BACKUPS = DATA / "setup_backups" / "acevo"  # versions APEX remplacées, gardées hors du dossier d'AC EVO
WHEELS = ("FL", "FR", "RL", "RR")  # ordre des roues dans le fichier
MAX_BALANCE = 3  # comme l'atelier LMU : au plus 3 changements d'équilibre à la fois
_lock = threading.Lock()

# clé, chemin dans le fichier, libellé FR / EN (ceux du garage d'AC EVO), unité, décimales, pas d'un cran d'Apex
# un chemin est une liste de (n° de champ, rang) ; (champ, rang, k) = k-ième nombre d'une liste « empaquetée »
WHEEL_PARAMS = [
    ("pression", lambda w: [(4, w), (1, 0)], "Pression", "Pressure", "psi", 1, 0.5),
    ("carrossage", lambda w: [(4, w), (2, 0)], "Carrossage", "Camber", "°", 1, 0.2),
    ("pincement", lambda w: [(4, w), (3, 0)], "Pincement", "Toe", "°", 2, 0.05),
    ("ressort", lambda w: [(2, w), (1, 0)], "Raideur de suspension", "Spring rate", "N/m", 0, 5000),
    ("taux_butee", lambda w: [(2, w), (2, 0), (2, 0)], "Taux de butée", "Bump stop rate", "N", 0, 100),
    ("butee_lente", lambda w: [(3, w), (1, 0)], "Butée lente", "Slow bump", "", 0, 1),
    ("detente_lente", lambda w: [(3, w), (3, 0)], "Détente lente", "Slow rebound", "", 0, 1),
]
CAR_PARAMS = [
    ("arb_av", [(1, 0), (1, 0, 0)], "Barre antiroulis avant", "Front anti-roll bar", "N/m", 0, 2500),
    ("arb_ar", [(1, 0), (1, 0, 1)], "Barre antiroulis arrière", "Rear anti-roll bar", "N/m", 0, 2500),
    ("repartition", [(1, 0), (3, 0), (1, 0)], "Répartition de freinage avant", "Front brake bias", "%", 1, 1.0),
    ("couple_frein", [(1, 0), (3, 0), (2, 0)], "Multiplicateur de couple de freinage", "Brake torque multiplier", "%", 0, 5),
    ("precharge", [(1, 0), (4, 0), (3, 0)], "Précharge du différentiel", "Diff preload", "Nm", 0, 10),
    ("direction", [(1, 0), (2, 0)], "Rapport de direction", "Steering ratio", "", 0, 1),
    ("tc", [(5, 0), (1, 0)], "TC1", "TC1", "", 0, 1),
    ("abs", [(5, 0), (3, 0)], "ABS", "ABS", "", 0, 1),
    ("hauteur_av", [(6, 0), (2, 0)], "Hauteur de caisse avant", "Front ride height", "mm", 0, 1),
    ("hauteur_ar", [(6, 0), (3, 0)], "Hauteur de caisse arrière", "Rear ride height", "mm", 0, 1),
    ("aileron", [(6, 0), (5, 0)], "Angle de l'aileron arrière", "Rear wing angle", "°", 0, 1),
    ("carburant", [(7, 0), (1, 0)], "Carburant", "Fuel", "L", 0, 1),
]
# réglages qui ne descendent jamais sous zéro (crans, aides)
NOT_NEGATIVE = {
    "pression",
    "ressort",
    "taux_butee",
    "butee_lente",
    "detente_lente",
    "arb_av",
    "arb_ar",
    "repartition",
    "couple_frein",
    "precharge",
    "direction",
    "tc",
    "abs",
    "hauteur_av",
    "hauteur_ar",
    "carburant",
}


# ===================================================================== lecture du fichier
def _varint(b: bytes, i: int) -> tuple[int, int]:
    r = s = 0
    while True:
        if i >= len(b) or s > 63:
            raise ValueError("varint")
        x = b[i]
        i += 1
        r |= (x & 0x7F) << s
        s += 7
        if not x & 0x80:
            return r, i


def fields(b: bytes, start: int = 0, end: int | None = None) -> list[tuple[int, int, int, int]]:
    """(n° de champ, type, début des données, fin) de chaque champ d'un message protobuf."""
    i, end = start, len(b) if end is None else end
    out = []
    while i < end:
        key, i = _varint(b, i)
        f, wt = key >> 3, key & 7
        if wt == 0:
            _, j = _varint(b, i)
        elif wt == 1:
            j = i + 8
        elif wt == 5:
            j = i + 4
        elif wt == 2:
            n, i = _varint(b, i)
            j = i + n
        else:
            raise ValueError(f"type {wt}")
        if j > end:
            raise ValueError("fichier coupé")
        out.append((f, wt, i, j))
        i = j
    return out


def find(b: bytes, path: list) -> int | None:
    """Position du nombre (4 octets) au bout du chemin, ou None (réglage absent de ce fichier)."""
    start, end = 0, len(b)
    for depth, step in enumerate(path):
        try:
            hits = [x for x in fields(b, start, end) if x[0] == step[0]]
        except ValueError:
            return None
        if step[1] >= len(hits):
            return None
        _, wt, s, e = hits[step[1]]
        if depth == len(path) - 1:
            if wt == 5 and len(step) == 2:
                return s
            if wt == 2 and len(step) == 3 and s + 4 * step[2] + 4 <= e:
                return s + 4 * step[2]
            return None
        if wt != 2:
            return None
        start, end = s, e
    return None


def _params():
    """Tous les réglages connus : (clé, roue ou None, chemin, libellé FR, libellé EN, unité, décimales, pas)."""
    for key, path, fr, en, unit, dec, step in WHEEL_PARAMS:
        for w, wheel in enumerate(WHEELS):
            yield key, wheel, path(w), fr, en, unit, dec, step
    for key, path, fr, en, unit, dec, step in CAR_PARAMS:
        yield key, None, path, fr, en, unit, dec, step


def pid(key: str, wheel: str | None) -> str:
    return f"{key}.{wheel}" if wheel else key


class CarSetup:
    """Un fichier .carsetup : les octets d'origine et la place de chaque réglage connu."""

    def __init__(self, path: Path) -> None:
        self.path = Path(path)
        self.raw = self.path.read_bytes()
        self.where = {}  # id -> position
        self.values = {}  # id -> valeur
        for key, wheel, path, *_ in _params():
            at = find(self.raw, path)
            if at is not None:
                self.where[pid(key, wheel)] = at
                self.values[pid(key, wheel)] = struct.unpack_from("<f", self.raw, at)[0]
        m = re.search(rb"content\\cars\\([a-z0-9_]+)\\", self.raw)
        self.car_id = m.group(1).decode() if m else ""  # ex. ks_bmw_m4_gt3

    def ok(self) -> bool:
        return len(self.values) >= 8  # un vrai setup de voiture (pas un autre fichier)

    def get(self, key: str, wheel: str | None = None) -> float | None:
        return self.values.get(pid(key, wheel))

    def patched(self, changes: dict) -> bytes:
        """Les octets du fichier avec ces réglages changés ({id: valeur}) ; le reste ne bouge pas."""
        buf = bytearray(self.raw)
        for k, v in changes.items():
            if k not in self.where:
                raise KeyError(k)
            struct.pack_into("<f", buf, self.where[k], float(v))
        return bytes(buf)

    def write_copy(self, dest: Path, changes: dict, overwrite: bool = False) -> None:
        """Écrit une copie modifiée. Jamais par-dessus un setup du joueur : on ne remplace qu'un fichier « APEX … »
        qu'Apex a créé (overwrite=True), même celui qu'on vient de lire (ses octets sont déjà en mémoire)."""
        dest = Path(dest)
        data = self.patched(changes)
        if dest.exists():
            if not (overwrite and dest.name.startswith("APEX ")):
                raise FileExistsError(dest.name)
            tmp = dest.with_name(dest.name + ".tmp")
            tmp.write_bytes(data)
            os.replace(tmp, dest)
            return
        with open(dest, "xb") as f:  # « x » : jamais d'écrasement
            f.write(data)


def fmt(v: float | None, dec: int, unit: str = "") -> str:
    if v is None:
        return "–"
    v = round(v, dec)
    s = i18n.dec(f"{v:.{dec}f}" if dec else f"{int(round(v))}")
    return f"{s} {unit}" if unit and unit not in {"°", "%"} else s + unit


def wheel_name(w: str) -> str:
    return {"FL": L("AVG", "FL"), "FR": L("AVD", "FR"), "RL": L("ARG", "RL"), "RR": L("ARD", "RR")}[w]


def label(key: str, wheel: str | None) -> str:
    for k, _w, _p, fr, en, *_ in _params():
        if k == key:
            name = L(fr, en)
            return f"{name} {wheel_name(wheel)}" if wheel else name
    return key


def _spec(key: str):
    for k, _w, _p, _fr, _en, unit, dec, step in _params():
        if k == key:
            return unit, dec, step
    return "", 1, 1


def table(s: CarSetup) -> list[dict]:
    """Les réglages lus, pour l'affichage (un réglage par roue regroupé sur une ligne)."""
    rows = []
    for key, _path, fr, en, unit, dec, _step in WHEEL_PARAMS:
        vals = [s.get(key, w) for w in WHEELS]
        if any(v is not None for v in vals):
            rows.append({"key": key, "label": L(fr, en), "wheels": [fmt(v, dec, unit) for v in vals]})
    for key, _path, fr, en, unit, dec, _step in CAR_PARAMS:
        v = s.get(key)
        if v is not None:
            rows.append({"key": key, "label": L(fr, en), "value": fmt(v, dec, unit)})
    return rows


# ===================================================================== dossiers
def _n(t: str) -> str:
    t = unicodedata.normalize("NFD", (t or "").lower())
    return "".join(c for c in t if c.isalnum())


def root() -> Path | None:
    """Dossier « Car Setups » d'AC EVO (Parties sauvegardées\\ACE ; les premières versions écrivaient dans Documents\\ACE)."""
    home = Path(os.environ.get("USERPROFILE") or Path.home())
    for p in (home / "Saved Games" / "ACE" / "Car Setups", home / "Documents" / "ACE" / "Car Setups"):
        try:
            if p.is_dir():
                return p
        except OSError:
            pass
    return None


def base_track(track: str) -> str:
    return re.sub(r"\s*\(AC EVO\)\s*$", "", track or "").strip()


def folder(car: str, track: str, base: Path | None = None) -> Path | None:
    """Dossier des setups de cette voiture sur ce circuit (« BMW M4 GT3 Evo\\Brands Hatch » pour Brands Hatch Indy)."""
    base = base or root()
    if not base or not car:
        return None
    try:
        cars = [d for d in base.iterdir() if d.is_dir()]
    except OSError:
        return None
    cd = next((d for d in cars if _n(d.name) == _n(car)), None) or next(
        (d for d in cars if _n(d.name) and (_n(car).startswith(_n(d.name)) or _n(d.name).startswith(_n(car)))), None
    )
    if not cd:
        return None
    t = _n(base_track(track))
    best = None
    try:
        for d in cd.iterdir():
            if d.is_dir() and _n(d.name) and (t.startswith(_n(d.name)) or _n(d.name).startswith(t)):
                if best is None or len(d.name) > len(best.name):
                    best = d
    except OSError:
        return None
    return best


def setups_in(d: Path | None) -> list[str]:
    if not d:
        return []
    try:
        return sorted((f.name for f in d.glob("*.carsetup") if f.is_file()), key=lambda n: (n.startswith("APEX "), n.lower()))
    except OSError:
        return []


def apex_name(track: str, mode: str = "Course") -> str:
    """Nom du fichier APEX (un pour la qualif, un pour la course), comme dans LMU."""
    t = re.sub(r'[<>:"/\\|?*]', "", base_track(track)).strip() or "Circuit"
    return f"APEX {t} {'Qualif' if mode == 'Qualif' else 'Course'}.carsetup"


# ===================================================================== limites des réglages
# AC EVO ne donne pas les limites de chaque réglage : une valeur hors limites dans le fichier est ramenée à la limite
# par le jeu, sans rien dire. 26/12 (Laurent, BMW M4 GT3 Evo, Brands Hatch) : barre antiroulis arrière mise à 12500
# par Apex, le garage affichait toujours 15000 (curseur tout à gauche). Limites vues dans le garage (curseur au bout),
# par voiture (identifiant du fichier, ex. ks_bmw_m4_gt3), complétées par celles apprises (acevo_limites.json).
KNOWN_LIMITS = {
    "ks_bmw_m4_gt3": {
        "arb_ar": {"min": 15000},
        "taux_butee.RL": {"min": 500},
        "taux_butee.RR": {"min": 500},
        "pincement.FL": {"min": -0.15},
        "pincement.FR": {"min": -0.15},
        "couple_frein": {"max": 100},
    },
}
LIMITS_FILE = DATA / "acevo_limites.json"


def limits(car_id: str) -> dict:
    out = {k: dict(v) for k, v in KNOWN_LIMITS.get(car_id, {}).items()}
    try:
        learned = json.loads(LIMITS_FILE.read_text(encoding="utf-8")).get(car_id) or {}
        for k, v in learned.items():
            out.setdefault(k, {}).update({b: float(x) for b, x in v.items() if b in ("min", "max")})
    except Exception:
        pass
    return out


def learn_limit(car_id: str, key_id: str, value: float, side: str) -> None:
    """Note une limite vue au garage (« ce réglage n'a pas bougé ») : Apex ne la dépassera plus sur cette voiture."""
    if side not in ("min", "max") or not car_id:
        return
    try:
        d = json.loads(LIMITS_FILE.read_text(encoding="utf-8"))
    except Exception:
        d = {}
    d.setdefault(car_id, {}).setdefault(key_id, {})[side] = float(value)
    try:
        LIMITS_FILE.parent.mkdir(parents=True, exist_ok=True)
        LIMITS_FILE.write_text(json.dumps(d, ensure_ascii=False, indent=1), encoding="utf-8")
    except OSError:
        pass


# réglage conseillé à la radio (behavior._GARAGE_PARAM) -> (réglage AC EVO, sens du changement)
RADIO_PARAMS = {"arb_f": ("arb_av", -1), "arb_r": ("arb_ar", -1), "wing": ("aileron", +1)}


def at_limit(s: "CarSetup | None", param: str) -> bool:
    """Vrai si le conseil radio (« barre antiroulis arrière plus souple ») est impossible avec ce setup : déjà au bout
    pour cette voiture (26/12 : Apex conseillait la barre arrière plus souple, déjà au minimum sur la BMW M4)."""
    k = RADIO_PARAMS.get(param)
    if s is None or not k or s.get(k[0]) is None:
        return False
    return _step(s, k[0], None, k[1]) is None


# ===================================================================== conseils
def _step(s: CarSetup, key: str, wheel: str | None, clicks: float) -> float | None:
    v = s.get(key, wheel)
    if v is None:
        return None
    _unit, dec, step = _spec(key)
    new = round(v + clicks * step, max(dec, 2))
    if key in NOT_NEGATIVE and new < 0:
        return None
    lim = limits(getattr(s, "car_id", "")).get(pid(key, wheel)) or {}
    if ("min" in lim and new < lim["min"] - 1e-6) or ("max" in lim and new > lim["max"] + 1e-6):
        return None  # au bout du réglage pour cette voiture : on passe au conseil suivant
    return new


def propose(s: CarSetup, issues: list, findings: list, done: dict | None = None) -> list[dict]:
    """Changements conseillés d'après l'analyse de conduite (mêmes règles que l'atelier LMU, réglages d'AC EVO)."""
    changes: list[dict] = []
    seen = set(done or {})

    def add(key, wheel, clicks, why) -> bool:
        k = pid(key, wheel)
        if k in seen:
            return False
        new = _step(s, key, wheel, clicks)
        if new is None:
            return False
        unit, dec, _ = _spec(key)
        seen.add(k)
        changes.append(
            {
                "id": k,
                "key": key,
                "wheel": wheel,
                "label": label(key, wheel),
                "from": s.get(key, wheel),
                "to": new,
                "from_disp": fmt(s.get(key, wheel), dec, unit),
                "to_disp": fmt(new, dec, unit),
                "why": why,
            }
        )
        return True

    def add_axle(axle, key, clicks, why) -> bool:
        ws = WHEELS[:2] if axle == "F" else WHEELS[2:]
        if any(pid(key, w) in seen for w in ws) or any(_step(s, key, w, clicks) is None for w in ws):
            return False
        return all([add(key, w, clicks, why) for w in ws])

    # 1) équilibre (sous-virage, survirage, blocages, patinage), le plus fréquent d'abord
    groups = {}
    for it in issues or []:
        g = groups.setdefault((it.get("kind"), it.get("where")), {"n": 0, "why": it.get("text", ""), "fast": 0, "corners": 0})
        g["n"] += 4 if it.get("corner") == 0 else 1
        g["fast"] += 1 if it.get("fast") else 0
        g["corners"] += 1
    prio = {"blocage": 0, "survirage": 1, "sous-virage": 2, "patinage": 3, "surbraquage": 9}
    balance = 0
    for (k, w), g in sorted(groups.items(), key=lambda kv: (-kv[1]["n"], prio.get(kv[0][0], 5))):
        if balance >= MAX_BALANCE:
            break
        fast = g["fast"] * 2 > g["corners"]
        why = g["why"]
        cands = []  # (essieu ou None, clé, crans)
        if k == "blocage":
            if g["n"] <= 2:
                continue  # 1 ou 2 virages : c'est le pilotage, pas le setup
            cands = (
                [(None, "abs", +1), (None, "repartition", -1)]
                if "avant" in str(w)
                else [(None, "precharge", +1), (None, "repartition", +1)]
            )
        elif k == "patinage":
            cands = [(None, "tc", +1), (None, "precharge", +1), ("R", "ressort", -1), ("R", "butee_lente", -1)]
        elif k == "sous-virage":
            if w == "entrée":
                cands = [
                    (None, "arb_av", -1),
                    ("F", "butee_lente", -1),
                    ("R", "detente_lente", +1),
                    (None, "arb_ar", +1),
                    (None, "repartition", -1),
                ]
            elif w == "milieu":
                # virages rapides : l'aéro d'abord (moins d'aileron, ou l'arrière un peu plus haut = l'appui passe devant)
                cands = [(None, "aileron", -1), (None, "hauteur_ar", +1)] if fast else []
                cands += [(None, "arb_av", -1), ("F", "ressort", -1), (None, "arb_ar", +1), ("R", "ressort", +1)]
            else:
                cands = [
                    (None, "precharge", -1),
                    (None, "arb_av", -1),
                    ("F", "detente_lente", -1),
                    ("R", "butee_lente", +1),
                    (None, "arb_ar", +1),
                ]
        elif k == "survirage":
            if w == "entrée":
                cands = [(None, "precharge", +1), (None, "repartition", +1), ("R", "detente_lente", -1), ("F", "butee_lente", +1)]
            elif w == "milieu":
                # virages rapides : plus d'aileron, ou l'avant un peu plus haut (l'appui recule)
                cands = [(None, "aileron", +1), (None, "hauteur_av", +1)] if fast else []
                cands += [(None, "arb_ar", -1), ("R", "ressort", -1), (None, "arb_av", +1), ("F", "ressort", +1)]
            else:
                cands = [
                    (None, "tc", +1),
                    (None, "arb_ar", -1),
                    (None, "precharge", -1),
                    ("R", "butee_lente", -1),
                    ("F", "detente_lente", +1),
                ]
        for axle, key, clicks in cands:
            if add_axle(axle, key, clicks, why) if axle else add(key, None, clicks, why):
                balance += 1
                break

    # 2) pneus : températures intérieur / milieu / extérieur (constats de l'analyse, roue 0 à 3)
    for kind, i in findings or []:
        if not isinstance(i, int) or not 0 <= i < 4:
            continue
        wheel = WHEELS[i]
        if kind == "camber_less":
            add(
                "carrossage",
                wheel,
                +1,
                L("pneu plus chaud à l'intérieur : un peu moins de carrossage", "tyre hotter on the inside: a bit less camber"),
            )
        elif kind == "camber_more":
            add(
                "carrossage",
                wheel,
                -1,
                L("pneu plus chaud à l'extérieur : un peu plus de carrossage", "tyre hotter on the outside: a bit more camber"),
            )
        elif kind == "pressure_down":
            add("pression", wheel, -1, L("milieu du pneu trop chaud : moins de pression", "tyre centre too hot: less pressure"))
        elif kind == "pressure_up":
            add("pression", wheel, +1, L("bords du pneu trop chauds : plus de pression", "tyre edges too hot: more pressure"))
    return changes


# ===================================================================== atelier AC EVO
def _load() -> dict:
    try:
        d = json.loads(STATE.read_text(encoding="utf-8"))
        return d if isinstance(d, dict) else {}
    except Exception:
        return {}


def _save(d: dict) -> None:
    STATE.parent.mkdir(parents=True, exist_ok=True)
    tmp = STATE.with_name(STATE.name + ".tmp")
    tmp.write_text(json.dumps(d, ensure_ascii=False, indent=1), encoding="utf-8")
    os.replace(tmp, STATE)


def _skey(car: str, track: str) -> str:
    return f"{car}|{base_track(track)}"


def _backup(f: Path, key: str, keep: int = 20) -> None:
    """Garde la version APEX qu'on va remplacer (les 20 dernières), pour pouvoir y revenir."""
    d = BACKUPS / re.sub(r"[^A-Za-z0-9_-]+", "_", key).strip("_")
    d.mkdir(parents=True, exist_ok=True)
    old = sorted(d.glob("v*.carsetup"), key=lambda p: int(re.sub(r"\D", "", p.stem) or 0))
    n = int(re.sub(r"\D", "", old[-1].stem) or 0) + 1 if old else 1
    (d / f"v{n}.carsetup").write_bytes(f.read_bytes())
    for p in old[: max(0, len(old) + 1 - keep)]:
        p.unlink(missing_ok=True)


class Workshop:
    """L'atelier pour AC EVO : choisir le setup chargé, voir ses réglages, créer la version APEX conseillée."""

    def __init__(self, base: Path | None = None) -> None:
        self.base = base  # None : dossier d'AC EVO trouvé tout seul (les tests en donnent un autre)
        self.car = ""
        self.track = ""

    def where(self) -> Path | None:
        return folder(self.car, self.track, self.base)

    def current(self) -> str | None:
        with _lock:
            return _load().get(_skey(self.car, self.track), {}).get("current")

    def select(self, name: str) -> None:
        d = self.where()
        if not d or name not in setups_in(d):
            raise FileNotFoundError(name)
        with _lock:
            st = _load()
            st.setdefault(_skey(self.car, self.track), {})["current"] = name
            _save(st)

    def setup(self) -> CarSetup | None:
        d, cur = self.where(), self.current()
        if not d or not cur or not (d / cur).is_file():
            return None
        try:
            s = CarSetup(d / cur)
        except (OSError, ValueError):
            return None
        return s if s.ok() else None

    def state(self, issues=None, findings=None, mode: str = "Course") -> dict:
        d = self.where()
        out = {
            "ok": True,
            "game": "acevo",
            "car": self.car,
            "track": base_track(self.track),
            "files": setups_in(d),
            "current": self.current(),
            "apex_file": apex_name(self.track, mode),
            "values": [],
            "wheels": [wheel_name(w) for w in WHEELS],
            "changes": [],
            "error": None,
        }
        if not self.car or not self.track:
            out["error"] = L(
                "Va en piste avec la voiture dans AC EVO : Apex trouve alors ses setups.",
                "Get on track with the car in AC EVO: Apex then finds its setups.",
            )
            return out
        if not d:
            out["error"] = L(
                f"Aucun setup enregistré pour la {self.car} sur ce circuit. Dans le garage d'AC EVO, enregistre ton setup "
                "(par exemple « Base »), puis reviens ici.",
                f"No saved setup for the {self.car} on this track. In the AC EVO garage, save your setup (for example "
                "\"Base\"), then come back here.",
            )
            return out
        out["folder"] = str(d)
        s = self.setup()
        if s is None:
            if out["current"]:
                out["error"] = L("Ce setup ne se lit pas : choisis-en un autre.", "This setup can't be read: pick another one.")
            return out
        out["values"] = table(s)
        out["changes"] = propose(s, issues or [], findings or [])
        return out

    def create(self, ids: list[str], issues=None, findings=None, mode: str = "Course") -> dict:
        """Écrit le fichier APEX avec les changements cochés (calculés à nouveau ici : la page ne donne que leurs noms)."""
        s, d = self.setup(), self.where()
        if s is None or d is None:
            return {"ok": False, "error": L("Choisis d'abord le setup chargé dans le jeu.", "First choose the setup loaded in the game.")}
        todo = {c["id"]: c for c in propose(s, issues or [], findings or []) if c["id"] in set(ids or [])}
        if not todo:
            return {"ok": False, "error": L("Coche au moins un réglage.", "Tick at least one setting.")}
        dest = d / apex_name(self.track, mode)  # si on part déjà du fichier APEX, il est à nous : on le met à jour
        key = _skey(self.car, self.track)
        with _lock:
            mine = dest.name in _load().get(key, {}).get("mine", [])  # créé par Apex (sinon : on n'y touche pas)
        try:
            if mine and dest.is_file():
                _backup(dest, key)
            s.write_copy(dest, {k: c["to"] for k, c in todo.items()}, overwrite=mine)
        except FileExistsError:
            return {
                "ok": False,
                "error": L(
                    "Un fichier de ce nom existe et n'est pas à Apex : rien n'a été écrit.",
                    "A file with that name exists and isn't Apex's: nothing was written.",
                ),
            }
        except OSError as e:
            return {"ok": False, "error": L(f"Écriture impossible ({e}).", f"Can't write the file ({e}).")}
        with _lock:
            st = _load()
            h = st.setdefault(key, {})
            if dest.name not in h.setdefault("mine", []):
                h["mine"].append(dest.name)
            h.setdefault("created", []).append(
                {
                    "file": dest.name,
                    "from": s.path.name,
                    "changes": [c["label"] + " " + c["from_disp"] + " → " + c["to_disp"] for c in todo.values()],
                }
            )
            h["created"] = h["created"][-20:]
            h["current"] = dest.name  # le prochain conseil partira de la version APEX
            _save(st)
        return {
            "ok": True,
            "file": dest.name,
            "n": len(todo),
            "changes": [{k: c[k] for k in ("id", "label", "from", "to", "from_disp", "to_disp")} for c in todo.values()],
        }

    def limit_hit(self, key_id: str, value_from: float, value_to: float) -> dict:
        """« Le jeu ne l'a pas pris » : la valeur de départ était la limite de ce réglage sur cette voiture.
        Apex la retient (plus de proposition au-delà) et remet cette valeur dans son fichier APEX."""
        s = self.setup()
        if s is None or key_id not in s.where:
            return {"ok": False}
        learn_limit(s.car_id, key_id, value_from, "min" if value_to < value_from else "max")
        with _lock:
            mine = s.path.name in _load().get(_skey(self.car, self.track), {}).get("mine", [])
        if mine:
            try:
                s.write_copy(s.path, {key_id: value_from}, overwrite=True)
            except OSError:
                pass
        return {"ok": True}

    def share_file(self) -> Path | None:
        """Le setup à partager : la version APEX de ce circuit si elle existe, sinon le setup choisi."""
        d = self.where()
        if not d:
            return None
        cur = self.current()
        for name in ([cur] if cur else []) + setups_in(d):
            if name and (d / name).is_file():
                return d / name
        return None
