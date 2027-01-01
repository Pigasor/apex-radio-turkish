"""Variété des phrases et personnalité de l'ingénieur.

- pick(clé, variantes)   : choisit une formulation au hasard sans reprendre les dernières utilisées.
- persona(clé, pro, …)   : la formulation de la personnalité choisie (pro, chaleureux, taquin) pour les moments
                           d'humeur (place gagnée, départ, podium, damier, petite discussion).
- dress(texte, ...)      : habille un message selon la personnalité (« sobre », « radio » d'équipe = pro,
                           « chaleureux », « taquin »).
La personnalité change la façon de parler, jamais la quantité : les mêmes messages, aux mêmes moments.
Les messages urgents, les chiffres et le spotter ne changent pas : ils doivent rester courts et clairs.
"""

from __future__ import annotations

import random
from collections import deque

from i18n import L

TONES = ("sobre", "radio", "chaleureux", "taquin")
ALIASES = {"detente": "chaleureux"}  # l'ancien ton « Détendu » (avant le 24/12) est devenu « Chaleureux »
TONE = "radio"


def set_tone(tone: str) -> None:
    global TONE
    tone = ALIASES.get(tone, tone)
    TONE = tone if tone in TONES else "radio"


def persona(key: str, pro: list[tuple[str, str]], chaleureux: list | None = None, taquin: list | None = None) -> str:
    """Formulation selon la personnalité de l'ingé. Sobre et radio d'équipe : la liste « pro » (celle d'avant).
    Une personnalité sans liste reprend la liste « pro » ; une liste vide ne dit rien ("")."""
    opts = {"chaleureux": chaleureux, "taquin": taquin}.get(TONE)
    if opts is None:
        opts, tag = pro, "pro"
    else:
        tag = TONE
    return pick(f"{key}:{tag}", opts) if opts else ""


DRIVER = ""  # prénom du pilote (Réglages → Ingénieur) : l'ingénieur l'appelle parfois par son prénom
_name_t = 0.0


def set_driver(name: str) -> None:
    global DRIVER
    DRIVER = (name or "").strip()[:24]


def with_name(text: str, answer: bool = False) -> str:
    """« Laurent, 2 places de plus… » : de temps en temps, pas plus d'une fois toutes les 4 minutes."""
    global _name_t
    import time as _t

    if not DRIVER or not text or TONE == "sobre":
        return text
    now = _t.monotonic()
    if now - _name_t < 240 or random.random() > (0.3 if answer else 0.15):
        return text
    _name_t = now
    t = text.strip()
    first = t.split(" ", 1)[0]
    keep = len(first) > 1 and (first[1].isupper() or first[1].isdigit() or first[0].isdigit())  # « P3 », « GT3 », « 2 places »
    return f"{DRIVER}, {t if keep else t[:1].lower() + t[1:]}"


# ------------------------------------------------------------------ variantes
_HIST: dict[str, deque] = {}


def pick(key: str, opts: list[tuple[str, str]]) -> str:
    """opts = [(fr, en), ...]. Évite de redire la ou les 2 dernières formulations de cette clé."""
    if not opts:
        return ""
    hist = _HIST.setdefault(key, deque(maxlen=max(1, min(2, len(opts) // 2))))
    free = [i for i in range(len(opts)) if i not in hist] or list(range(len(opts)))
    i = random.choice(free)
    if len(opts) > 1:
        hist.append(i)
    fr, en = opts[i]
    return L(fr, en)


# ------------------------------------------------------------------ habillage
# Toujours terminés par un point : la phrase qui suit garde sa majuscule.
_OPEN = {
    "radio": {
        "info": [
            ("Info radio.", "Radio check."),
            ("Écoute bien.", "Listen up."),
            ("OK, info.", "OK, info."),
            ("Du stand.", "From the pit wall."),
            ("Petite info.", "Quick one."),
            ("Pour info.", "Heads up."),
        ],
        "answer": [
            ("Reçu.", "Copy."),
            ("Bien reçu.", "Copy that."),
            ("OK, je regarde.", "OK, checking."),
            ("Copie.", "Copied."),
            ("Je vérifie.", "Stand by."),
            ("Reçu, cinq sur cinq.", "Loud and clear."),
        ],
    },
    "chaleureux": {  # (l'ancien « Détendu »)
        "info": [
            ("Alors.", "Right then."),
            ("Hé, petite info.", "Hey, quick one."),
            ("Dis donc.", "Hey."),
            ("Bon.", "So."),
            ("Tiens, au fait.", "Oh, by the way."),
        ],
        "answer": [
            ("Alors, voyons.", "Let's see."),
            ("Ah, bonne question.", "Good question."),
            ("OK.", "OK."),
            ("Attends, je regarde.", "Hang on, checking."),
            ("Pas de souci.", "No worries."),
        ],
    },
    "taquin": {
        "info": [
            ("Devine quoi.", "Guess what."),
            ("Petite info, gratuite.", "Free info, on the house."),
            ("Tu vas aimer ça.", "You'll like this one."),
            ("Info du stand, tout chaud.", "Hot from the pit wall."),
        ],
        "answer": [
            ("Pour toi, tout ce que tu veux.", "For you, anything."),
            ("Je savais que tu allais demander.", "I knew you'd ask."),
            ("Question facile.", "Easy one."),
            ("Je sors ma calculette.", "Getting my calculator out."),
        ],
    },
}
_CLOSE = {  # (11/12 : « On reste concentrés », « On continue comme ça », « Bien reçu ? » retirés : du remplissage)
    "radio": [
        ("À toi.", "Over."),
        ("Je surveille.", "I'm watching it."),
    ],
    "chaleureux": [
        ("Tranquille.", "Easy."),
        ("On gère.", "We've got this."),
        ("Pas de stress.", "No stress."),
        ("Tu assures.", "You're doing great."),
    ],
    "taquin": [
        ("Ne me remercie pas.", "Don't thank me."),
        ("C'était offert.", "That one was free."),
        ("Je reste dans le coin.", "I'll be around."),
        ("Bon, je te laisse conduire.", "Right, I'll let you drive."),
    ],
}
# chances d'ajouter une ouverture / une fin, selon le ton
# (08/12 : « Petite info », « Écoute bien », « À toi »… devant presque chaque phrase sur un stream : trop. Rares maintenant)
_RATE = {"radio": (0.1, 0.04), "chaleureux": (0.12, 0.05), "taquin": (0.12, 0.05)}

# réponses qui accusent déjà réception : on n'en rajoute pas
_ALREADY = (
    "c'est noté",
    "ok",
    "reçu",
    "bien reçu",
    "compris",
    "je n'ai",
    "je t'entends",
    "radio",
    "mode silence",
    "spotter",
    "box",
    "noted",
    "copy",
    "got it",
    "understood",
    "i didn't",
    "i hear",
)


def dress(text: str, answer: bool = False, urgent: bool = False) -> str:
    """Ajoute parfois une ouverture (« Reçu. », « Info radio. ») et une fin (« À toi. ») selon le ton."""
    try:
        import cornernames

        text = cornernames.rename(text)  # « virage 3 » → « le Raidillon » sur les circuits où il a un nom
    except Exception:
        pass
    if TONE == "sobre" or urgent or not text:
        return text
    named = with_name(text, answer)
    if named != text:
        return named
    low = text.strip().lower()
    if len(low.split()) < 4 or low.startswith(_ALREADY) or "!" in text:
        return text
    p_open, p_close = _RATE[TONE]
    if answer:
        p_open, p_close = p_open + 0.15, p_close * 0.5
    out = text.strip()
    if random.random() < p_open:
        out = pick(f"open:{TONE}:{'answer' if answer else 'info'}", _OPEN[TONE]["answer" if answer else "info"]) + " " + out
    if random.random() < p_close and out.endswith(".") and not any(w in low for w in ("concentr", "continu", "surveill", "à toi")):
        out = out + " " + pick(f"close:{TONE}", _CLOSE[TONE])
    return out
