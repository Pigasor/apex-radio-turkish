"""
Tuto d'Apex (« mode découverte ») : en 5 minutes, l'ingé présente ses 20 fonctions, une par une.

22/12, demandé par Laurent après un premier essai :
- au lancement d'Apex, une fenêtre demande « tu veux faire le tuto ? » (plus tard : il est dans les Réglages) ;
- le tuto demande d'aller dans un week-end de course et de lancer une course de 5 minutes ;
- pendant le tuto, l'ingé ne parle QUE du tuto (le reste de la radio se tait, sauf le spotter et l'urgent) ;
- le tableau de bord montre l'étape en cours (« Étape 9 / 20 ») et ce qu'il faut faire.

Étapes du garage, puis en piste, puis de retour au garage après la course : le setup d'abord (23/12 au soir,
Laurent : « vu qu'on vient de finir la course, ça serait logique de passer par le setup avant »), puis les pages.
Une étape « à essayer » attend que le pilote dise la phrase (30 s au plus), puis on passe à la suivante.
Une fonction déjà utilisée (question posée, page ouverte) saute son étape.
Le pilote garde la main : « lance / arrête / reprends / recommence le tuto ».

L'état est gardé dans Documents\\Apex Radio\\decouverte.json.
"""

from __future__ import annotations

import json
import re
import time
import unicodedata
from pathlib import Path

import i18n
from i18n import L

TRY_WINDOW = (
    30.0  # s pour essayer la phrase proposée ; sans réussite, l'ingé redit la consigne (on ne passe pas tant que ce n'est pas fait)
)
TRY_WINDOW_TRACK = 20.0  # s, en piste : la consigne revient plus vite (23/12, 2e essai : la course finissait avant le tuto)
RETRY_SOON = 4.0  # s : après un essai raté, la consigne revient vite
DO_STEPS = (21, 15, 16, 17, 18, 19)  # à faire sur le tableau de bord (pas à dire)
GAP = 8.0  # s de silence entre deux étapes, au garage
# en piste : 14 s entre les étapes, c'était trop lent (23/12, 2e essai : la course de 5 minutes s'est finie avant le tuto,
# « on peut aller un peu plus vite dans les explications pendant la course »)
GAP_TRACK = 5.0
GAP_AFTER_TRY = 3.0  # s après la réponse quand le pilote a bien essayé
GAP_AFTER_TRY_TRACK = 1.5  # idem en piste
WARMUP_GREEN = 10.0  # s après le départ de la course : pas de tuto pendant le premier freinage
# ordre du tuto (23/12) : réglages juste après la présentation, plus de questions en piste ; après la course, le setup
# tout de suite (atelier, puis « qu'est-ce que tu changerais au setup »), puis débrief, comparer, relais, overlays
GARAGE = [1, 21, 2, 22, 3, 32, 4]
# 24/12 (Laurent) : l'arrêt (14, 30, 33, 31) juste après les pneus. À la fin, la séance de 5 minutes était déjà finie,
# et après le damier le menu des stands ne bouge plus : « annule le changement de pneus » ne changeait rien.
TRACK = [5, 6, 14, 30, 33, 31, 23, 7, 24, 8, 9, 25, 10, 11, 12, 13, 28, 26, 27]  # 30, 33, 31 : LMU seulement
AFTER = [17, 29, 15, 16, 19, 18, 34, 20]  # 34 : le site Apex Radio (24/12), sautée si Apex y est déjà relié
ORDER = GARAGE + TRACK + AFTER
TOTAL = len(ORDER)
PRAISE = [
    ("Parfait, c'est ça ! ", "Perfect, that's it! "),
    ("Nickel ! ", "Spot on! "),
    ("Exactement. ", "Exactly. "),
    ("Voilà, c'est ça. ", "There you go. "),
]


def _norm(t: str) -> str:
    t = unicodedata.normalize("NFD", (t or "").lower().replace("’", "'"))
    return "".join(c for c in t if unicodedata.category(c) != "Mn")


# langues du tuto : les phrases à dire sont reconnues (turc : par ses tournures, traductions/tr.json)
TUTO_LANGS = ("fr", "en", "tr")

# ce que le pilote dit qui « coche » une étape (même s'il ne l'a jamais entendue : pas de redite)
INTENTS = {
    1: r"radio check|radio chec|r2 ?tech|radio tech|tu m'entends|m'entends tu|can you hear|hear me",
    # 23/12 au soir : au garage, la météo n'était pas encore là (« elle ne peut pas nous la donner ») -> le briefing
    2: r"briefing|\bbriefe?\b|meteo|pluie|pleuv|weather|\brain\b",
    3: r"^\W*silence\b|tais.?toi|^\W*quiet\b",
    # 23/12 : « reparle » compris « Répare-le » par la reconnaissance
    32: r"repar(le|lent|ler)|^\W*repare?s?[\s-]?les?\W*$|parle a nouveau|reveille|talk again|wake up",
    5: r"essence|carburant|\bfuel\b|\bconso",
    6: r"pneu|\btyre|\btire",
    8: r"perds? du temps|ou je perds|secteur|losing time|where am i (slow|losing)|sector",
    10: r"perds? l'avant|perds? l'arriere|sous.?vir|survir|losing the (front|rear)|understeer|oversteer|stable|equilibr|pas de souci|aucun souci|tout va bien",
    11: r"le point|fais.?moi le point|\bupdate\b|summary|how are we",
    13: r"ecart|\bgap",
    23: r"position|\bplace\b|classement|where am i\b|what p\b",
    24: r"chrono|dernier tour|meilleur tour|temps au tour|lap time|last lap|best lap",
    25: r"\bfreins?\b|\bbrakes?\b",
    26: r"degat|dommage|etat de (la|ma) voiture|damage",
    27: r"\brepete|\bredis\b|say again|repeat",
    28: r"va.{0,12}pleuvoir|prevision|forecast|going to rain",
    29: r"chang\w* (au|sur le|dans le) (setup|reglage)|conseil.{0,10}(setup|reglage)|setup advice|change (on|in) the setup",
    # 27/12 (journal d'un joueur anglophone) : « Change the wet tire » ne cochait pas l'étape
    30: r"(deux|2|quatre|4) (pneus? )?(avant|arriere)|garde (les )?pneus|pneus? (pluie|mouille)|change.{0,20}pneu"
    r"|(two|2|four|4) fronts?|keep (the )?(tyres|tires)|wets?\b.{0,8}(tyres?|tires?)|change.{0,20}(tyre|tire)",
    31: r"repar|carrosserie|pas d'?essence|sans (ravitaill|essence)|no fuel|repair",
    33: r"^\W*(bon |non |euh |ok )?(annul\w*|a nul|laisse tomber|on oublie|oublie|cancel|forget it|never ?mind|scrap that)\b",
    14: r"prepare.*(arret|stand|plein)|quand.*rentre|a quel tour.*(arret|stand)|when (do|should) i (pit|box)|prepare the (pit|stop)"
    # 27/12 : « Set the pit menu », « pit stop », « Set a pit stop » ne cochaient pas l'étape
    r"|\bset (the |a |my )?pit|pit (stop|menu|main)|menu (des )?stands?|regle.{0,12}(arret|stands?)",
}


def _site_linked() -> bool:
    """Apex déjà relié au site Apex Radio (⚙️ Réglages) : l'étape 34 n'a plus rien à apprendre au pilote."""
    try:
        import siteapex

        return siteapex.linked()
    except Exception:
        return False


# étape : (moment, texte, essai à faire ?)
STEPS = {
    1: (
        "garage",
        lambda: L(
            "Salut, je suis ton ingénieur de course. Pour me parler, appuie sur ton bouton radio, parle, puis relâche. Essaie : dis « radio check ».",
            "Hi, I'm your race engineer. To talk to me, press your radio button, speak, then let go. Try it: say \"radio check\".",
        ),
        True,
    ),
    2: (
        "garage",
        lambda: L(
            "Tu peux me demander plein de choses. Avant une course, essaie : « fais-moi le briefing ».",
            "You can ask me lots of things. Before a race, try: \"give me the briefing\".",
        ),
        True,
    ),
    3: (
        "garage",
        lambda: L(
            "Si je parle trop, tu peux me faire taire. Essaie : dis « silence ».",
            'If I talk too much, you can make me quiet. Try it: say "quiet".',
        ),
        True,
    ),
    4: (
        "garage",
        lambda: L(
            "Mon tableau de bord est aussi sur ton téléphone : l'adresse est dans la fenêtre d'Apex.",
            "My dashboard is on your phone too: the address is in the Apex window.",
        ),
        False,
    ),
    5: (
        "essais",
        lambda: L(
            "Demande-moi ton essence quand tu veux. Essaie : « combien d'essence ».",
            'Ask me about your fuel any time. Try: "how much fuel".',
        ),
        True,
    ),
    6: (
        "essais",
        lambda: L(
            "Pour tes pneus, demande-moi « comment sont mes pneus ».",
            'For your tyres, ask me "how are my tyres".',
        ),
        True,
    ),
    7: (
        "essais",
        lambda: L(
            "Quand une voiture est à côté de toi, mon spotter te prévient. Tu préfères des bips ? Réglages, Annonces.",
            "When a car is alongside, my spotter tells you. Prefer beeps? Settings, Calls.",
        ),
        False,
    ),
    8: (
        "essais",
        lambda: L(
            "Je compare chaque tour à ton meilleur. Demande-moi « où je perds du temps ».",
            'I compare every lap to your best. Ask me "where am I losing time".',
        ),
        True,
    ),
    9: (
        "essais",
        lambda: L(
            "En essais, je te donne des conseils de pilotage. En course, je me tais.",
            "In practice I give you driving tips. In the race, I keep quiet.",
        ),
        False,
    ),
    10: (
        "essais",
        lambda: L(
            "Un souci avec la voiture ? Dis « je perds l'avant » ou « je perds l'arrière » : je te dis si c'est le pilotage ou le réglage.",
            'Trouble with the car? Say "I\'m losing the front" or "I\'m losing the rear": I\'ll tell you if it\'s driving or setup.',
        ),
        True,
    ),
    11: (
        "essais",
        lambda: L("Pour tout savoir d'un coup, dis « fais-moi le point ».", 'To hear everything at once, say "give me an update".'),
        True,
    ),
    12: (
        "course",
        lambda: L(
            "En course, je ne dis que l'essentiel, comme un vrai ingénieur.",
            "In the race, I only say what matters, like a real engineer.",
        ),
        False,
    ),
    13: (
        "course",
        lambda: L("Pour les écarts, dis « l'écart devant » ou « l'écart derrière ».", 'For gaps, say "gap ahead" or "gap behind".'),
        True,
    ),
    14: ("course", lambda: L("", ""), True),  # texte selon le jeu, voir _text
    15: (
        "apres",
        lambda: L(
            "Après chaque séance, je fais ton débrief : chronos, essence et pneus. Ouvre la page Débrief du tableau de bord.",
            "After each session, I do your debrief: lap times, fuel and tyres. Open the Debrief page on the dashboard.",
        ),
        True,
    ),
    16: (
        "apres",
        lambda: L(
            "Tu peux comparer tes tours, et te comparer à un autre pilote en important son tour. Ouvre la page Comparer.",
            "You can compare your laps, and compare yourself with another driver by importing their lap. Open the Compare page.",
        ),
        True,
    ),
    17: (
        "apres",
        lambda: L(
            "J'ai des conseils de réglage pour toi : page Atelier setup. Je ne touche jamais à tes setups.",
            "I have setup tips for you: Setup workshop page. I never touch your setups.",
        ),
        False,
    ),
    18: (
        "apres",
        lambda: L(
            "Je peux afficher des infos par-dessus le jeu, et dans OBS. Va dans les Réglages, Overlays, et active-en un.",
            "I can show info on top of the game, and in OBS. Go to Settings, Overlays, and turn one on.",
        ),
        True,
    ),
    19: (
        "apres",
        lambda: L(
            "Pour une endurance à plusieurs, je prépare vos relais. Ouvre la page Relais.",
            "For a team endurance race, I plan your stints. Open the Stints page.",
        ),
        True,
    ),
    34: (
        "apres",
        lambda: L(
            "Encore une chose : sur le site Apex Radio, tes chronos peuvent aller au classement et tu peux partager tes setups. "
            "Dans les Réglages, partie Site Apex Radio, clique sur « Relier mon compte ».",
            "One more thing: on the Apex Radio website, your lap times can go on the leaderboard and you can share your setups. "
            'In Settings, Apex Radio website section, click "Link my account".',
        ),
        False,  # dite une fois, sans insister : la liaison demande un compte Discord
    ),
    20: (
        "apres",
        lambda: L(
            "Tu as fait le tour de ce que je sais faire. Une idée pour m'améliorer ? Viens sur le Discord. Et si tu veux soutenir Apex, il y a Patreon et Ko-fi.",
            "You've seen everything I can do. An idea to make me better? Come to the Discord. And if you want to support Apex, there's Patreon and Ko-fi.",
        ),
        False,
    ),
    21: (
        "garage",
        lambda: L(
            "Avant de partir, ouvre les Réglages d'Apex, la roue dentée : tu peux y changer ma voix, mon volume, l'effet radio et ton bouton radio.",
            "Before you go, open Apex's Settings, the cog: there you can change my voice, my volume, the radio effect and your radio button.",
        ),
        True,
    ),
    22: (
        "garage",
        lambda: L(
            "Dans les Réglages, tu choisis aussi comment je parle, discret, normal ou motivant, et des bips pour le spotter.",
            "In Settings you also choose how I talk, quiet, normal or motivating, and beeps for the spotter.",
        ),
        False,
    ),
    32: (
        "garage",
        lambda: L("Et pour me réveiller, dis « reparle ».", 'And to wake me up, say "talk again".'),
        True,
    ),
    23: ("course", lambda: L("Pour ta place, dis « quelle position ».", 'For your place, say "what position".'), True),
    24: ("course", lambda: L("Pour tes chronos, dis « mon dernier tour ».", 'For your lap times, say "my last lap".'), True),
    25: ("course", lambda: L("Pour tes freins, dis « température des freins ».", 'For your brakes, say "brake temperature".'), True),
    26: (
        "course",
        lambda: L(
            "Après un contact, dis « état de la voiture » : je te dis les dégâts.",
            'After contact, say "car damage": I\'ll tell you the damage.',
        ),
        True,
    ),
    27: ("course", lambda: L("Tu as raté une phrase ? Dis « répète ».", 'Missed something? Say "repeat".'), True),
    28: (
        "course",
        lambda: L("Pour la météo à venir, dis « est-ce qu'il va pleuvoir ».", 'For the forecast, say "is it going to rain".'),
        True,
    ),
    30: (
        "course",
        lambda: L(
            "Pour l'arrêt, tu peux tout me demander : « change seulement les deux avant », « garde les pneus », ou « mets les pneus pluie ».",
            'For the stop, you can ask me anything: "change only the two fronts", "keep the tyres", or "fit the wet tyres".',
        ),
        True,
    ),
    31: (
        "course",
        lambda: L(
            "Pareil pour les réparations et l'essence : « répare la carrosserie », ou « pas d'essence au prochain arrêt ». Je règle le menu des stands tout seul.",
            'Same for repairs and fuel: "fix the bodywork", or "no fuel at the next stop". I set the pit menu myself.',
        ),
        True,
    ),
    33: (
        "course",
        lambda: L(
            "Tu as changé d'avis ? J'annule aussi. Essaie : « annule le changement de pneus ».",
            'Changed your mind? I can cancel too. Try: "cancel the tyre change".',
        ),
        True,
    ),
    29: (
        "apres",
        lambda: L(
            "Demande-moi aussi « qu'est-ce que tu changerais au setup » : je te dis quoi régler d'après tes tours.",
            'Ask me too "what would you change on the setup": I\'ll tell you what to adjust from your laps.',
        ),
        True,
    ),
}

PAGES = {"reglages": 21, "tel": 4, "debrief": 15, "compare": 16, "atelier": 17, "overlay": 18, "relais": 19}


def _text(n: int, game: str = "lmu") -> str:
    if n == 17:
        if game == "lmu":
            return L(
                "Maintenant, le setup : ouvre la page Atelier setup du tableau de bord. D'après tes tours, je te prépare deux "
                "setups, un pour la qualif et un pour la course, à charger dans le garage. Je ne touche jamais à tes setups à toi.",
                "Now, the setup: open the Setup workshop page on the dashboard. From your laps, I prepare two setups, one for "
                "qualifying and one for the race, to load in the garage. I never touch your own setups.",
            )
        return L(
            "Maintenant, le setup : sur ce jeu, je te conseille à la radio. Les fichiers de setup tout prêts, c'est pour l'instant sur Le Mans Ultimate.",
            "Now, the setup: in this game, I give you advice on the radio. Ready-made setup files are only for Le Mans Ultimate for now.",
        )
    if n == 14:
        if game == "lmu":
            return L(
                "Pour ton arrêt, dis « prépare-moi l'arrêt » : je règle le menu des stands.",
                'For your stop, say "prepare the pit stop": I\'ll set the pit menu.',
            )
        return L("Pour savoir quand rentrer, dis « quand est-ce que je rentre ».", 'To know when to pit, say "when do I pit".')
    return STEPS[n][1]()


def _go_race() -> str:
    """23/12 : dit à la fin du garage, plus dans l'accueil (lancé tout de suite, la course arrivait trop tôt)."""
    return L(
        "Maintenant, lance un week-end de course avec une course de 5 minutes, et prends la piste.",
        "Now start a race weekend with a 5-minute race, and go on track.",
    )


class Decouverte:
    def __init__(self, path: Path | None = None, new_install: bool = False) -> None:
        if path is None:
            from paths import DATA

            path = DATA / "decouverte.json"
        self.path = Path(path)
        st = {}
        try:
            st = json.loads(self.path.read_text(encoding="utf-8"))
        except Exception:
            pass
        self.on = bool(st.get("on", False))  # tuto en cours
        self.done: set[int] = set(st.get("done", []))  # fonctions essayées ou présentées
        self.shown: set[int] = set(st.get("shown", []))  # étapes déjà dites
        # « todo » : la fenêtre « tu veux faire le tuto ? » s'ouvre au lancement ; « done » : il a répondu
        self.offer = st.get("offer", "todo")
        # étape dite, en attente d'essai : gardée si Apex redémarre (sinon on la sautait), redite tout de suite
        cur = st.get("cur")
        self.cur: int | None = cur if self.on and cur in STEPS else None
        self.cur_t = -1e9
        self.last_t = -1e9  # dernière phrase du tuto
        self.intro = False  # phrase d'accueil à dire
        self._green = None
        self._force = False  # « étape suivante » sans étape en attente : la suivante vient tout de suite, où qu'on soit
        self._here_said = False  # « on termine les dernières étapes ici » (étapes de piste finies au garage) : dit une fois
        self._late = False  # étapes de piste faites après la course (pour l'indice du tableau de bord)
        self._start_t = -1e9  # dernier lancement (pour ne pas redire l'accueil)
        self._praise = 0
        self._lead = ""
        self.wake = False
        self.last_n: int | None = None
        self.tries = 0
        self._wrong = False
        self.spot_seen = self.tip_seen = False  # (gardés pour app.py)
        if not st:
            self.save()

    # ------------------------------------------------------------ état
    def save(self) -> None:
        try:
            self.path.parent.mkdir(parents=True, exist_ok=True)
            data = {"on": self.on, "done": sorted(self.done), "shown": sorted(self.shown), "offer": self.offer, "cur": self.cur}
            self.path.write_text(json.dumps(data), encoding="utf-8")
        except Exception:
            pass

    def _passed(self, n: int) -> bool:
        return n in self.done or n in self.shown

    def _skip(self, n: int, game: str) -> bool:
        # le texte change selon le jeu (_text) ; seuls les ordres pour le menu des stands sont propres à LMU
        return (n in (30, 31, 33) and game != "lmu") or (n == 34 and _site_linked())

    def _is_try(self, n: int, game: str) -> bool:
        if n == 17:
            return game == "lmu"  # la page Atelier setup n'existe que pour LMU
        return STEPS[n][2]

    @staticmethod
    def _window(n: int | None) -> float:
        return TRY_WINDOW_TRACK if n in TRACK else TRY_WINDOW

    def _order(self, game: str = "lmu") -> list[int]:
        return [n for n in ORDER if not self._skip(n, game)]

    def _next_n(self, game: str = "lmu") -> int | None:
        # 23/12 : le tuto présente toutes ses étapes, même une fonction déjà utilisée (l'atelier setup n'était jamais présenté)
        for n in ORDER:
            if n not in self.shown and not self._skip(n, game):
                return n
        return None

    def muting(self, game: str = "lmu") -> bool:
        """Le reste de la radio se tait pendant le tuto, sauf une fois les étapes de piste finies (fin de course normale)."""
        if not self.on:
            return False
        n = self._next_n(game)
        return n is not None and n not in AFTER

    def _hint(self, game: str = "lmu") -> str:
        if self.cur in DO_STEPS:
            return L("À toi : fais-le sur le tableau de bord.", "Your turn: do it on the dashboard.")
        if self.cur is not None:
            return L("À toi : appuie sur ton bouton radio et dis la phrase.", "Your turn: press your radio button and say the phrase.")
        n = self._next_n(game)
        if n is None:
            return ""
        if n in GARAGE:
            return L("Au garage, écoute l'ingé.", "In the garage, listen to the engineer.")
        if n in TRACK:
            if getattr(self, "_late", False):
                return L("Écoute l'ingé : on termine les dernières étapes ici.", "Listen to the engineer: we finish the last steps here.")
            return L(
                "Lance un week-end de course avec une course de 5 minutes, et prends la piste.",
                "Start a race weekend with a 5-minute race, and go on track.",
            )
        return L("Finis la course, puis reviens au garage.", "Finish the race, then go back to the garage.")

    def info(self, game: str = "lmu") -> dict:
        """Pour la fenêtre du lancement et la carte « Tuto » du tableau de bord."""
        steps = []
        order = self._order(game)
        for n in order:
            st = "cur" if n == self.cur else "done" if n in self.done else "seen" if n in self.shown else "todo"
            steps.append({"n": n, "state": st, "text": _text(n, game)})
        nxt = self.cur or self._next_n(game)
        shown_n = self.cur or getattr(self, "last_n", None)
        passed = sum(1 for n in order if n in self.shown)
        return {
            "on": self.on,
            "ask": self.offer == "todo" and i18n.LANG in TUTO_LANGS,
            "step": (order.index(nxt) + 1) if nxt else len(order),
            "passed": passed,
            "done": len(self.done),
            "total": len(order),
            "text": _text(shown_n, game) if shown_n else "",
            "available": i18n.LANG in TUTO_LANGS,  # les phrases à dire sont reconnues dans ces langues
            "hint": self._hint(game) if self.on else "",
            "steps": steps,
        }

    def _check(self, n: int) -> None:
        if n not in self.done:
            self.done.add(n)
            self.save()

    # ------------------------------------------------------------ commandes
    def start(self, reset: bool = False, now: float | None = None) -> None:
        """Lance le tuto (fenêtre du lancement, bouton des Réglages, « lance le tuto »)."""
        now = time.monotonic() if now is None else now
        if self.on and now - self._start_t < 15 and not (reset and self.shown):
            return  # 23/12 : deux demandes à la suite (double clic…) : l'accueil était dit deux fois
        self._start_t = now
        if reset or self._next_n() is None:
            self.done, self.shown = set(), set()
        self.on, self.offer, self.intro, self.cur = True, "done", True, None
        self._force = self._here_said = False
        self.last_t = now - GAP
        self.save()

    def later(self) -> None:
        """« Plus tard » dans la fenêtre du lancement : le tuto attend dans les Réglages."""
        self.offer = "done"
        self.save()

    def skip(self, now: float | None = None) -> None:
        """« Étape suivante » : le pilote n'y arrive pas, on passe quand même."""
        now = time.monotonic() if now is None else now
        if self.cur == 32:
            self.wake = True  # « reparle » jamais réussi : app.py rallume la radio
        if self.cur is None:
            # rien en attente (23/12 : course finie avant les dernières étapes de piste, tuto bloqué au garage) :
            # l'étape suivante est dite tout de suite, même si ce n'est pas son moment (piste, garage)
            self._force = True
        self.cur = None
        self.last_t = now - GAP + GAP_AFTER_TRY
        self.save()

    def stop(self) -> None:
        if 3 in self.done and 32 not in self.done:
            self.wake = True  # arrêté après « silence », sans « reparle » : app.py rallume la radio
        self.on, self.offer, self.cur = False, "done", None
        self.save()

    # ------------------------------------------------------------ ce que fait le pilote
    def page(self, name: str, now: float | None = None) -> None:
        """Une page du tableau de bord est ouverte (débrief, comparer, atelier, relais, téléphone) ou un overlay activé."""
        n = PAGES.get(name)
        if n:
            if self.on and n == self.cur:  # étape « ouvre la page » réussie : on félicite et la suite vient vite
                self.cur = None
                self._lead = L(*PRAISE[self._praise % len(PRAISE)])
                self._praise += 1
                self.last_t = (time.monotonic() if now is None else now) - GAP + GAP_AFTER_TRY
                self.save()
            self._check(n)

    def heard(self, text: str, now: float | None = None) -> tuple[str | None, str]:
        """Le pilote a parlé. Renvoie (réponse à la place d'Apex ou None, préfixe à ajouter à la réponse normale)."""
        now = time.monotonic() if now is None else now
        t = _norm(i18n.understand(text))  # turc : ses tournures deviennent la phrase française (« eğitimi başlat »)
        if re.search(r"(arrete|stop|coupe).{0,12}(tuto|decouverte|tutorial)", t):
            self.stop()
            return L(
                "D'accord, j'arrête le tuto. Tu le retrouves dans les Réglages.", "OK, tutorial stopped. You'll find it in Settings."
            ), ""
        if re.search(r"(recommence|reset|restart|redemarre).{0,12}(tuto|decouverte|tutorial)", t):
            self.start(reset=True, now=now)
            return L("C'est reparti de zéro.", "Starting over."), ""
        if re.search(r"(reprends|resume|relance|continue|lance|commence|start|demarre|fais.?moi).{0,12}(tuto|decouverte|tutorial)", t):
            self.start(now=now)
            return L("D'accord, on y va.", "OK, let's go."), ""
        if self.on and re.search(
            r"etape suivante|passe (a la suite|a l'?etape|l'?etape)|saute (l'?etape|ca)|next step|skip( (it|this))?$", t
        ):
            self.skip(now)
            return L("D'accord, on passe à la suite.", "OK, moving on."), ""
        if re.search(r"qu'?est.?ce que tu sais faire|que sais.?tu faire|tu sais faire quoi|what can you do|what do you do", t):
            if self.on:
                return None, ""
            return L(
                "Plein de choses ! Pour tout voir en 5 minutes, dis « lance le tuto ».",
                'Lots of things! To see it all in 5 minutes, say "start the tutorial".',
            ), ""
        # une fonction utilisée : on coche (et on félicite si c'était l'étape en cours)
        prefix = ""
        waiting = self.on and self.cur is not None and self.cur not in DO_STEPS
        for n, pat in INTENTS.items():
            if re.search(pat, t):
                was_cur = self.on and n == self.cur
                self._check(n)
                if was_cur:
                    self.cur = None
                    gap, after = (GAP_TRACK, GAP_AFTER_TRY_TRACK) if n in TRACK else (GAP, GAP_AFTER_TRY)
                    self.last_t = now - gap + after  # la suite vient vite
                    prefix = L(*PRAISE[self._praise % len(PRAISE)])
                    self._praise += 1
                    self.save()
        if waiting and self.cur is not None:  # il a parlé, mais pas la bonne phrase : la consigne revient tout de suite
            self._wrong = True
            self.cur_t = now - self._window(self.cur) + RETRY_SOON
        return None, prefix

    # ------------------------------------------------------------ ce qu'Apex dit
    def tick(self, s, now: float | None = None, quiet: bool = True, **_) -> str | None:
        """Appelée à chaque lecture du jeu. Renvoie la phrase du tuto à dire, ou None."""
        now = time.monotonic() if now is None else now
        if not self.on:
            return None
        if i18n.LANG not in TUTO_LANGS:
            return None  # les phrases à essayer ne sont reconnues que dans ces langues
        game = getattr(s, "game", "lmu")
        if self.intro and quiet:
            self.intro = False
            self.last_t = now
            n = self._next_n(game)
            if n is None or n == 1:
                return L(
                    "C'est parti pour le tuto, il dure 5 minutes. On commence ici, au garage : je te dirai quand lancer la course. "
                    "Pendant le tuto, je ne te parle que de lui. Pour voir chaque étape par-dessus le jeu, mets le jeu "
                    "en mode fenêtré sans bordure ; sinon, elles sont sur le tableau de bord d'Apex.",
                    "Here we go, the tutorial takes 5 minutes. We start here, in the garage: I'll tell you when to start the race. "
                    "During the tutorial, that's all I'll talk about. To see each step on top of the game, set the game "
                    "to borderless windowed mode; otherwise, they're on the Apex dashboard.",
                )
            text = L(
                f"On reprend le tuto à l'étape {self._order(game).index(n) + 1}. Pendant le tuto, je ne te parle que de lui.",
                f"Back to the tutorial, step {self._order(game).index(n) + 1}. During the tutorial, that's all I'll talk about.",
            )
            if n in TRACK and not getattr(s, "on_track", False):
                text += " " + _go_race()
            return text
        if not getattr(s, "connected", False):
            return None
        race = getattr(s, "session", "") == "course"
        if race and getattr(s, "game_phase", 0) == 5 and s.on_track:
            if self._green is None:
                self._green = now
        elif not race or not s.on_track:
            self._green = None
        if not quiet:
            return None
        n = self._next_n(game)
        if n is None:
            return None
        gap = GAP_TRACK if n in TRACK else GAP
        # en attente d'un essai : on laisse le temps au pilote
        # 23/12 : on ne passe pas tant que ce n'est pas fait ; l'ingé redit la consigne (plus vite après un essai raté)
        if self.cur is not None:
            if now - self.cur_t < self._window(self.cur):
                return None
            c = self.cur
            self.cur_t = self.last_t = now
            self.tries += 1
            lead = L("Pas tout à fait. ", "Not quite. ") if self._wrong else L("À toi. ", "Your turn. ")
            self._wrong = False
            text = lead + _text(c, game)
            if self.tries >= 2:
                text += " " + L(
                    "Si ça ne marche pas, dis « étape suivante », ou clique sur Étape suivante.",
                    'If it doesn\'t work, say "next step", or click Next step.',
                )
            return text
        force = self._force  # « étape suivante » : tout de suite, où qu'on soit
        if not force:
            if now - self.last_t < gap:
                return None
            if getattr(s, "blue", False):
                return None
        garage = not s.on_track or (s.in_pits and s.speed < 1.0)
        # 23/12 (2e essai) : la course s'est finie avant les dernières étapes de piste et le tuto restait bloqué au
        # garage. Après le drapeau à damier, ou au garage / au menu une fois la partie piste commencée, on continue.
        late = bool(getattr(s, "done", False)) or (not s.on_track and any(k in self.shown for k in TRACK))
        self._late = late
        if s.on_track and not getattr(s, "done", False):
            self._here_said = False
        here = ""
        if n in TRACK and not force:
            if late:
                if not s.on_track and not self._here_said:
                    self._here_said = True
                    here = L("On termine les dernières étapes ici. ", "Let's finish the last steps here. ")
            else:
                if not s.on_track or s.in_pits or s.speed < 15:
                    return None
                if race and (getattr(s, "game_phase", 0) != 5 or self._green is None or now - self._green < WARMUP_GREEN):
                    return None  # pas pendant le départ
                if n == 8 and getattr(s, "best_lap", None) is None and s.laps_done < 1:
                    # « où je perds du temps » : il faut un tour complet ; en attendant, on passe aux étapes d'après
                    n = next((m for m in TRACK[TRACK.index(8) + 1 :] if m not in self.shown and not self._skip(m, game)), None)
                    if n is None:
                        return None
        elif n in AFTER and not force:
            if not garage:
                return None
        self._force = False
        self.last_t = now
        self.last_n = n
        self.shown.add(n)
        if self._is_try(n, game) and not (n in DO_STEPS and n in self.done):
            self.cur, self.cur_t, self.tries, self._wrong = n, now, 0, False  # (sauvé plus bas)
        else:
            # (une page déjà ouverte, comme l'atelier qui s'ouvre tout seul au drapeau à damier : rien à attendre)
            self.done.add(n)
        text = getattr(self, "_lead", "") + here + _text(n, game)
        self._lead = ""
        if n in GARAGE and self._next_n(game) in TRACK and not s.on_track:  # dernière étape du garage
            text += " " + _go_race()
        if n in TRACK and self._next_n(game) not in TRACK:  # dernière étape de piste
            if not (late or force):
                text += " " + L(
                    "Je te laisse finir la course, je reprends la radio normale. Après le drapeau à damier, rentre au garage pour la fin du tuto.",
                    "I'll let you finish the race, normal radio is back. After the chequered flag, go back to the garage for the end of the tutorial.",
                )
            elif s.on_track:
                text += " " + L("Rentre au garage pour la fin du tuto.", "Head back to the garage for the end of the tutorial.")
        if self._next_n(game) is None:  # dernière étape : fin du tuto, la radio reprend normalement
            self.on = False
            text += " " + L("Fin du tuto, je reprends mon travail normal.", "That's the end of the tutorial, back to normal.")
        self.save()
        return text
