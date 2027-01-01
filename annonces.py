"""
Ce que l'ingénieur annonce de lui-même (réglages → Annonces de l'ingé).

Le pilote coche ce qu'il veut entendre, séance par séance. Il peut toujours poser la question :
ces réglages ne coupent que les annonces spontanées, jamais les réponses.
"""

from __future__ import annotations

SESSIONS = ("essais", "qualif", "course")

DEFAULT = {
    # chrono du tour et gain / perte par secteur (record perso, voiture devant)
    "chrono": {"essais": True, "qualif": True, "course": False},
    # écarts avec devant / derrière en course : "chaque" tour, "normal" (de temps en temps), "demande" (jamais tout seul)
    "ecarts": "normal",
    "jaunes": True,  # drapeaux jaunes devant toi
    "jaunes_leves": False,  # « drapeaux jaunes levés » : coupé par défaut (info en trop selon les joueurs, 28/11)
    "trafic": True,  # « GT3 plus lente devant, tu es dans ses roues dans 20 s » (multiclasse)
    "bip": True,  # petit bip quand on appuie sur le bouton radio
    # spotter : « voix » (« à gauche ! ») ou « bips » (bips dans l'oreille du côté de la voiture), 17/12
    "spotter_son": "voix",
}

CFG: dict = {}


def load(saved: dict | None) -> dict:
    """Fusionne le réglage enregistré avec les valeurs par défaut (nouvelles cases = valeur par défaut)."""
    out = {k: (dict(v) if isinstance(v, dict) else v) for k, v in DEFAULT.items()}
    for k, v in (saved or {}).items():
        if k not in out:
            continue
        if isinstance(out[k], dict) and isinstance(v, dict):
            out[k].update({s: bool(x) for s, x in v.items() if s in SESSIONS})
        elif k == "ecarts" and v in ("chaque", "normal", "demande"):
            out[k] = v
        elif k == "spotter_son" and v in {"voix", "bips"}:
            out[k] = v
        elif isinstance(out[k], bool):
            out[k] = bool(v)
    # drapeaux jaunes : plus d'option depuis le 10/12. Apex n'annonce que le danger réel (voiture arrêtée devant toi),
    # ça doit toujours passer ; « jaunes levés » ne sert plus à rien
    out["jaunes"], out["jaunes_leves"] = True, False
    CFG.clear()
    CFG.update(out)
    return out


def _sess(session: str) -> str:
    return session if session in SESSIONS else "essais"  # warm-up et séances inconnues = essais


def chrono(session: str) -> bool:
    return bool((CFG.get("chrono") or DEFAULT["chrono"]).get(_sess(session), True))


def get(key: str, default=None):
    return CFG.get(key, DEFAULT.get(key) if default is None else default)


load(None)
