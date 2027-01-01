"""
Budget de parole : un vrai ingénieur ne parle pas tout le temps (retour de Laurent, 08/12, après un stream).

Toutes les annonces spontanées passent ici avant d'être dites (StrategyEngine.say). Mesure sur Fuji (05/12) :
~240 phrases en 1 h, soit 6 par tour. Objectif : 1 à 2 par tour, seulement l'utile.

- Urgent (danger, box, dégâts, drapeau devant toi) : passe toujours.
- « Bavardage » (trafic, écarts, rythme, encouragements, conseils de pilotage, rappel de position) :
  jamais deux à moins de CHAT_GAP secondes, et pas juste après un autre message.
- Rien n'est répété à l'identique (chiffres compris) avant REPEAT secondes ; les conseils de pilotage
  sur le même problème, pas avant COACH_REPEAT.
Les réponses aux questions du pilote ne passent pas ici : il a demandé, on répond toujours.
"""

from __future__ import annotations

import re
import time

CHAT_GAP = 75.0  # s entre deux messages « bavardage »
QUIET_AFTER = 20.0  # s de silence après n'importe quel message avant un bavardage
REPEAT = 300.0  # s avant de redire la même chose (chiffres ignorés)
COACH_REPEAT = 900.0  # s avant de redonner le même conseil de pilotage (≈ un relais)

_CHAT = re.compile(
    r"plus lentes? devant|slower .* ahead|arrivent? derrière|qui arrive derrière|coming up behind|"
    r"écarts?\b|gaps?\b|s'échappe|prend le large|prends le large|creuses l'écart|reviens sur|te reprend|reprends .* par tour|"
    r"pulling away|getting away|pulling clear|catching|closing|"
    r"rythme moyen|average pace|régularit|regulier|régulier|consistent|même chrono|same time as last|"
    r"de mieux que le précédent|de mieux\.|quicker than the last|gros tour|super tour|big lap|great lap|"
    r"bon boulot|good job|reste concentré|stay focused|on lâche rien|tête froide|stay cool|en forme|"
    r"sur le podium|on the podium|tu es en tête|you're leading|chaque tour compte|la course est longue|"
    r"conseil|tip:|patinage|wheelspin|blocage|lock-?up|angle de volant|steering angle|sous-virage|survirage|"
    r"understeer|oversteer|vitesse de passage|corner speed|freine un peu|relâche le frein|"
    r"contrôle de traction|traction control|\btc\b",
    re.I,
)
_COACH = re.compile(
    r"conseil|tip:|patinage|wheelspin|blocage|lock-?up|angle de volant|steering angle|sous-virage|survirage|"
    r"understeer|oversteer|vitesse de passage|corner speed|contrôle de traction|traction control|\btc\b",
    re.I,
)
# ce qui reste utile même si ça ressemble à du bavardage : stands, essence, pénalités, météo, dégâts
_KEEP = re.compile(
    r"box|stand|pit|essence|carburant|fuel|litre|énergie|energy|pénalit|penalt|pluie|rain|dégât|damage|"
    r"drapeau|flag|crevaison|puncture|perdue|lost|dernier tour|last lap|damier|chequered|"
    r"pour le setup|for the setup|atelier setup|setup workshop",
    re.I,
)


# conseils de TECHNIQUE de pilotage (« freine moins fort à l'attaque ») : un vrai ingé ne fait pas de cours de pilotage
# en pleine course. Gardés pour les essais. Les réglages à changer au volant (TC, répartition) restent dits.
_TECH = re.compile(
    r"^\s*(virage|turn) \d+ ?:|"
    r"^\s*(prochain virage|au virage d'après|next corner|the corner after next|nächste kurve|übernächste kurve|"
    r"próxima curva|en la curva de después|prossima curva|alla curva dopo|volgende bocht|de bocht daarna|"
    r"na curva a seguir)\b|"
    r"va chercher le vibreur|resserre ta trajectoire|toute la largeur|retarde ton point|"
    r"freiner plus tard|attaque plus tard|porte plus de vitesse|fais-lui confiance|use the apex kerb|tighten your line|"
    r"c'est le pilotage|freine un peu moins|relâche plus progressivement|relâche le frein|vitesse de passage|"
    r"tu perds du temps (au|dans|à)|it's the driving|brake a bit less|release (the brake )?more progressively|"
    r"you're losing time (in|at)",
    re.I,
)

# remarques « pour le garage » en pleine course : inutiles au volant, elles sont redites dans le bilan d'après-course
_GARAGE = re.compile(r"pour le garage|corrige au garage|garage fix|for the garage", re.I)


def _norm(text: str) -> str:
    t = re.sub(r"\d+([.,]\d+)?", "#", text.lower())
    return re.sub(r"[^\w#]+", " ", t).strip()


def _coach_key(text: str) -> str:
    """Le problème seulement (« blocage ») : à Indianapolis (08/12), le blocage revenait aux tours 2, 6 et 10
    avec d'autres virages à chaque fois. Un même problème = un conseil par relais."""
    m = _COACH.search(text.lower())
    return m.group(0) if m else ""


class Budget:
    def __init__(self) -> None:
        self.reset()

    def reset(self) -> None:
        self.last_any = -1e9
        self.last_chat = -1e9
        self.said: dict[str, float] = {}

    def allow(self, text: str, urgent: bool = False, now: float | None = None, race: bool = True) -> bool:
        """race=False (essais, qualif) : seule la répétition à l'identique est filtrée, le chrono à chaque tour reste."""
        now = time.monotonic() if now is None else now
        if urgent:
            self.last_any = now
            return True
        if race and (_GARAGE.search(text) or _TECH.search(text)):
            return False
        chat = race and bool(_CHAT.search(text)) and not _KEEP.search(text)
        # bavardage : « même phrase » chiffres ignorés (« LMP3 plus lente, 30 s » = « LMP3 plus lente, 25 s ») ;
        # le reste (chrono du tour, essence…) seulement à l'identique : un nouveau chrono est une nouvelle info
        key = _norm(text) if chat else text.strip().lower()
        coach = chat and bool(_COACH.search(text))
        ckey = "coach:" + _coach_key(text) if coach else None
        if now - self.said.get(key, -1e9) < REPEAT:
            return False
        if ckey and now - self.said.get(ckey, -1e9) < COACH_REPEAT:
            return False
        if chat and (now - self.last_chat < CHAT_GAP or now - self.last_any < QUIET_AFTER):
            return False
        self.said[key] = now
        if ckey:
            self.said[ckey] = now
        if chat:
            self.last_chat = now
        self.last_any = now
        return True


BUDGET = Budget()
