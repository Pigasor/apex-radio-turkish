# Fiche Microsoft Store — Apex Radio

Textes à copier dans le Partner Center (Produit → Fiches du Store → Français / English).

## Infos générales
- **Store ID :** 9NPPNPFX1LRB — lien : https://apps.microsoft.com/detail/9NPPNPFX1LRB
- **Identité du paquet :** ApexRadio.ApexRadio · CN=88C68946-6C6E-4F43-94D6-67BA502D811B · Apex Radio
- **Catégorie :** Sports (sous-catégorie : sports mécaniques s'il y en a une), sinon « Utilitaires et outils »
- **Prix :** Gratuit
- **Politique de confidentialité (URL) :** https://github.com/ApexRadio/apex-radio/blob/main/PRIVACY.md
- **Site web :** https://github.com/ApexRadio/apex-radio
- **Contact support :** https://github.com/ApexRadio/apex-radio/issues
- **Classification par âge (questionnaire IARC) :** application (pas un jeu) ; pas de violence, pas de contenu sexuel, pas d'achats ; pas de partage de position ; « les utilisateurs peuvent interagir / partager du contenu » : NON (le partage Discord passe par l'appli Discord) ; collecte de données personnelles : NON.

## Justification des capacités restreintes (demandée à la soumission)
- **runFullTrust :** Apex Radio est une application de bureau (Win32) : elle lit la mémoire partagée des jeux de course (Le Mans Ultimate, Assetto Corsa EVO, Automobilista 2) et l'interface locale de Le Mans Ultimate (localhost) pour donner les annonces de l'ingénieur de course.
  - Texte envoyé le 4/12/2026 (case limitée à 500 caractères) : « Win32 desktop voice race engineer for racing sims. Needs full trust to: read the games' shared memory (Le Mans Ultimate, Assetto Corsa EVO, Automobilista 2) for speed, fuel, tyres and positions; talk to LMU's local web API (localhost:6397) for the pit menu; run a local dashboard (localhost:8765); use the mic for offline voice questions. No personal data collected. Site: github.com/ApexRadio/apex-radio - Support: github.com/ApexRadio/apex-radio/issues »
- **unvirtualizedResources :** RETIRÉE (refusée par Microsoft le 2/12/2026, règle 10.6.3). Pas nécessaire : Documents et le dossier de LMU ne sont pas virtualisés. Ne plus la demander.

---

## FRANÇAIS

**Nom :** Apex Radio

**Description courte :**
Ton ingénieur de course à la radio pour Le Mans Ultimate, Assetto Corsa EVO et Automobilista 2. Gratuit, en français, à la voix.

**Description :**
Apex Radio, c'est un vrai ingénieur de course dans ton casque. Pendant que tu pilotes, il te parle comme à la radio d'une équipe d'endurance : stratégie, essence et énergie virtuelle, pneus, écarts, drapeaux, spotter… et tu lui poses tes questions à la voix.

• Stratégie d'arrêts calculée en direct : quand rentrer, combien d'essence ou d'énergie mettre, combien d'arrêts.
• Menu des stands réglé tout seul dans Le Mans Ultimate (« prépare l'arrêt », « je garde les pneus », « répare tout »).
• Spotter : voitures à gauche, à droite, des deux côtés.
• Voitures plus rapides annoncées à l'avance en multi-catégories (« Hypercar qui arrive, 5 secondes »).
• Écarts avec les noms des pilotes, positions, rythme, temps au tour, records personnels.
• Drapeaux jaunes par secteur, voiture de sécurité, drapeaux bleus.
• Conseils de pilotage en mots d'ingénieur : « tu freines trop tôt au virage 5 », « va chercher le vibreur ».
• Analyse du comportement de la voiture et propositions de setup.
• Planning des relais pour les courses d'endurance en équipe.
• Questions à la voix : « combien de tours d'essence ? », « l'écart avec P3 ? », « état des pneus ? ».
• La reconnaissance vocale fonctionne sur ton PC : ta voix n'est envoyée nulle part.
• Page téléphone, overlay pour OBS et compatibilité Stream Deck.

Jeux compatibles : Le Mans Ultimate, Assetto Corsa EVO, Automobilista 2.
Langues : français, anglais.

**Nouveautés de cette version :** (copier le résumé du CHANGELOG)

**Fonctionnalités (liste courte, 20 max) :**
- Ingénieur de course vocal
- Stratégie essence et énergie virtuelle
- Menu des stands automatique (LMU)
- Spotter gauche / droite
- Annonce des voitures plus rapides
- Écarts avec les noms des pilotes
- Questions à la voix
- Conseils de pilotage
- Propositions de setup
- Planning des relais d'endurance
- Reconnaissance vocale sur le PC

**Mots-clés (7 max) :** ingénieur de course, simracing, Le Mans Ultimate, spotter, race engineer, Assetto Corsa EVO, Automobilista 2

**Configuration conseillée :** Windows 10/11 64 bits, micro, casque.

---

## ENGLISH

**Name:** Apex Radio

**Short description:**
Your voice race engineer for Le Mans Ultimate, Assetto Corsa EVO and Automobilista 2. Free, hands-free, on your radio.

**Description:**
Apex Radio puts a real race engineer in your headset. While you drive, it talks to you like an endurance team on the radio: strategy, fuel and virtual energy, tyres, gaps, flags, spotter… and you can ask it questions with your voice.

• Live pit strategy: when to box, how much fuel or energy, how many stops.
• Pit menu set automatically in Le Mans Ultimate ("prepare the stop", "keep the tyres", "repair everything").
• Spotter: car left, car right, three wide.
• Faster cars called early in multi-class racing ("Hypercar coming, 5 seconds").
• Gaps with driver names, positions, pace, lap times, personal bests.
• Sector yellow flags, safety car, blue flags.
• Driving tips in engineer language: "you're braking too early into turn 5", "use the apex kerb".
• Car balance analysis and setup suggestions.
• Stint planner for team endurance races.
• Voice questions: "how many laps of fuel?", "gap to P3?", "tyre condition?".
• Speech recognition runs on your PC: your voice is never sent anywhere.
• Phone page, OBS overlay and Stream Deck support.

Supported games: Le Mans Ultimate, Assetto Corsa EVO, Automobilista 2.
Languages: French, English.

**Keywords (7 max):** race engineer, simracing, Le Mans Ultimate, spotter, Assetto Corsa EVO, Automobilista 2, voice

## Captures d'écran
PNG, au moins 1366×768 (idéal 1920×1080), 4 à 8 images : tableau de bord en course, réglages, planning des relais, débrief, page téléphone, overlay OBS.
