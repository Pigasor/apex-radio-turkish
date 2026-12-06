"""
Réglages que le pilote dit déjà au bout (« le carrossage avant est déjà au minimum ») : retenus par voiture,
pour qu'Apex arrête de les proposer (à la radio, dans le débrief et dans l'atelier setup).
Retour d'un pilote, Corvette GT3, 01/12/2026 : Apex répétait « un peu moins de carrossage » alors qu'il était au minimum.
"""

from __future__ import annotations

import json
import re

from paths import DATA

FILE = DATA / "limites_pilote.json"

# mot(s) dit(s) par le pilote -> réglage. « avant / arrière » précisé ensuite.
PARAMS = {
    "camber": r"carrossage|carossage|camber",
    "arb": r"barre|anti ?roulis|antiroulis|anti ?sway|arb",
    "wing": r"aileron|wing",
    "press": r"pression|pressure",
    "tc": r"anti ?patinage|controle de traction|traction control|\btc\b",
    "bias": r"repartition|brake bias",
}
NAMES = {
    "camber": ("le carrossage", "camber"),
    "arb": ("la barre antiroulis", "the anti-roll bar"),
    "wing": ("l'aileron", "the wing"),
    "press": ("la pression", "the pressure"),
    "tc": ("le contrôle de traction", "traction control"),
    "bias": ("la répartition de freinage", "brake bias"),
}


# réglage de l'atelier (section, clé) -> paramètre pilote
def from_setup(section: str, key: str) -> str | None:
    k = key.lower()
    s = section.upper()
    end = "f" if s.startswith("FRONT") or k.startswith("front") else "r" if s.startswith("REAR") or k.startswith("rear") else ""
    if "camber" in k:
        return "camber_" + (end or "f")
    if "antisway" in k:
        return "arb_" + (end or "f")
    if "wing" in k:
        return "wing"
    if "pressure" in k:
        return "press_" + (end or "f")
    return None


def _load() -> dict:
    try:
        return json.loads(FILE.read_text(encoding="utf-8"))
    except Exception:
        return {}


def _car(vehicle: str) -> str:
    return re.sub(r"\s+", " ", (vehicle or "?").strip())[:80]


def parse(t: str, last_param: str | None = None) -> tuple[str, str] | None:
    """« carrossage avant déjà au minimum » -> ("camber_f", "min"). t : texte normalisé (minuscules, sans accents)."""
    side = None
    if re.search(r"\b(mini|minimum|min|au plus bas|plus souple possible)\b", t):
        side = "min"
    elif re.search(r"\b(maxi|maximum|max|au plus haut|a fond|plus dur possible)\b", t):
        side = "max"
    elif re.search(r"\b(en butee|au bout|deja au bout|peux pas (aller )?plus)\b", t):
        side = "bout"
    if not side:
        return None
    param = None
    for p, pat in PARAMS.items():
        if re.search(pat, t):
            param = p
            break
    if param is None:
        if not last_param:
            return None
        return last_param, side  # « je suis déjà au mini » juste après un conseil : c'est ce réglage-là
    if param in ("camber", "arb", "press"):
        end = "r" if re.search(r"\b(arriere|ar|rear)\b", t) else "f" if re.search(r"\b(avant|av|front)\b", t) else None
        if end is None and last_param and last_param.startswith(param):
            end = last_param[-1]
        param = f"{param}_{end or 'f'}"
    return param, side


def remember(vehicle: str, param: str, side: str) -> None:
    d = _load()
    d.setdefault(_car(vehicle), {})[param] = side
    try:
        FILE.parent.mkdir(parents=True, exist_ok=True)
        FILE.write_text(json.dumps(d, ensure_ascii=False, indent=1), encoding="utf-8")
    except Exception:
        pass


def blocked(vehicle: str, param: str) -> str | None:
    """« min », « max » ou « bout » si le pilote a dit que ce réglage était au bout sur cette voiture."""
    return _load().get(_car(vehicle), {}).get(param)


def say_name(param: str, fr: bool = True) -> str:
    base, _, end = param.partition("_")
    n = NAMES.get(base, (base, base))[0 if fr else 1]
    if end:
        n += (" avant" if end == "f" else " arrière") if fr else (" front" if end == "f" else " rear")
    return n
