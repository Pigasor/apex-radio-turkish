"""
Page « Que puis-je demander ? » (/aide) : des exemples de ce qu'on peut dire à Apex à la radio.

Beaucoup de joueurs ne savaient pas tout ce qu'Apex comprend (ex. « combien de temps pour réparer ? », 13/12/2026).
Chaque exemple ci-dessous est une phrase réellement comprise (tests/test_aide.py le vérifie).
"""

from __future__ import annotations

import html

from i18n import L


def sections() -> list:
    """[(icône, titre, [exemples])] dans la langue choisie."""
    return [
        (
            "⛽",
            L("Essence et énergie", "Fuel and energy"),
            [
                L("Combien d'essence ?", "How much fuel?"),
                L("J'ai assez pour finir ?", "Do I have enough fuel to finish?"),
                L("Il me manque combien pour finir ?", "How much do I need to finish?"),
                L("Mon énergie ?", "My energy?"),
                L("Combien d'essence pour la course ?", "How much fuel for the race?"),
                L("Quel est mon ratio ? (Hypercar, GT3)", "What's my ratio? (Hypercar, GT3)"),
                L("Mets le ratio à 0,96", "Set the ratio to 0.96"),
            ],
        ),
        (
            "🛞",
            L("Pneus et freins", "Tyres and brakes"),
            [
                L("Comment sont mes pneus ?", "How are my tyres?"),
                L("L'usure des pneus ?", "Tyre wear?"),
                L("Mes freins ?", "My brakes?"),
                L("Ma répartition de freinage ?", "My brake bias?"),
            ],
        ),
        (
            "🔧",
            L("Stands et réparations", "Pit stops and repairs"),
            [
                L("Quand est-ce que je rentre ?", "When do I pit?"),
                L("Si je rentre maintenant ?", "What if I pit now?"),
                L("J'ai des dégâts ?", "Do I have damage?"),
                L("Combien de temps pour réparer ?", "How long to repair?"),
                L("Combien d'arrêts j'ai fait ?", "How many stops have I made?"),
            ],
        ),
        (
            "📋",
            L("Ordres pour le prochain arrêt (Apex règle le menu des stands)", "Orders for the next stop (Apex sets the pit menu)"),
            [
                L("Prépare l'arrêt", "Prepare the pit stop"),
                L("On répare tout", "Repair everything"),
                L("On ne répare pas", "No repairs"),
                L("On garde les pneus", "Keep the tyres"),
                L("Annule le changement des pneus", "Cancel the tyre change"),
                L("Change juste les deux avant", "Change just the two fronts"),
                L("Mets les pneus pluie", "Put the wet tyres on"),
                L("Mets 40 litres", "Put 40 litres"),
                L("60 litres dans le réservoir", "60 litres in the tank"),
                L("Retire 10 litres", "Remove 10 litres"),
                L("Pas d'essence", "No fuel"),
                L("Mets le plein (essence ou énergie)", "Fill it up (fuel or energy)"),
                L("Mets 80 % d'énergie", "Put 80 % energy"),
                L("Annule", "Cancel"),
            ],
        ),
        (
            "🧮",
            L("Stratégie", "Strategy"),
            [
                L("On économise (un arrêt de moins)", "Save fuel (one stop less)"),
                L("On pousse, pas d'économie", "Push, no fuel saving"),
                L("On fait 2 arrêts", "We do 2 stops"),
                L("Stratégie automatique", "Auto strategy"),
            ],
        ),
        (
            "⏱️",
            L("Écarts et adversaires", "Gaps and rivals"),
            [
                L("Les écarts", "The gaps"),
                L("Il remonte, derrière ?", "Is the car behind catching me?"),
                L("Qui est devant ?", "Who's ahead?"),
                L("Il y a du trafic ?", "Any traffic?"),
                L("Où est P5 ?", "Where is P5?"),
                L("À combien est P3 ?", "How far is P3?"),
                L("Qui mène ma catégorie ?", "Who's leading my class?"),
                L("Dans quel secteur P6 est plus rapide ?", "In which sector is P6 faster?"),
            ],
        ),
        (
            "🏁",
            L("Ma course", "My race"),
            [
                L("Ma position ?", "My position?"),
                L("Combien de tours il reste ?", "How many laps left?"),
                L("Fais-moi le point", "Give me an update"),
                L("Mon dernier tour ?", "My last lap?"),
                L("Où je perds du temps ?", "Where am I losing time?"),
                L("Ma Vmax ?", "My top speed?"),
                L("Mon tour est valide ?", "Is my lap valid?"),
                L("Mes limites de piste ?", "My track limits?"),
                L("Pourquoi le drapeau jaune ?", "Why the yellow flag?"),
            ],
        ),
        ("🌦️", L("Météo", "Weather"), [L("Il va pleuvoir ?", "Is it going to rain?"), L("La météo ?", "The weather?")]),
        (
            "🚗",
            L("Comportement de la voiture (conseil de réglage)", "Car handling (setup advice)"),
            [
                L("Je perds l'avant au freinage", "I lose the front under braking"),
                L("Je perds l'arrière en sortie de virage", "I lose the rear on corner exit"),
                L("Je perds l'avant au milieu du virage", "I lose the front mid-corner"),
                L("Je bloque à l'avant", "I'm locking the fronts"),
            ],
        ),
        ("👥", L("En équipe", "Team racing"), [L("Qui roule après ?", "Who's driving next?")]),
        (
            "📻",
            L("Radio", "Radio"),
            [
                L("Silence (seulement l'urgent)", "Be quiet (urgent calls only)"),
                L("Reparle", "Talk again"),
                L("Répète", "Say again"),
                L("Tu m'entends ?", "Can you hear me?"),
            ],
        ),
    ]


def page() -> str:
    import debrief

    cards = []
    for icon, title, examples in sections():
        items = "".join(f"<li>« {html.escape(e)} »</li>" for e in examples)
        cards.append(f'<div class="tile"><div class="lab">{icon} {html.escape(title)}</div><ul>{items}</ul></div>')
    body = (
        f"<h1>{L('QUE PUIS-JE DEMANDER ?', 'WHAT CAN I ASK?')}</h1>"
        + f"<p class='muted'>{L('Appuie sur ton bouton radio et parle normalement : pas besoin de phrases exactes. Quelques exemples :', 'Press your radio button and talk normally, no exact wording needed. A few examples:')}</p>"
        + "<style>.grid{display:grid;grid-template-columns:repeat(auto-fit,minmax(300px,1fr));gap:12px}"
        ".tile ul{margin:8px 0 0;padding-left:18px}.tile li{margin:4px 0}</style>"
        + f"<div class='grid'>{''.join(cards)}</div>"
        + f"<p class='muted' style='margin-top:20px'>{L('Une phrase pas comprise ? Dis-le sur le Discord, elle sera ajoutée.', 'A phrase not understood? Tell us on Discord and it will be added.')}</p>"
    )
    return debrief._page(L("Que puis-je demander ?", "What can I ask?"), body)


def spoken() -> str:
    """Réponse à « aide » / « qu'est-ce que tu sais faire ? » : de vrais exemples, courts."""
    return L(
        "Pose-moi tes questions normalement. Par exemple : combien d'essence, comment sont mes pneus, combien de temps "
        "pour réparer, où est P5, il va pleuvoir. Je peux aussi régler le menu des stands : dis on garde les pneus, "
        "ou mets 40 litres. Toute la liste est dans le bouton Aide du tableau de bord.",
        "Just ask me normally. For example: how much fuel, how are my tyres, how long to repair, where is P5, "
        "is it going to rain. I can also set the pit menu: say keep the tyres, or put 40 litres. "
        "The full list is under the Help button on the dashboard.",
    )
