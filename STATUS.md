# État du projet / Project status

À tenir à jour (daté). Les règles durables vont dans CLAUDE.md, l'historique des versions dans CHANGELOG.md.

## 25/12/2026 (soir) — 1.5.9-test publiée (branche `nouveautes` poussée)
- Notes validées par Laurent (« go », 20:35), ligne AC EVO réduite au partage sur Discord (le partage .carsetup sur le site
  n'est pas sur `main`). Workflow Installateur Windows OK : pré-version v1.5.9-test (installateur 139,6 Mo + plugin Stream Deck),
  annonce postée toute seule dans #versions-test (nouveau webhook mis par Laurent dans `DISCORD_WEBHOOK_EARLY`).
- Discord : rôle Testeur (jaune), salon privé #versions-test (Testeur, Pit Wall, Écurie), invitation dans #annonces-news
  avec la réaction 🧪 (carl-bot, droit « Gérer les rôles » donné avec l'accord de Laurent). Pas de #accès-anticipé sur le serveur.
- Journal d'un joueur (Monza 90 min) : « pas de réparation » pris pour « ratio », et retour à 2 arrêts non annoncé (95800e2).
- À faire : retours des testeurs, essai de Laurent en jeu, puis version publique (main) ; annonce du défi à ce moment-là ;
  supprimer la pré-version v1.5.9-test une fois la publique sortie (proposé à Laurent).

## 25/12/2026 (après-midi) — défi de la semaine, daltonien, overlays (branche `nouveautes`, pas poussée)
- Overlay carte : recharge le tracé quand le circuit change (6cf24d2). Overlays cachés quand la voiture est arrêtée dans son
  box (`overlays.driving`, `mInGarageStall` de LMU, f676562) : **pas vu dans le vrai jeu**.
- Statut Discord : `APP_ID` = 1585550828431999038 (application « Apex Radio » de Laurent, la même que le site). Logo de
  l'application à mettre par Laurent (fichier « Logo Apex Radio 1024.png » dans ses Téléchargements). **Pas essayé avec Discord.**
- Clips OBS : le 1er clip était refusé juste après le démarrage du PC (`last_save = -GAP`).
- Mode daltonien rouge-vert (89147ae) : case ⚙️ Langue et apparence, config `daltonien` ; pages (`html.dalto`) et overlays (`K()`).
- **Défi de la semaine** (4c69dd5, choix de Laurent : tirage auto, meilleur tour, annonce + trophée + rôle) :
  - site : tables `defis` / `defi_tours`, tirage chaque lundi 0 h UTC parmi les circuits + catégories LMU qui ont des chronos
    (pas les 4 derniers circuits), page `/defi`, cron `5 0 * * 1` (podium, annonce, rôle). **Demande un push sur `main`.**
  - réglages Cloudflare à faire par Laurent : `DISCORD_WEBHOOK_DEFI` (secret, webhook de #annonces-news), `DISCORD_GUILD_ID`,
    `DISCORD_ROLE_CHAMPION` (rôle « Champion de la semaine », sous le rôle du bot) et le droit « Gérer les rôles » au bot.
    Sans eux : rien n'est posté, pas de rôle (le reste marche).
  - Apex : `defi.py` (tours valides sur le sec via `laptimes.LAP_HOOKS`, envoyés avec la case des records), carte à l'accueil,
    trophée `defi` (21 trophées, 57 niveaux ; **Légende passe de 54 à 57**).
- Tout est dans le paquet tuto40 (installé chez Laurent le 25/12, md5 ok).
- Site poussé sur `main` avec l'accord de Laurent : défi (192f07a, seulement la partie site + l'entrée « defi » de trophees.py ;
  le partage .carsetup d'AC EVO n'est PAS parti) et mur des soutiens (4107959). `DISCORD_WEBHOOK_DEFI` mis par Laurent
  (Runtime, Production). Premier défi tiré : Daytona Road Course · LMP2_ELMS (pas encore annoncé : on attend la 1.5.9).
- Soutenir Apex (ed4b04e, c9a8422) : carte à l'accueil après 10 h et 3 courses (Plus tard 30 j, « Je soutiens déjà » 3 mois,
  pas de vérification : choix de Laurent), mur des soutiens (noms ajoutés à la main sur l'accueil du site, modérateurs).
  Objectif Ko-fi « Signature officielle d'Apex Radio » 80 € posté par Laurent (certificat Certum Open Source, nom réel visible,
  version carte = signature à la main à chaque version, version cloud à chiffrer).
- Patreon : on garde l'accès anticipé actuel (pré-version GitHub annoncée dans #accès-anticipé), présenté comme un soutien.
- À faire : rôle « Champion de la semaine » (bot : Gérer les rôles, DISCORD_GUILD_ID, DISCORD_ROLE_CHAMPION), textes des
  notes 1.5.9 à faire valider, puis 1.5.9-test. `nouveautes` et `main` ont chacun les commits du site : vérifier à la fusion.

## 25/12/2026 — voix retirées
- Laurent : Marius, Javert et Stuart « horribles » : retirées du pack (b75e818, 15 voix). Installé (tuto39) ; leurs
  fichiers rangés dans `_a_supprimer` (Programs et Local). Une voix retirée encore choisie : retour à la voix par défaut.

## 24/12/2026 (nuit) — mémoire des pilotes et démo (branche `nouveautes`, pas poussée)
- Livrée Oreca v11 vue sur 2 photos de Laurent (15h15) : APEX//RADIO en grand sur le ponton et nez en dégradé, comme
  demandé. Pas de réponse à « je la finis pour la partager ? » : laissée telle quelle sur son PC.
- Laurent a choisi « Mémoire des pilotes, Démo avec les nouveautés ».
- **Mémoire des pilotes** (a964195) : `pilotes.py`. « note ce pilote dangereux / propre » vise celui qui vient de te
  toucher (contact < 45 s), sinon la voiture la plus proche (< 3 s), ou « devant / derrière / P5 ». Rappel en course
  quand on le recroise (2 s dangereux, 1,2 s propre, 2 fois max par course), aussi dans « c'est qui devant ? » et au
  briefing. `Documents\Apex Radio\pilotes.json`, ⚙️ Réglages → Pilotes notés (`/api/pilotes`), ⚠ / ✓ sur le Pitwall.
  4 questions dans les 5 langues ; en portugais « esquece » seul veut dire « annule » : `pilote_oublie` est un ordre
  pour passer avant. AC EVO ne donne pas les noms : Apex le dit.
- **Démo** (0dae954) : `telemetry.DemoSource` refait avec un vrai plateau (`DEMO_FIELD`, 16 voitures inventées) : les
  autres s'arrêtent vraiment, classement d'après les tours, ton arrêt coûte du temps, un virage qui coûte. Weber
  (propre) et Keller (dangereux) déjà notés et temps au stand connu, en mémoire seulement. Vérifié en démo :
  « Weber juste devant : tu l'as noté propre… », « Attention, Keller juste devant… », « où je ressors » (34 s),
  « où je perds du temps » (virage 2), le badge sur le Pitwall.

## 24/12/2026 (soir) — nouveautés (branche `nouveautes`, sur `voix-intonation`, pas poussée)
- Laurent : « il faut que tu code tous ce que tu peut coder dans l'application ». Tour du tableau d'idées et des
  fiches : la plupart était déjà fait (glisser des relais, suspension / vibreurs, Vmax, carte plein écran, durées
  essais / qualif, ratio essence, overlays, port du Stream Deck). Reste codé ici, tout testé (tests/) :
- **Écran d'attente** (commit 5f32978) : les 8 jeux listés (`#wgames`, test sur `app.GAME_NAMES`), « Lance ton jeu » en
  étape 4 des premiers pas. La photo en fond d'écran a été retirée à sa demande (« laisse tomber »).
- **Personnalités d'ingé** (46b3bb8) : choix de Laurent « Taquin, Chaleureux » ; `phrases.TONES` = sobre, radio (Pro),
  chaleureux (ex-« detente », alias gardé), taquin ; `phrases.persona()` pour places, départ, moral, damier, discussion,
  record perso hors course. Même quantité de messages, seulement le ton.
- **Image des trophées** (62eaf92) : bouton « Image à partager » sur la page Trophées (canvas 1200×630 -> PNG dans
  Documents\Apex Radio, copié + Explorateur, `/api/share/trophees`).
- **Stratégie des rivaux** (86173de, idée de Frank) : question « quand s'arrête la voiture devant / derrière / P5 ? »,
  « la stratégie des rivaux », « undercut » (`questions.rival_stops`, `tactics.RivalStops` suivi par id de voiture pour
  les changements de pilote). LMU et rF2 seulement (les autres jeux ne donnent pas le nombre d'arrêts : Apex le dit).
  Rien de spontané à la radio. Tournures ajoutées dans les 5 langues (`arret_devant`, `arret_derriere`, `strategie_rivaux`).
- Patreon : « remerciements » retiré de l'offre (décision de Laurent, rien à coder).
- **Installé chez Laurent le 24/12 au soir** (tuto35 : 17 fichiers, sauvegarde `_sauvegarde_avant_tuto35`, md5 ok).
  Pas encore essayé en jeu.
- **Tour des autres applis** (Crew Chief, PITWALL ONE, Simulator Controller, trophi.ai, Track Titan, Delta, GO Fast,
  RaceLab, TinyPedal, SimHub) : doc https://claude.ai/artifact/W5RCe93b7vztws74a1yWPw (et `claude/etude-autres-applis.md`
  dans le projet). Nouveau concurrent payant : PITWALL ONE (03/12/2026, LMU + F1 25, anglais seulement, 24,99 $).
  Laurent a choisi : « où je ressors », « 3 virages qui coûtent », statut Discord, clips OBS. Pas choisis : son du jeu
  baissé quand l'ingé parle, bip au point de freinage.
- **Où je ressors** (4e2d42e) : `tactics.PitLoss` (temps perdu au stand appris sur les arrêts vus, `stands.json`),
  `questions.rejoin` ; au conditionnel (« si je rentre… ») jamais d'ordre au stand. LMU, rF2, AMS2, RaceRoom.
- **Virages qui coûtent** (04f8e15, ca42aa5) : `reflap` chronomètre chaque virage (tours propres et calmes), débrief
  « Où tu perds du temps », « où je perds du temps ? », briefing suivant (`virages.json`).
- **Statut Discord** (eb0dfea) : `discordrpc.py`, coupé par défaut, section des réglages **cachée tant que `APP_ID` est
  vide** : Laurent doit créer l'application Discord « Apex Radio » (portail développeur, icône = logo) et donner son
  numéro. Sans numéro avant la sortie : retirer la ligne du CHANGELOG.
- **Clips OBS** (2cfd915) : `obsclips.py` (WebSocket + OBS v5 sans bibliothèque), moments via `evenements.ECOUTEURS`,
  commande « garde ce moment ». Testé seulement avec un faux OBS : **à essayer chez Laurent** (mot de passe dans
  ⚙️ Réglages → Clips OBS).
- **Installé chez Laurent le 24/12 vers 19h30** (tuto36 : 17 fichiers dont 2 nouveaux, sauvegarde
  `_sauvegarde_avant_tuto36`, md5 ok). Apex et LMU étaient ouverts (Laurent absent) : **relancer Apex** pour tout avoir.
- **Bip au point de freinage** (f1b32e0) : choisi ensuite par Laurent. `reflap._brake_cue`, essais seulement, coupé par
  défaut (⚙️ Réglages). Installé (tuto37, 9 fichiers, md5 ok).
- **Notes de la 1.5.9 réécrites** (2a8efa6, `installer/release-notes.md`) : **à faire valider par Laurent** avant toute
  publication. La ligne « Statut Discord » suppose le numéro d'application ; le pack de voix suppose le workflow du pack.
- Tableau d'idées mis à jour (fait / en test 1.5.9 / nouvelles idées des autres applis).
- Prix Patreon confirmés par Laurent : **6 € et 12 €** (sa page affichait 5,50 € et 9 € : à corriger sur Patreon).

## 24/12/2026 — pack de voix et intonation (branche `voix-intonation`, sur `reglages-plus`, pas poussée)
- Laurent : « travaille sur les autres voix ou les intonations ». **Pack de 18 voix** : les autres voix libres du
  catalogue Pocket TTS (même modèle français, ~3 Mo chacune), rangées à part dans le menu (« Pack de voix (léger accent
  anglais) »), taille à télécharger juste (`voice._size_mb`). Licences vérifiées sur le README de kyutai/tts-voices :
  VCTK et alba-mackenna CC BY 4.0, voice-zero et voice-donations CC0 ; Cosette (Expresso) et Jean (EARS) écartées (NC).
  Crédits dans THIRD_PARTY_LICENSES. Fichiers à joindre à `voix-pocket-1` par le workflow `voix-pocket-pack.yml`
  (**lancé le 28/12 avec l'accord de Laurent**, depuis la branche `voix-pack` : les 15 voix sont sur `voix-pocket-1`, George vérifié ; branche `voix-pack` à supprimer par Laurent).
- **Intonation** : 0,2 s de pause entre deux phrases (`pocket.PAUSE`), « ! » gardés pour Pocket (`voice.EXCLAIM`,
  `spoken(exclaim=True)` ; avant, « Victoire ! » devenait « Victoire . »), spotter et alertes urgentes de 5 mots au plus
  8 % plus vite pour toutes les voix (`voice.FAST`, `voice.debit`, `pocket.tempo` = WSOLA sans changer la hauteur ;
  Piper par `length_scale`, Kokoro par `speed`). Les réponses aux questions (urgentes mais longues) gardent leur débit.
- **Mesures** (whisper medium, 12 phrases types, moteur de l'appli) : nouvelle intonation Estelle 84 -> 87 % de mots
  compris, Paul 65 -> 76 %. Pack (réglages d'avant) : Stuart 93, Javert / Charles / Michael 87, Éponine 87, Caro 84,
  Peter 83, Anna 82, Bill 79, Jane 78, Alba / Fantine / George 77, Vera 76, Eve 73, Azelma 68, Marius 67, Mary 62.
  **Paul est la voix d'homme la moins bien comprise** : proposer Stuart, Javert, Charles ou Michael. Phrases dures pour
  toutes les voix : « Pneus froids et freins froids » sans « Attention » (dans l'appli, smooth_fr la réécrit déjà),
  « Victoire ! » en début de phrase, « six tours » compris « si tôt ». Banc d'essai : /home/claude/voix/pack (bench.py).
- Page d'écoute : https://claude.ai/artifact/ThM4KGQhNj4Kcif37mcgTR (avant / après + 18 voix avec leur score).
- **Installé chez Laurent le 24/12 vers 15h** (tuto31 : voice.py, pocket.py, ui/index.html, THIRD_PARTY_LICENSES,
  traductions ; 18 .npz copiés dans models/pocket-fr/voix ; sauvegarde `_sauvegarde_avant_tuto31`). Pas encore entendu en jeu.
- **Traductions (retour de Yoshitaka, #general-en, appli en italien)** : réglage changé en piste (phrase « {0} {1} {2} »
  trop vague + valeur déjà traduite au milieu du français -> une phrase par cas), entrée / milieu / sortie de virage
  (`behavior.phase_words`), premier chrono de référence (condition dans tr() : jamais extrait), « Toi : » dans le débrief
  (`debrief.radio_line`). Réponse validée par Laurent postée sous son message le 24/12. **Installé chez Laurent (tuto32).**
- Idée d'un membre relayée par Laurent : fiches d'ingé avec portrait au choix de la voix. Prompts ChatGPT donnés à Laurent
  (portraits illustrés, style néon Apex, 24 personnages en 4 planches de 6) ; il envoie les planches, on les découpe.
- **Fiches des ingés faites** (commit 4749934) : 18 portraits découpés des planches ChatGPT de Laurent (planche 3 : version 1,
  sauf Caro prise dans la version 2), `ui/portraits/<id>.webp` 256 px ; fiches cliquables sous « Voix de l'ingénieur ».
  Installé chez Laurent (tuto33). **Planche 1 reçue le 24/12** (Estelle, Paul, Siwis, Alba, Anna, Azelma) : les 24 portraits
  prévus sont là, toutes les voix FR en ont un (test). Installé (tuto34). Sans portrait (initiale) : Northern, les voix
  DE/ES/IT/PT/NL et les 2 Kokoro, soit 12 voix (2 planches de plus si Laurent veut).

## 24/12/2026 — atelier setup plus complet (branche `reglages-plus`, sur `version-1.5.9`)
- Laurent : « je veux qu'elle soit au top ». Relevé des réglages : GT3 25 réglables sur 28 utilisés (restent pneus,
  carte moteur, angle de braquage : pas de l'équilibre) ; LMP2 26 sur 32 (manquaient le 3e élément) ; Hypercar 26 sur
  42 à 45 (3e élément complet, migration de freinage, cartes hybrides, différentiel avant).
- La hauteur de caisse n'était jamais proposée (`ride_up` sans source). Maintenant (`suspension.py`) : fond qui
  touche sur 2 des 3 derniers tours, par essieu, à haute vitesse (`ride_up_fast` : 3e ressort puis 3e butée plus
  fermes, sinon cet essieu un cran plus haut) ou à basse vitesse (`ride_up` : un cran plus haut, sinon 3e butée) ;
  fond à plus de 25 mm aux deux essieux sur 3 tours (`ride_down` : à essayer, un cran plus bas partout).
- Assiette des virages rapides (LMU et AC EVO) : sous-virage = arrière plus haut après l'aileron, survirage = avant
  plus haut. Jamais depuis un élément « Détaché » (`_step`).
- Pas encore : migration de freinage et différentiel avant des Hypercars (sens à vérifier dans LMU), cartes hybrides
  et carte moteur (stratégie, pas setup), conseils pneus sur AC EVO (sens des 3 zones à vérifier sur le journal).

## 24/12/2026 — version 1.5.9 préparée (branche `version-1.5.9`, pas encore publiée)
- Contenu = branche `trophees` (trophées, case « Envoyer mes trophées », site + rôles Discord liés, setups AC EVO)
  + numéro, CHANGELOG, notes de version FR/EN (= annonce Discord automatique). Textes à faire valider par Laurent.
- Avant de publier : essai AC EVO de Laurent (créer le fichier APEX, le charger au garage, vérifier les valeurs),
  puis son go pour pousser sur `main` (déploie aussi le site : partage des .carsetup). Ensuite : workflow Installateur
  Windows, paquet Microsoft Store (Laurent), mise à jour OverTake.gg (texte à valider).

## 24/12/2026 — setups AC EVO (branche `trophees`, pas encore dans une version)
- `acevo_setup.py` : lit les setups d'AC EVO (`Parties sauvegardées\ACE\Car Setups\<voiture>\<circuit>\*.carsetup`,
  protobuf). 19 réglages relevés avec les captures du garage de Laurent (BMW M4 GT3 Evo, Brands Hatch, setup
  « test pour apex radio », copié dans `tests/data/`) : pressions, carrossage, pincement, ressorts, butées, amortisseurs
  lents, barres antiroulis, freinage, précharge, direction, TC1, ABS, hauteurs, aileron, carburant.
- Atelier setup sur AC EVO : choisir le setup chargé dans le jeu, voir ses réglages, réglages proposés d'après l'analyse
  (mêmes règles que LMU, petits pas), « CRÉER APEX <circuit> Course/Qualif » : une copie où seuls ces nombres changent
  (4 octets chacun, le reste du fichier à l'identique). Le setup du joueur n'est jamais modifié ; le fichier APEX est
  mis à jour seulement s'il a été créé par Apex (`acevo_setups.json`, liste « mine »), ancienne version gardée dans
  `setup_backups\acevo`. Les bornes des réglages ne sont pas dans le fichier : le joueur vérifie au garage.
- Partage : Discord (forum setups AC EVO, fichier copié pour Ctrl+V) et site (`.carsetup` envoyé en base64, rendu à
  l'octet près ; le site refuse ce qui ressemble à un programme ou une archive). La partie site demande un push sur `main`.
- Reste : essai de Laurent en jeu (créer le fichier APEX, le charger au garage, vérifier les valeurs), puis la version.
- 24/12, avant la version : trophée Atelier = versions APEX de LMU + fichiers APEX d'AC EVO (compteur `atelier`) ;
  AC1 : températures intérieur / milieu / extérieur remises de gauche à droite comme LMU (`ac1._lcr` ; les conseils de
  carrossage étaient inversés sur les roues gauches) ; AC EVO : une ligne par tour dans le journal avec la moyenne des
  3 zones de chaque pneu (physique I/M/O et graphique G/C/D, `acevo._tyre_log`). D'après une doc de la mémoire partagée
  d'AC EVO, gauche = bord intérieur et droite = bord extérieur : à vérifier sur le journal de Laurent (carrossage
  négatif = intérieur plus chaud) avant d'en tirer des conseils de carrossage et de pression dans l'atelier AC EVO.

## 24/12/2026 — trophées (branche `trophees`, pas encore dans une version)
- `trophees.py` : 20 trophées bronze / argent / or choisis avec Laurent (54 niveaux), calculés avec ce qu'Apex garde
  déjà sur le PC (débriefs, historique des setups, tours / courses partagés, tuto), passé compris. Page `/trophees`
  (bouton « 🏆 TROPHÉES » en haut du tableau de bord, lien dans le menu des pages débrief).
- Compteurs neufs dans `Documents\Apex Radio\trophees.json` (comptés à partir de cette version) : questions à l'ingé,
  courses propres (damier sans contact ni tête-à-queue), relais en équipe, setups partagés (Discord, équipe, site).
- Rôles Discord prévus selon le nombre de trophées : Rookie 3, Pilote 12, Pilote confirmé 25, Pro 40, Légende 54 ;
  rôles à part Vainqueur (1 victoire) et Marathonien (100 h). Chez Laurent (vraies données) : 31 / 54, Pilote confirmé.
- Essayé par Laurent le 24/12 (installé chez lui) : « oui c le cas ».
- Puis (même branche) : case « Envoyer mes trophées (site et rôles Discord) », coupée par défaut ; le site les garde
  (`/api/apex/trophees`), les montre dans « Mon compte » et à côté du pseudo au classement, et les redit à Discord pour les
  rôles liés (`/roles-discord` = adresse de vérification, clés Discord chiffrées, critères : palier, trophées, heures,
  victoires, relais ; bouton des modérateurs pour les envoyer à Discord). Un débrief n'est relu que s'il a changé.
- Site déployé le 24/12 (push sur `main` avec l'accord de Laurent). Discord réglé le même jour : adresse de vérification
  et politique de confidentialité dans l'appli, bot privé (lien d'installation « Aucune ») ajouté au serveur,
  `DISCORD_BOT_TOKEN` collé par Laurent dans Cloudflare, 5 critères envoyés, 7 rôles liés créés
  (Rookie / Pilote / Pilote confirmé / Pro / Légende = palier 1 à 5, Vainqueur = victoires ≥ 1, Marathonien = heures ≥ 100).
  Installé chez Laurent (tuto27) : 31 trophées reçus, rôle Pilote confirmé obtenu par les rôles liés.
- Reste : une version d'Apex avec les trophées et la case (les autres membres en ont besoin pour leurs rôles).
## 23/12/2026 — tuto (branche `decouverte`, installé chez Laurent via `essai-laurent`)
- Tuto en 5 minutes : fenêtre au lancement, carte « Tuto · étape n / N » + overlay par-dessus le jeu, 32 étapes sur LMU
  (30 ailleurs : pas d'ordres de stand). Chaque consigne est une étape : on ne passe que si c'est fait/dit
  (rappel toutes les 30 s, « Pas tout à fait » après une mauvaise phrase, « étape suivante » ou bouton pour passer).
- Réglages à ouvrir, silence / reparle, 6 questions de plus en piste, ordres de stand (LMU), mode setup à la fin.
- Radio normale coupée pendant le tuto, sauf l'urgent et le spotter ; elle revient après les étapes de piste.
- Étape en attente gardée si Apex redémarre ; tuto proposé seulement en FR/EN.
- 23/12 soir, 1er essai complet de Laurent : la course de 5 min s'est finie avant les dernières étapes de piste et le tuto
  restait bloqué au garage. Corrigé : partie piste plus rapide (5 s entre les étapes au lieu de 14, rappel à 20 s,
  départ 10 s), étapes de piste finies au garage après le damier, « où je perds du temps » attend un tour sans tout
  bloquer, « étape suivante » / bouton font toujours avancer.
- 23/12 soir, 2e essai : « lance la course » dit seulement à la fin du garage (plus dans l'accueil) ; « comment je parle »
  (pas « combien ») ; « Répare-le » compte pour « reparle » ; accueil plus dit deux fois ; commandes du tuto
  dans les commandes rapides (avec main : 25 phrases de plus, priorité au jeu pendant Whisper, voix sur casque
  avec plus de marge ; voix-pocket : Estelle / Paul plus forts sans effet radio).
- 23/12 soir, 3e essai (« c'est pas mal du tout ») : après la course, le setup d'abord (Atelier setup, puis « qu'est-ce
  que tu changerais au setup »), puis débrief, comparer, relais, overlays ; une page déjà ouverte (l'atelier qui s'ouvre
  au damier) ne fait plus attendre. Avec main : plantage du bouton radio corrigé, « bips » prononcé « bip », conseil
  setup au garage ; voix-pocket : le spotter parle avec la voix de l'ingé (plus de Siwis à part, demandé par Laurent).
- Puis : au garage, « fais-moi le briefing » au lieu de « quelle météo » (pas de réponse au garage) ; nouvelle étape en
  piste juste après le changement de pneus : « annule le changement de pneus » (montrer qu'Apex sait annuler).
- Reste : traduire les nouvelles phrases (de, es, it, nl, pt) ; nouvel essai de Laurent en vraie course.
- Ménage chez Laurent : 133 anciennes sauvegardes et les archives de mise à jour rangées dans `_a_supprimer`
  (Programs\Apex Radio et Local\Apex Radio), à supprimer quand il veut.
## Pour le CHANGELOG de la prochaine version (le CI exige que le 1er titre soit la VERSION : à poser au moment de la publier)
- 🇫🇷 **Trophées** : 20 trophées bronze, argent et or (tours, heures, courses, victoires, remontadas, circuits, voitures, records…), comptés avec tout ce qu'Apex garde déjà sur ton PC, passé compris. Bouton « 🏆 TROPHÉES » en haut du tableau de bord.
- 🇬🇧 **Trophies**: 20 bronze, silver and gold trophies (laps, hours, races, wins, comebacks, tracks, cars, records…), counted from everything Apex already keeps on your PC, past included. "🏆 TROPHIES" button at the top of the dashboard.
- 🇫🇷 **Rôles Discord automatiques** : coche « Envoyer mes trophées » (⚙️ Réglages → Site Apex Radio) et ton rôle sur le Discord Apex Radio suit tes trophées (Rookie, Pilote, Pilote confirmé, Pro, Légende). Tes trophées s'affichent aussi sur le site.
- 🇬🇧 **Automatic Discord roles**: tick « Send my trophies » (⚙️ Settings → Apex Radio website) and your role on the Apex Radio Discord follows your trophies (Rookie, Pilote, Pilote confirmé, Pro, Légende). Your trophies also show on the website.

## 24/12/2026 — version 1.5.8 publiée (vers 9h30, pour tout le monde)
- Décision de Laurent : publique tout de suite (pas d'accès anticipé), textes validés (« go » à 9h23). `main` avancé sur `version-1.5.8`, workflow Installateur Windows OK (5 min) : release v1.5.8 « latest » (installateur 132 Mo + plugin Stream Deck), annonce #annonces-news envoyée, site redéployé (pages avec les vrais noms des réglages). Paquet Microsoft Store (artefact ApexRadio-Store-1.5.8) envoyé par Laurent à 9h34. Fait aussi : mise à jour OverTake.gg postée (texte validé par Laurent) et fiche passée en version 1.5.8 avec un nouveau petit fichier de liens validé (ApexRadio-1.5.8-overtake.zip : GitHub, Microsoft Store, site, vidéo, Discord), branches voix-pocket, decouverte, site, site-apex, version-1.5.8, ac1, iracing, iracing-v2 supprimées par Laurent (toutes déjà dans main ; seule `main` reste, la version `voix-pocket-1` des fichiers de voix est gardée). Le tuto refait après la dernière correction tournait encore avec l'ancienne version (Apex pas quitté) : étapes de l'arrêt au début et prononciation de « setup » / « débrief » pas encore entendues chez lui.

## 24/12/2026 — version 1.5.8 préparée (branche `version-1.5.8`)
- Contenu = ce qui est installé chez Laurent (`essai-laurent` : main + voix-pocket + decouverte + site-apex) + numéro, CHANGELOG, notes de version FR/EN, PRIVACY.md (site facultatif, voix téléchargées aussi depuis GitHub), pages du site avec les vrais noms des réglages d'Apex. Textes à faire valider par Laurent (notes = annonce Discord automatique). À décider avec lui : accès anticipé d'abord (branche → v1.5.8-test, #accès-anticipé) ou publique tout de suite (main → v1.5.8, #annonces-news) ; puis paquet Microsoft Store par Laurent.
- Tuto refait par Laurent avec Estelle (24/12 matin) : « annule le changement de pneus » ne changeait rien (séance déjà finie, menu des stands figé après le damier) -> étapes de l'arrêt juste après les pneus, l'ingé ne promet plus de corriger le menu après le damier ; « setup » et « débrief » mal dits par Estelle -> respellés pour Pocket. Étape du site sautée chez lui (déjà relié) : normal. Installé (tuto25).
- Pas essayé chez Laurent au moment de la préparation : voix Paul améliorée, partage d'un setup sur le site, carte « Nouveau » et étape 34 du tuto (vues en simulation), liaison par un autre compte, bandeau de plantage en vrai, message « Aucun circuit détecté ».

## 24/12/2026 — site en ligne, Apex relié au site (branche `site-apex`)
- Site en ligne : https://apex-radio.lolotuner.workers.dev (compte Cloudflare de Laurent, Worker `apex-radio`, base D1 `apex-radio`, déployé par Workers Builds à chaque push sur `main`, dossier `/site`). Application Discord « Apex Radio » (redirection `/connexion/retour`). Réglés dans Cloudflare, jamais dans le dépôt : `DISCORD_CLIENT_SECRET` (secret, collé par Laurent) et `ADMIN_IDS` (Laurent modérateur ; `keep_vars` les garde aux déploiements). Connexion Discord essayée par Laurent : OK, 1er inscrit.
- Côté Apex (`siteapex.py`) : ⚙️ Réglages → Site Apex Radio (relier / délier, case « Envoyer mes records perso », désactivée par défaut), atelier → « Partager sur le site » (fichier de `share.setup_file`). Jeton dans `%LOCALAPPDATA%\Apex Radio\site.json` (pas dans Documents). Routes locales `/api/site/*` acceptées seulement depuis ce PC et la page d'Apex (adresse 127.0.0.1, Origin = Host). Records : tours valides sur le sec seulement (pas « | pluie », pas le circuit de démo), jeu d'après la fin du nom du circuit (`(AC EVO)`…, LMU sans rien), numéro de livrée retiré, anciens records LMP2 de LMU → « Oreca 07 », secteurs envoyés seulement s'ils tiennent debout (AMS2 donne un 1er secteur de 0,1 s). Envoi en arrière-plan : au démarrage (30 s), après chaque nouveau record (`laptimes.RECORD_HOOKS`) et toutes les 30 min ; rien en mode démo ; cocher la case renvoie tout (le site ne garde que le meilleur).
- Aussi : `.pill[hidden]` (le bouton « Envoyer à mon équipe » restait visible sans webhook).
- Essayé chez Laurent (24/12 matin) : liaison OK depuis Apex, case cochée, ses records partis (6 jeux). Reste à essayer : partager un setup de l'atelier.
- Pour le faire connaître (Laurent, 24/12) : carte « Nouveau : le site Apex Radio » à l'accueil (jamais en piste ni avec les premiers pas, plus jamais une fois fermée ou relié) et étape 34 à la fin du tuto (branche `decouverte`, dite une fois, sautée si relié ; elle suppose `siteapex.py` : publier `decouverte` avec `site-apex`). À la publication : annonce Discord du site (texte à faire valider).
- Plus tard : rôles Discord automatiques (Linked Roles, trophées) ; Workers Builds « watch paths » `site/*` pour ne pas reconstruire le site à chaque commit Python.

## 23/12/2026 (nuit) — site Apex (branche `site`)
- Laurent veut un site Apex (23/12) : adresse gratuite Cloudflare (`apex-radio.<compte>.workers.dev`), 1re version = accueil + classement des chronos (public) + connexion Discord + partage de setups. Plus tard sur le même site : rôles Discord automatiques (trophées).
- Dossier `site/` : Worker Cloudflare + base D1 (créée au 1er déploiement par wrangler, tables au 1er passage) + pages FR/EN (`public/`). Voir `site/LISEZMOI.md` (réglages, déploiement, adresses qu'Apex appellera). Connexion Discord : droit `identify` seulement, la clé Discord est oubliée tout de suite ; liaison d'Apex sans passer par localhost (Apex tire un secret, ouvre `/relier-apex`, puis demande son jeton toutes les 2-3 s). Empreintes SHA-256 des jetons seulement. Pas d'avatar Discord (l'adresse de leurs images est interdite dans le dépôt par `tests/test_liens_externes.py`).
- Tests : `cd site && npm ci && npm test` (12 tests, dont le parcours complet avec une base D1 en mémoire) ; workflow `site.yml`. Vu dans Chrome (bureau et téléphone) avec des données d'exemple.
- Reste : Laurent crée le compte Cloudflare et l'application Discord (il fait lui-même les comptes et les clés), on déploie ; puis côté Apex : ⚙️ Réglages → Site Apex (relier, « Partager mes meilleurs tours », partager un setup de l'atelier). Les textes du site sont à faire valider par Laurent avant la mise en ligne.

## 23/12/2026 (soir)
- Météo au garage (`questions.weather_garage`) : temps + températures du jeu dès qu'il les donne (`s.connected` et air/piste non nuls), prévisions LMU de la course (ou des qualifs si demandé) lues à la demande (`Weather.session_forecast`), jamais celles de la séance en cours (peuvent dater de la séance d'avant). Rien de nouveau n'interroge le jeu en boucle.
- Bandeau plantage : `previous_crash()` lit la fin du journal d'avant. Fin normale = « Arrêt demandé », « Fenêtre fermée », « Fin normale d'Apex », « Mise à jour : installation ». Pas de bandeau si la session Windows a été rouverte depuis (`_session_start` : heure de lancement de l'Explorateur, sinon GetTickCount64 ; avec le démarrage rapide de Windows le compteur ne repart pas de zéro mais la session est rouverte). Vérifié sur les journaux de Laurent : les 2 plantages (18h10, 19h43) donneraient le bandeau ; 3 soirs sur 4 le journal finit aussi net (PC éteint avec Apex ouvert) : c'est la session rouverte qui évite le faux bandeau ni si Apex a été réinstallé depuis (installateur `CloseApplications=force`). `desktop._closing` : si `SM_SHUTTINGDOWN`, on laisse fermer (avant, la fenêtre cachée annulait la fermeture et retenait l'arrêt du PC). À vérifier chez Laurent : un arrêt du PC avec Apex ouvert ne doit pas afficher le bandeau.
- Plantage (2 fois aujourd'hui, journaux 18h10 et 19h43) : journal coupé net à l'ouverture du micro pendant que la voix parlait.
  Cause : le bip du micro jouait avec `sd.play` (flux global de sounddevice) et fermait le flux de la voix pendant que la voix
  faisait `sd.stop` dans son fil. Chaque son a son propre flux (`voice.play_stream`), verrou `voice.PA_LOCK` autour des
  ouvertures / fermetures (micro compris), `faulthandler` écrit la pile de chaque fil dans le journal en cas de plantage natif.
- Tuto : « bips » lu « bipse » (`_SPELL`) ; au garage après la course, conseil setup de la séance (`questions.SETUP_AFTER`).

## 22/12/2026
- « Tout est chaud » seulement quand pneus (idéal − 12 °C) et freins avant (moitié du seuil, maintenant) le sont vraiment (bb3677a, installé).
- Raccourci volant « cacher / montrer les overlays » (f691a9d, installé).
- Idées du 2/12 déjà faites (vérifié) : Vmax à la demande, carte en plein écran, port de secours du Stream Deck.

## 23/12/2026 — voix Pocket (branche `voix-pocket`)
- **Estelle et Paul : phrases complètes** (`pocket.smooth_fr`, Pocket seulement) : « Attention, les pneus et les freins sont froids », « Ton tour est invalidé », « Le stand est réglé : … », « Le setup course est mis à jour », « Les stands sont ouverts », « Mets le limiteur ! », « Tu restes en piste », « je regarde ce que ça donne » (au lieu de « je réévalue »), positions en toutes lettres (« tu es huitième », « en tête » pour P1, « Le cinquième, X, arrive pour te prendre un tour », « Troisième, tu es sur le podium »). Mesuré sans effet radio (whisper small, 2-3 essais) : Estelle 43 -> 17 % de mots mal compris, Paul 44 -> 36 % sur la 1re série ; « Drapeau jaune devant » et « Voiture à droite » ne font pas mieux : pas changés.
- **Corrigé : `smooth_fr` passait après `spoken()`**, qui change « ! » en « . » et « P8 » en « P 8 » : les règles du 21/12 avec « ! » (« Box, box, tu rentres ! », « C'est libre, plus personne ! ») ou une position (« il est onzième ») ne servaient jamais. `smooth_fr` est maintenant appelé dans `_wav`, avant `spoken()` (test `test_phrases_completes_bien_envoyees_a_pocket`).
- **Spotter avec Estelle / Paul** (même voix que l'ingé) : mesuré 6 fois par phrase et par voix, dans le vrai circuit (`spoken()` compris). Paul disait mal « droite » : « À droite ! » compris 1/6 (« À d'où ? »), « Deux à droite ! » 1/6 ; « À ta droite ! » 6/6, « Deux sur ta droite ! » 5/6. Estelle : 5/6 et 6/6 dans les deux cas. Gauche : « À ta gauche ! » 6/6 et 5/6, « Deux sur ta gauche ! » 6/6 et 6/6. Donc avec Pocket : « À ta gauche / À ta droite / Deux sur ta gauche / Deux sur ta droite ». « Des deux côtés ! » et « C'est libre ! » (6/6) ne changent pas ; la règle du 21/12 « C'est libre, plus personne ! » (4/6 avec Paul) est retirée. Baisser la température (0,1) ne suffit pas (« À droite ! » 3/6 avec Paul). « Deux à gauche / droite » sont aussi préparées d'avance (`_warm`).
- Pour le CHANGELOG : 🇫🇷 **Estelle et Paul plus clairs** : les phrases courtes sont dites en phrases complètes (« Le stand est réglé », « tu es huitième »), et le spotter dit « À ta droite » (Paul disait mal « À droite »). Rien ne change avec Siwis. / 🇬🇧 **Clearer Estelle and Paul** (French): short telegraphic radio calls are now full sentences.

## 21/12/2026
- **Mode découverte** (branche `decouverte`, `decouverte.py`, `tests/test_decouverte.py`) : les 20 étapes du document validé le 18/12, commandes du tuto, case dans Réglages → Annonces, carte « Découvertes n / 20 ». Français / anglais seulement (les phrases à essayer ne sont pas reconnues dans les autres langues). Installé chez Laurent le 21/12 vers 17h25 avec les voix (branche locale voix-pocket + decouverte, sauvegarde `_sauvegarde_avant_decouverte`). Pas encore testé en jeu.
- **1.5.7 lancée le 21/12 vers 16h35** (installateur refait à 16h45 avec le plugin Stream Deck ; paquet Microsoft Store envoyé par Laurent à 16h50) (ac1 + iracing-v2 fusionnées dans main, notes validées par Laurent, avec le mot sur AC EVO). Pas testé en jeu : iRacing (bêta), AC1 (seulement chez AtYpik), plugin Stream Deck fabriqué par l'installateur, recalage des relais. Voix Pocket : PAS dans la 1.5.7 (branche voix-pocket, prévue 1.5.8 accès anticipé). Branches à supprimer par Laurent : ac1, iracing-v2, iracing, test-iracing.
- Essai AC EVO (Brands Hatch Indy) : pas de fausse voiture arrêtée. Corrigé sur main (482fdae, installé) : « Tour invalidé » sur la grille, « combien de toi ». Carte Indy bruitée corrigée le 22/12 (a3ec7d2, installé) : `trackmap.noise` / `dezigzag`, seulement pour les cartes bruitées (Brands Indy 12 → 5 virages, Silverstone National 21 → 5, les 23 autres cartes de Laurent inchangées).
- Essai AC EVO (Brands Hatch Indy) : pas de fausse voiture arrêtée. Corrigé sur main (482fdae, installé) : « Tour invalidé » sur la grille, « combien de toi ». Reste : carte Indy bruitée (zigzags près de la ligne et en haut à gauche) → 12 « virages » au lieu de ~7 ; à revoir (despike + seuil de courbure).
- **Voix Pocket, phrases courtes** (branche voix-pocket) : `pocket.smooth_fr` rallonge les phrases télégraphiques (« Radio active » -> « La radio est active », « Contact, dégâts légers » -> « Petit contact, quelques dégâts légers », « perd une place, P11 » -> « il est onzième »), mesuré avec whisper + effet radio sur les vraies phrases du journal. Le spotter (à gauche / à droite / des deux côtés / libre) parle avec Siwis quand l'ingé est Estelle ou Paul (Pocket les mâche même rallongés) ; Siwis téléchargée sans bruit si absente. Pseudos en capitales (« PAUL ») lus, plus épelés.
- **Branche `voix-pocket` : Estelle et Paul (Pocket TTS, Kyutai) à la place de Jessica et Pierre.** Le modèle français 6 couches (le bon : 3 fois plus rapide que le 24 couches, seul disponible déjà converti) est converti en ONNX par `tools/pocket_export.py` (cache K/V explicite qui grandit, décodeur Mimi d'un coup), poids sortis des constantes (`tools/pocket_to_init.py`) puis `quantize_dynamic` int8 (MatMul) pour flow_main et flow_net ; Mimi reste en fp32. Moteur `pocket.py` (onnxruntime + numpy + tokenizers, pas de PyTorch), états de voix Kyutai en `.npz` float16. Mesuré ici (2 cœurs lents) : « Box box, ce tour » calculé en 0,5 s pour 1,5 s de voix ; whisper comprend tout. `voice.py` : voix `estelle` / `paul` (moteur POCKET), par défaut en français, Jessica / Pierre retirées du choix (licence upmc douteuse) ; repli sur Siwis si le modèle Pocket manque ; `migrate_choice` (Jessica -> Estelle, Pierre -> Paul) avec un message à la radio. Fichiers à joindre à une version de test `voix-pocket-1` du dépôt (≈ 170 Mo, jamais « latest ») : flow_main_int8.onnx, flow_net_int8.onnx, mimi_decoder.onnx, text_embed.npy, tokenizer.json, estelle.npz, paul.npz. Crédits dans THIRD_PARTY_LICENSES. Fichiers fabriqués par le workflow manuel `voix-pocket.yml` (à partir des poids Kyutai, versions fixées) et joints à la pré-version `voix-pocket-1` (21/12, « latest » reste v1.5.6) ; téléchargement vérifié de bout en bout. **Installé chez Laurent le 21/12 (branche voix-pocket).** 1er essai en jeu : « des moments on ne comprend pas ». Mesuré avec whisper sur ses phrases du journal (effet radio) : les chiffres étaient la cause n° 1 (« 39 % » -> « par le 300 ») -> `pocket.words_fr` les écrit en lettres, ainsi que les sigles (WEC -> « ouèc », lettres seules épelées) : 45 % -> 24 % de mots mal compris (Siwis : 18 %). Reste : les phrases très courtes en style télégraphique (« Contact, dégâts légers. », « pneus froids et freins froids ») sont souvent mâchées, même en 24 couches et même dans PyTorch (pas un défaut de la conversion) ; le modèle aime les phrases complètes (« les pneus sont froids » : 0 %).
- **AC EVO : « voiture arrêtée » à chaque tour près des stands** (retour de pilotes AC EVO). AC EVO ne dit pas qui est aux stands (seulement les coordonnées). (1) `acevo` retient les cases de 6 m où TU passes quand tu es aux stands (`pit_cells`) : une voiture là est marquée `pits`. (2) `incidents` (tous les jeux) : une voiture jamais vue rouler depuis 20 s est garée, pas annoncée ; une voiture déjà annoncée arrêtée au même endroit (15 m) n'est plus rappelée à chaque tour. `tests/test_voitures_au_stand.py`. Pas testé en jeu.
- **Plugin Stream Deck livré avec Apex** (Laurent ne savait plus où le télécharger : seulement joint à la v1.5.4). Le workflow Installateur le construit (`npm ci`, `build.mjs`, profils, `streamdeck pack`, étape `continue-on-error`), le met dans `{app}\\streamdeck\\Apex Radio Stream Deck.streamDeckPlugin` et le joint à chaque version (`ApexRadio-StreamDeck-<v>.streamDeckPlugin`). Réglages : bouton « Installer » (`/api/streamdeck` → `install_streamdeck`, ouvre le fichier ; sinon la page des versions). Construit et vérifié sous Linux (5,9 Mo, comme la 0.5.1). Pas encore passé par la CI Windows.

## 20/12/2026
- **Briefing « course de 144 minutes » au lieu de 360** (6 h, journal de Paul) : avant le feu vert, la durée venait de la dernière course sur ce circuit. Le planning des relais activé passe maintenant avant (`FuelBook._planned_min`, dans `briefing` et `need`) ; la correction au feu vert reste. Tests dans `tests/test_course_13_12.py`.
- **Dégâts partout** (demandes d'un pilote) : (1) radio : au contact, Apex dit où la voiture est touchée et son état (« Contact, dégâts légers. Avant gauche, flanc droit. Voiture à 88 %. ») ; « dégâts ? » donne aussi la carrosserie et le %. `overlays.damage_pct`, `damage_where`, `Damage._where_txt`. (2) Tableau de bord : carte « Dégâts » (schéma + liste : zones, crevaisons, roues perdues, aéro et suspensions LMU) ; mode équipier : schéma de la voiture de l'équipier (`team["damage"]`, lu dans telemInfo de la voiture d'équipe). `app.damage_ui`. (3) Overlay pneus : un ressort par coin pour les suspensions LMU (`susp_dmg` mis par `Damage._apply`, gris / orange dès 1 % / rouge dès 15 %, caché si le jeu ne le donne pas) ; les 4 pneus au centre dans le cadre des dégâts (la carrosserie), textes à l'extérieur (Laurent), bloc 360×172.
- **Branche `ac1` : Assetto Corsa (2014) proposé par AtYpik** (patch + zip relus en entier, zip identique au patch, aucun lien ni téléchargement). Patch appliqué sur main sans conflit ; retiré : `diagnostic_ac1.txt` (fichier de test vide), ligne CHANGELOG mise sous la 1.5.6 déjà publiée. Corrigé : détection du jeu par l'API Windows (`raceroom.game_running`) au lieu de lancer `tasklist` toutes les 5 s ; installateur Windows copie `ac1_app` ; overlay dégâts pour ac1 (ordre ACC) ; README-AC1 réécrit (intégré, crédit AtYpik) ; traductions. **Pas testé** : rien sur le vrai jeu chez Laurent (il n'a pas AC1 ?). À faire avant main : version de test pour AtYpik, ligne CHANGELOG avec crédit.
- **Dégâts partout** (demandes d'un pilote) : (1) radio : au contact, Apex dit où la voiture est touchée et son état (« Contact, dégâts légers. Avant gauche, flanc droit. Voiture à 88 %. ») ; « dégâts ? » donne aussi la carrosserie et le %. `overlays.damage_pct`, `damage_where`, `Damage._where_txt`. (2) Tableau de bord : carte « Dégâts » (schéma + liste : zones, crevaisons, roues perdues, aéro et suspensions LMU) ; mode équipier : schéma de la voiture de l'équipier (`team["damage"]`, lu dans telemInfo de la voiture d'équipe). `app.damage_ui`. (3) Overlay pneus : les 4 pneus au centre dans le cadre des dégâts (la carrosserie), textes à l'extérieur (Laurent), bloc 360×172.
- **Overlay pneus : dégâts façon TinyPedal** (demande de Laurent). 8 bords de carrosserie (3 x 3 sans le centre), état général en % au centre ; violet = aileron arrière arraché (`part_off`). Roues retirées du schéma (Laurent : les pneus étaient en double ; crevaison et roue perdue restent sur les grands pneus). **Ordre des zones LMU / rF2 confirmé par le code de TinyPedal** (GPL v3, `lmu_reader.damage_severity`) : mDentSeverity 0 avant, 1 avant gauche, 2 gauche, 3 arrière gauche, 4 arrière, 5 arrière droit, 6 droite, 7 avant droit. `overlays.damage_zones` remet dans l'ordre de l'overlay (ACC / AC EVO et AMS2 / RaceRoom à part).
- **Page Comparer traduite** (retour OverTake, appli en italien avec AMS2 : page entièrement en français). `ui/compare.html` n'avait que FR/EN : il charge maintenant `/api/traductions` comme le mur des stands (`loadTr`), les libellés passent par `T()` (plus de paires en tableau), noms de virages en anglais hors FR. 20 textes traduits en de/es/it/nl/pt. Atelier setup : LMU seulement (fichiers .svm).
- **Overlay pneus : nouvelle voiture** (Laurent : « on dirait une saucisse »). Prototype vu de dessus (aileron avant, ailes, pontons, cockpit, aileron arrière, roues) ; les 8 zones de dégâts colorent la carrosserie (découpe `clipPath`), rien quand c'est intact. **Overlay delta : ligne TOUR** (« 87 / ~114 » en course au temps, « 12 / 30 » au nombre de tours ; RESTE donne alors les tours restants), bloc 300×154. `session_left` donne `lap` et `est`.
- **Installé chez Laurent le 20/12 vers 16h50** (après la 6 h) : les 19 fichiers changés depuis la 1.5.6 (b37ca2e), md5 vérifiés, sauvegarde dans `_sauvegarde_avant_b37ca2e`. Tout le travail des 19 et 20/12 ci-dessous est donc à tester chez lui.
- **Relais : annonces de pilote décalées toute la course** (Laurent + Paul, 6 h Watkins Glen, journaux des deux). (1) Pendant le relais de l'équipier, `Relay.update` ne faisait rien (pas en piste) : chaque Apex ratait les relais de l'autre. Nouveau `Relay._watch` : en mode équipier, il compte les relais de la voiture d'équipe (changement de nom, arrêts en mode pleins), sans rien dire. Le dict `team` (telemetry) donne maintenant `elapsed` et `phase`. (2) Au changement de pilote, nom et arrêt arrivent à quelques secondes d'écart (« Relais 3 » puis « Relais 4 ») : 2 minutes de `SETTLE` après un relais compté. (3) `Relay._resync` : si le pilote au volant ne colle pas au planning pendant 20 s (hors stands), Apex se recale sur le relais prévu pour lui le plus proche (d'après les arrêts en mode pleins) et le dit (« Je recale le planning : relais 5, Paul au volant »). Seulement si deux pilotes du planning ont été vus au volant (hors ligne, nom jamais changé : on suit le planning). Apex lancé en pleine course : recalé tout de suite sur les arrêts. Clé de séance (circuit, « course ») commune aux deux modes. `tests/test_relais_equipier.py`. Pas installé chez Laurent.
- **Mode équipier : « rentre aux stands / repart » en rafale** au changement de pilote : une annonce de chaque au plus toutes les 2 minutes (`TeamWatch`, `_pit_said` gardé même si la voiture change). `tests/test_equipier_rafale.py`.
- **« Hypercar qui arrive derrière, 5 secondes »** 66 fois en LMP2 : une annonce par catégorie plus rapide toutes les 3 minutes au plus (`Traffic.CLASS_EVERY`) ; les « te prend un tour » de ta catégorie ne changent pas. `tests/test_hypercar_derriere.py`.
- **Menu des stands à 41 litres au lieu du plein** (dernier arrêt de Laurent : annonce « 74 litres », menu voulu 41 l / 15 tours, le jeu est resté à 75 l). `Engineer._pit_now` prévoyait un arrêt de plus dès que tours restants + marge dépassaient un plein (28,6 tours pour 28,8) et partageait en deux. Un plein qui suffit : on fait le plein. `tests/test_stand_plein_fin.py`.
- **Overlay pneus : dégâts** (Laurent : on ne voit pas où la voiture est touchée). Petite voiture vue de dessus entre les 4 roues : 8 zones de carrosserie (`snap.dents`, sens des aiguilles d'une montre depuis l'avant, ordre LMU à confirmer en jeu après un choc) en orange (léger) / rouge (gros) ; « CREVAISON » / « ROUE PERDUE » sur la roue. Bloc 340×150. Test dans `tests/test_overlays.py`. Pas installé chez Laurent.
- **Mode équipier : carte et météo du planning des relais** (Laurent, 6 h, relais du coéquipier : carte sans voitures, météo à 0°). `LMUSource._spectator_fill` remplit la météo (scoringInfo) et la position de toutes les voitures (scoring) quand ce n'est pas toi qui roules. Test dans `tests/test_equipier_depart.py`. Pas installé chez Laurent (course en cours).
- **Overlay delta : temps restant de la séance** (Laurent : sans le HUD du jeu, plus de temps restant en qualif et en course). Nouvelle ligne « RESTE » (h:mm:ss, ou « Tour 12 / 30 » au nombre de tours), `overlays.session_left`, bloc delta 300×132. Test dans `tests/test_overlays.py`. Pas installé chez Laurent.
- **Overlay relatif plus juste** (Laurent : chiffres différents de son dashboard) : l'écart était distance × meilleur tour (vitesse constante). Il suit maintenant les temps de passage du tour de référence de `LapTimes.ref` (record, sinon meilleur tour de la séance), mis à l'échelle du meilleur tour de la séance (`overlays._ref_gap`) ; sans référence, comme avant. `tests/test_overlays.py::test_relatif_suit_les_temps_de_passage`. Pas installé chez Laurent.
- **Question pneus plus précise** (retour d'un pilote) : « température des pneus » -> les 4 températures (`tyre_temps`, + « encore froids » / « trop chaud »), « usure des pneus » -> les 4 usures + tours restants (`tyre_wear`) ; « comment sont mes pneus » garde le résumé. Choix selon les mots de la question (`TYRE_TEMP_Q`, `TYRE_WEAR_Q` ; « temps » n'est pas « température »). `tests/test_question_pneus.py`. Traductions de/es/it/nl/pt complétées. Pas installé chez Laurent.
- **Chute d'images/s à chaque phrase** (retour d'un pilote) : Piper créait sa session onnxruntime avec les réglages par défaut (tous les cœurs + attente active). `voice.light_session` : 2 cœurs, 1 inter-op, pas d'attente active (Piper et Kokoro). Mesuré dans le conteneur : phrase calculée en 0,11 s au lieu de 0,59 s. `tests/test_voix_legere.py`. Pas installé chez Laurent (course du 20/12). La priorité « inférieure à la normale » reste écartée (essayée en 1.2.10, le spotter ratait des lectures).

## 19/12/2026
- **Atelier setup : TC Cut et TC Slip réglés en piste repris** dans le fichier APEX (comme TC, ABS, répartition), demande d'un pilote. `behavior.live_controls` + `setups._live` ; 0 accepté pour ces deux-là. `tests/test_setup_reglages_piste.py`. Pas installé chez Laurent. CHANGELOG à la prochaine version.
- **Débrief : arrêts au stand oubliés** (retour d'un pilote, LMU, week-end hors ligne, essais du 19/12 à 7h59 : 2 arrêts avec plein, débrief « 0 arrêt »). Cause vue dans son .json : le jeu ne donne pas de temps aux tours d'entrée et de sortie des stands (tours 9-10 et 38-39 absents), donc ces tours n'étaient pas gardés et l'arrêt disparaissait. Correction : `Recorder._stop_seen` compte les visites dans `data["stops"]` (voie des stands, plein = essence +1 l depuis son plus bas, ou compteur `pit_stops`), une fois par visite ; `stop_count()` pour les résumés (anciens débriefs : tours 🔧). `tests/test_debrief_arrets.py`. Les tours sans temps (stand, tours annulés par le jeu) sont maintenant gardés dans le tableau (« sans temps » / « stand », temps « – », pas comptés dans le meilleur tour ni les moyennes). Pas installé chez Laurent (après dimanche). Ligne CHANGELOG à mettre à la prochaine version.
- **Nouvelles voix choisies par Laurent (19/12)** : moteur Pocket TTS (Kyutai). **Estelle** (CC0, voix française)
  remplace Jessica, **Paul** (VCTK, CC BY 4.0) remplace Pierre. Voix MLS écartées (incompréhensibles). Page d'écoute
  des 20 voix Pocket libres : https://claude.ai/artifact/7GzWkfM5YuaYnxAujaJQP7 (Cosette et Jean exclues : NC).
  Les autres voix = packs Patreon en **accès anticipé** (Pit Wall + Écurie d'abord, puis tout le monde quelques
  semaines après) : pas de verrou (voix libres + appli GPL). Citer les auteurs CC BY dans l'appli. À faire après
  dimanche : poids de l'installateur (version ONNX allégée ? licence à vérifier), test en course sur le PC de Laurent.
- **Licences des voix (vérifié le 19/12)** : Jessica / Pierre (fr_FR-upmc-medium) sont « Finetuned from lessac »,
  et lessac = licence de recherche Blizzard 2013 (recherche seulement) ; Northern (en_GB-northern_english_male)
  très probablement pareil (absente des listes de voix sûres, fiche pas lue). Siwis (CC BY 4.0), LJ, Kristin, John
  (domaine public) OK. Décidé avec Laurent : les remplacer. Semaine prochaine : tester fr_FR-mls-medium (CC BY 4.0,
  plusieurs voix H/F) et Pocket TTS de Kyutai (code MIT, modèle CC BY 4.0, CPU, français, clonage seulement avec
  accord), faire écouter à Laurent, puis migration automatique des joueurs vers la voix la plus proche + message.
  Écartés : Voxtral (CC BY-NC), voix Tjiho (AGPL). Chatterbox (MIT, émotions) : seulement pour fabriquer à l'avance
  des phrases fixes avec émotion, trop lourd en direct.
- Patreon (proposé, à finaliser dans la feuille de route) : Paddock 3 € = rôle, remerciements, votes, coulisses ;
  Pit Wall 6 € = + avant-premières, personnalités d'ingé, voix en plus ; Écurie 12 € = + suggestions prioritaires,
  analyse perso (à la main pour commencer, puis le système d'analyse automatique quand il existera).
- Réglages en anglais : les menus déroulants (coach, push-to-talk, reconnaissance, ton, annonces, encouragements,
  couleur, lancement LMU) restaient en français : remplis au chargement avec LANG = « fr » avant la réponse du
  serveur. Les options gardent leur paire (data-trf / data-tre) et `applyLang` les retraduit (retour OverTake, 19/12).
- Correction : Northern n'est PAS concernée (« Finetuned from the rdh base model … CC0 ») : seules Jessica / Pierre.
- Branche `iracing-v2` (iRacing sur la 1.5.6) et document « Mode découverte et dialogues » validé par Laurent
  (https://claude.ai/artifact/GyrEGd8WGXESAoyRfELyMz) : à coder la semaine prochaine.
## 18/12/2026 (soir) — branche `iracing-v2`
- iRacing remis sur la 1.5.6 : fusion de `iracing` dans main (conflits résolus en gardant tout : ACC, rF2 ET iRacing
  dans les listes de jeux, spotter « libre » de main + « deux à gauche / à droite » d'iRacing). Corrigé au passage :
  en mode bips, « left2 » / « right2 » ne sonnaient d'aucun côté (3 bips du bon côté maintenant). Traductions
  reprises de la branche. Tests OK. PAS TESTÉ EN JEU : à sortir en version de test Patreon (branche → `v<VERSION>-test`,
  annonce #accès-anticipé) quand Laurent donne le feu vert. `iracing` (ancienne) peut être supprimée après.
- Document à faire valider par Laurent : « Apex Radio — Mode découverte et dialogues (à valider) »
  (https://claude.ai/artifact/GyrEGd8WGXESAoyRfELyMz) : 20 étapes, commandes, dialogues, questions.

## 18/12/2026
- **1.5.6 PUBLIÉE le 18/12 vers 16h15** (release v1.5.6, ApexRadio-Setup-1.5.6.exe, annonce Discord partie). Le module
  rF2 a été compilé dans l'installateur (256 512 octets dans build/app/plugins/rf2). Reste : mise à jour OverTake.gg
  (texte à valider par Laurent), paquet Microsoft Store si Laurent le veut.
- Volume de la radio : la barre descend à 0,1 (avant 0,6) pour un joueur aux oreilles sensibles. Sous 0,6 le son
  de radio reste le même, juste plus bas, clics de micro compris (`voice.quiet_gain`) ; aussi sans effet radio
  (`_quieter`, avant le volume ne jouait pas du tout sans l'effet). Au-dessus de 0,6 rien ne change. `tests/test_volume_bas.py`.
- Débrief : section « Pneus » (demande d'un pilote d'endurance qui pousse les pneus au max). Par tour : usure
  (% restant), température moyenne et max, pression, freins max, par roue (mesurés en piste hors stand,
  `Recorder._tyre_sample`, clé `ty` du tour). Résumé par relais (nouveau relais = l'usure remonte ; sans usure,
  après le tour d'entrée au stand) : usure à la fin et par tour, température moyenne. Rose au-dessus de idéal + 15°.
  Les débriefs sont réécrits à chaque tour : consultables pendant la session. `tests/test_debrief_pneus.py`.
- **rFactor 2 TESTÉ EN JEU par Laurent le 18/12** (Indianapolis, Nissan GT500) : détection, module auto, lecture
  rapide 30-45/s, voiture, piste, pneus, spotter, drapeau bleu, carte, tours et débrief (avec pneus) OK.
  Corrigé : freins en kelvins dans rF2 aussi (on ajoutait 273 : 1 000 °C affichés). Volant Moza : à configurer
  dans rF2 (Settings → Controls), rien à voir avec Apex. À surveiller : hauteurs de caisse négatives dans le journal
  (« sol mini AVG -28 mm ») : rF2 ne les compte peut-être pas comme LMU, ne pas en tirer de conseil suspension.
- Réglages, overlays « Dans OBS » : la liste des adresses était vide (fonction `obsList` collée par erreur dans
  `applyLang`, jamais appelée en français). Remise à côté de `vrList`.

## 17/12/2026 (soir)
- Page Relais, « Préparer la course » en 3 étapes : ① la course (nom, date, heure de début, durée, essais / qualif / attente),
  ② les pilotes et une **grille d'indisponibilités** (une case = 30 min de l'heure de début à l'arrivée, clic ou glisser :
  grise = pas dispo ; écrit le même texte « 12:00-13:00 » qu'avant dans `unavail`), ③ les relais + résumé
  « 7 relais : 6 × 55 min + 1 × 30 min ». Pneus et heure dans le jeu repliés dans « Réglages avancés ». Case « Activer » à côté d'Enregistrer.
- Heure de début tapée « heure de chez moi » ou « heure UTC (Race Control…) » : convertie à l'enregistrement
  (`relais.from_utc`, `start_utc` dans `clean()`, une seule fois). Race Control n'a pas d'API publique et LMU interdit
  les outils qui s'y connectent à la place du joueur (annonce du 04/11/2026, bannissements d'IP) : pas d'import automatique.
- Fusionné sur main et installé chez Laurent le 17/12 au soir : il prépare avec son endurance du 20/12 (6h Watkins).
  Version publique 1.5.6 prévue le 18 ou 19/12 si son test est bon. À mettre dans le CHANGELOG.
- Conseils de pilotage plus variés (retour de Laurent) : `reflap._advice` a 3 à 5 formulations par conseil
  (`RefLap._pick` : jamais une des 2 dernières) ; `behavior` « Conseil / Mon conseil / Petit conseil ».
  Toutes gardent « Virage N : » ou « conseil » pour que `sobriete` les coupe toujours en course
  (`tests/test_conseils_varies.py`).
- Conseils virage dits AVANT le virage, au tour suivant (retour d'un joueur : dit juste après, il arrivait 2 virages
  plus loin, et « virage 5 » ne parle à personne) : `RefLap.cue`, `_say_cue` → « Prochain virage : … » à la sortie
  du virage d'avant ou 12 s avant (`CUE_LEAD`), abandonné à moins de 3 s (`CUE_MIN`) ; chicane : « Au virage d'après : ».
  `sobriete._TECH` reconnaît ces débuts dans les 7 langues. PAS TESTÉ EN JEU (`tests/test_conseil_avant_virage.py`).
- Overlay « inputs » + tour de référence (demande de Laurent) : en pointillés, gaz / frein / volant du tour avec qui
  on se compare, pris au même endroit du circuit (position `f` de la lecture rapide). Référence = celle que la page
  Comparer propose d'office : le plus rapide des tours importés (pilote + chrono affichés), sinon ton record.
  `/api/ovref` → `overlays.ref_inputs` (relu toutes les 5 s), `&ref=0` dans l'adresse OBS pour le cacher.
  PAS TESTÉ EN JEU (`tests/test_overlay_reference.py`).
- À FAIRE (validé par Laurent le 17/12, semaine prochaine, pas dans la 1.5.6, prendre le temps de bien faire) :
  **mode découverte / tuto vocal**. Chaque fonction présentée une fois au bon moment (garage, essais, avant course,
  fin de séance), « essaie : dis … » puis confirmation, rien de dit si le pilote l'utilise déjà, rien en course sauf
  l'indispensable avant le départ, « qu'est-ce que tu sais faire ? » / « arrête le tuto », liste « Découvertes N / 20 »
  sur le tableau de bord, activé d'office pour les nouveaux. D'abord : liste des étapes et des phrases à faire valider par Laurent.
- Semaine prochaine, avec Laurent : **feuille de route publique** (ROADMAP.md sur GitHub + message épinglé
  #annonces-news), sans dates (En cours / Bientôt / Plus tard), rien de non décidé (pas le service payant), avec une
  vraie partie exclusive Patreon. Premier jet fait le 17/12 (nouveautés 1.5.6 : RaceRoom, ACC, rF2 si son test passe,
  bips, overlay inputs + référence, relais, conseils avant le virage). À valider par Laurent avant publication.
- Idées de Laurent (17/12) : **dialogues plus naturels** (« salut », « ça va ? », « merci », bravo après une victoire,
  plusieurs réponses, selon le moment) ; **intonation** (débit selon l'urgence, pauses ; voix plus expressive à
  chercher : français, légère, licence sans restriction commerciale) ; **exclusivités Patreon** possibles sans aller
  contre la GPL : personnalités d'ingé, voix en plus (si licence OK), pseudo du pilote, avant-premières.
- APRÈS le mode découverte (demandé par Laurent le 17/12) : étude d'un **service payant d'analyse de pilotage**.
  Un site où le pilote envoie sa course (fichier Apex) ou une vidéo, analysé par une IA, rapport de conseils.
  À chiffrer : coût par mois (hébergement, IA par analyse, stockage, vidéo, paiement, RGPD) selon le nombre
  d'abonnés, puis tarif. Le code d'Apex reste GPL et gratuit, le service peut être payant. Concurrence : Coach Dave
  Delta, Track Titan, Trophi.

## 16-17/12/2026
- Spotter en bips (réglage Annonces → « Spotter : la voix ou des bips », bouton Écouter) : 2 bips dans l'oreille du côté de la voiture, 3 bips aigus des deux côtés, rien quand c'est libre (le silence = libre) ; joué sur un flux à part (ne coupe pas la voix).
- Atelier setup : « ou dans un autre fichier » (APEX <nom>.svm, nom proposé « … Essai N », le fichier APEX habituel et ses versions ne bougent pas) ; « Conseils mis de côté » : les propositions pas cochées sont gardées (sens du changement + raison), recalculées sur le setup en cours, à appliquer plus tard ou oublier.
- Overlays : nouveau look de Laurent (fond bleu nuit, compteur, barres GAZ/FREIN, température des freins) fusionné avec ce qu'il avait effacé (secteurs jaunes de la carte, mode VR) ; compteur TC / ABS / CUT / BB ; usure cachée en ACC / AC EVO. Nouveau bloc « inputs » (courbes gaz / frein / volant 5 s). Overlays dans OBS : /ov?b=<bloc>&obs=1 (source Navigateur, fond transparent), adresses à copier dans Réglages.
- rF2 : l'installateur compile le module (plugins/rf2/source) dans plugins\\rf2 de l'appli ; au démarrage, Apex le copie dans rFactor 2\\Bin64\\Plugins s'il est absent (jamais remplacé) et l'active dans CustomPluginVariables.JSON (sauvegarde .avant_apex). Pas encore passé par une vraie fabrication de l'installateur ni testé en jeu (Laurent doit installer rF2).
- Compte GitHub ApexRadio bloqué du 15/12 14h45 au 17/12 : un README ajouté (module rF2, The Iron Wolf) contenait un lien .zip MediaFire. Lien retiré par Laurent sur le site, compte débloqué par le support. README du module remplacé par une courte notice. Nouveau test `tests/test_liens_externes.py` : refuse tout lien de téléchargement hors de GitHub (sites de partage, .zip/.exe/.msi/.msix/.7z/.rar), sauf une petite liste officielle.
- Pendant le blocage (installés chez Laurent par copie directe) : Comparer range un tour importé avec MES tours du même circuit (autre livrée) ; atelier setup : une proposition qui revient n'est plus décochée toute seule.
- Mot de passe GitHub changé, passkey ajoutée. À faire : passer ApexRadio en organisation GitHub, 2e source de mises à jour.

## 15/12/2026
- **rFactor 2** ajouté (`rf2.py`) : réutilise LMUSource sur les données du module rFactor2SharedMemoryMapPlugin64.dll (The Iron Wolf), structures vendor/pyRfactor2SharedMemory (MIT). Le module n'est PAS fourni : Apex dit dans le journal s'il manque. Décision en attente (Laurent) : l'inclure dans Apex et l'installer automatiquement. Pas encore testé en jeu.
- Spotter : « c'est libre » seulement après une voiture restée à côté 2,5 s ou après « des deux côtés » (Laurent : encore trop de « libre » après chaque dépassement rapide).
- ACC broadcasting testé chez Laurent : OK (« P1, Stolz, 0,2 s devant », P3 Vanthoor, noms, gagné 16 places). ACC prêt pour la 1.5.6. Corrigé : « est-ce que tu vois du sous-virage ou du survirage ? » pris pour un ressenti du pilote -> résumé des mesures.
- ACC : classement complet par l'API broadcasting (`acc_broadcast.py`, UDP local, broadcasting.json ; si port 0 Apex le règle à 9000/« asd », relancer ACC). Donne place, nom, tours, chronos de chaque voiture et la phase de la séance. À tester chez Laurent.
- 1er essai ACC (Watkins Glen, Nissan GT-R GT3, course 30 min IA) : détecté, essence/conso, records, positions, drapeaux jaunes, carte, spotter OK. Corrigé : classement des autres (écart P1) recalé sur la place du jeu (tolérance 3), essence à 0 en quittant la course (« box box »). Confirmé par Laurent : spotter du bon côté, départ en fond de grille (« gagné 16 places » juste). Reste à vérifier : « écart P1 » après la correction.
- **ACC (Assetto Corsa Competizione)** ajouté (`acc.py`, mémoire partagée acpmf_*, programme AC2-Win64-Shipping.exe) : même méthode qu'AC EVO pour les autres voitures (tracé appris), écarts devant/derrière donnés par ACC. À tester chez Laurent : spotter gauche/droite (axe x inversé comme AC EVO ?), départ (drapeau vert), seuils de dégâts (journal « ACC dégâts »).
- 3e essai RaceRoom (course 10 min, DMD P20, Algarve) : chrono enregistré (records + laps r3e_…), conso et « essence bonne jusqu'à l'arrivée », écarts justes, positions, tours invalidés justes. Corrigé : « Tu es en P1 » (catégorie RaceRoom « P1 », pas la position) -> « Tu es en catégorie P1, sur la DMD P20 ». RaceRoom OK pour la 1.5.6.
- 2e essai RaceRoom (course de 6 min) : usure des pneus dans le bon sens (98 % = presque neufs), essence OK. Corrigé : tour « invalidé » annoncé pendant le tour de formation ; « P5 n'est pas dans le même tour » au 1er tour (pas encore de chrono de référence -> estimé sur le tour en cours ; message « il me faut un tour complet »).
- Spotter : « c'est libre » dit 1 s plus tard et seulement si personne n'arrive entre-temps (`CLEAR_SAY`) : plus de « libre » entre chaque voiture d'un train qui double (retour de Laurent, LMU et RaceRoom).
- 1er essai RaceRoom (Algarve) : lecture OK (version 3.6), carte enregistrée, même sens que la carte LMU (vérifié : juste
  tournée, pas inversée) -> `_xz` bon. Corrigé : Apex passait de RaceRoom à LMU dans les menus (le temps de simulation
  ne bouge plus) -> `alive()` regarde aussi si RRRE64.exe tourne. Aucun tour enregistré (séance courte ?).

## 14/12/2026
- **iRacing repris** (branche `iracing`, depuis main) : `iracing.py` de `test-iracing` (test v8 du 23/11, testé en course le
  18/11, pas de retour sur la v8), spotter « à gauche / à droite » donné par le jeu (+ « deux à gauche »), Caution et
  PaceCar (neutralisations, free pass, wave-around, relance), limite de vitesse des stands, arrêt réglé à la voix par les
  ordres du SDK (essence, pneus), lanceur iRacingUI.exe. Pas repris : `quiet_race` / `fixed_setup` de behavior.
  `test-iracing` (ancienne) peut être supprimée une fois `iracing` fusionnée.
- **RaceRoom** (nouveau jeu) : `raceroom.py` (R3ESource), structures générées depuis l'API officielle (`vendor/r3e/r3e.h`,
  domaine public, `tools/r3e_gen.py`), noms des voitures / catégories (`r3e_names.json`). Choix du jeu « RaceRoom »
  (lancement Steam 211500). Pas de menu des stands ni de météo. À vérifier au 1er essai : sens gauche/droite du spotter
  (`_xz`), usure des pneus (1 = neuf ?), temps de secteur cumulés, dégâts (1 = intact). NON TESTÉ en jeu.
- Essais du 14/12 (LMP2, en ligne) : « Crevaison » dite 2 fois de suite (le jeu montre la crevaison par à-coups) -> une fois par roue jusqu'au prochain passage au stand (`Damage.flat_said`).
- Overlay « carte » : les 3 secteurs (points de séparation) et le secteur sous drapeau jaune en jaune (tout en FCY),
  comme sur le tableau de bord et le pitwall qui l'avaient déjà (`overlays.yellow_sectors`, clé `ysec`).
- Radar AMS2 : cap de chaque voiture (mOrientations[i][1]) avec correspondance apprise sur ton déplacement (sens +
  décalage, `Radar._yaw_learn`) ; AC EVO et AMS2 : identifiants des voitures -> flèches « arrive vite ». NON TESTÉ en jeu.
- Phrases non comprises (journaux) : « prépare mon pizzerie / hypite » = pit stop, « mets le plat » = plein (FIXES) ;
  écart de plus d'un tour dit en tours, et pas de comparaison de rythme quand un des tours est anormal (> 12 %).
- Demande d'un joueur : « je perds l'avant / l'arrière au freinage / au milieu / en sortie » -> `behavior.driver_report(kind, where)`
  avec `feel_phase` et `FEEL_TIPS` : verdict pilotage ou réglage (1-2 virages vus = pilotage, 3+ = réglage),
  conseil de pilotage, réglage en course (répartition, TC) et au garage. Exemples dans la page Aide.

## 13/12/2026
- **Version 1.5.5** publiée (validée par Laurent après sa course test : retour de force OK, bouton radio OK).
- Journal d'un joueur (Seïïf, Valkyrie, en ligne, 1.5.4) : « mets le ratio à 0,96 et 100 % de VE » (`ratio_command`,
  `RATIO_SET`, `PitCrew.ratio_force`), EV mal entendu (« mais levé à 100 % », « mon nevet »), « mets-moi le plan » = plein,
  « A nul » = annule, « il y a du trafic ? » (`Traffic.info`), « Pneus mixtes » n'est plus pris pour un train de pneus.
- Course test 13/12 soir (Peugeot 9X8, Watkins, 15 min, victoire) : bouton radio OK avec joyin. Corrigé : briefing avec la durée
  de la course précédente (144 min) -> correction au feu vert ; « damier » écrit 30 fois ; menu des stands tenté après le
  damier ; calibration du ratio ratée sur la grille (énergie pas encore donnée) ; « quel est mon ratio ? » (`RATIO_INFO`).
- Plein / EV : « mets-moi le plein », « le plein en EV », « plein d'énergie », « mets 80 % d'EV » compris (vu en stream, Hypercar).
- Joyin testé chez Laurent : « lecture partagée, 1 périphérique » (frein à main) ; la base Moza n'apparaît pas (éteinte ?).
- Fuel ratio (Hypercars, GT3) : `PitCrew._calibrate` note essence / énergie / ratio au départ d'un relais avec le plein
  (garage, grille, arrêt avec essence) ; `ratio_target` : sur un plein d'énergie, l'essence dure 0,2 à 0,5 tour de plus
  que l'énergie (retour joueur : 0,5 tour maxi) ; réglé avec l'énergie au moment de préparer les stands. Option `no_fuel_ratio`. NON TESTÉ en jeu.
- « Annule le changement des pneus » / « annule les pneus » = on garde les pneus (avant : rien, ou retour au plan). Vu en stream.
- Retour de force perdu (signalé par un joueur) : SDL ouvre les volants DirectInput en DISCL_EXCLUSIVE|DISCL_BACKGROUND
  (vérifié dans SDL 2.30). Sous Windows, les boutons sont maintenant lus par Raw Input partagé (`joyin.py`),
  repli SDL si Raw Input échoue. Anciens réglages gardés (VID/PID du guid SDL). PAS ENCORE TESTÉ sur un vrai volant.
- Pitwall : s'ouvre dans la fenêtre Apex (bouton « ← Tableau de bord ») ; bouton « ↗ Ouvrir à part » pour un 2e écran.
- Stratégie à la voix (`questions.strategy_command`, `Engineer.save_mode`) : « on économise / un arrêt de moins »
  (vise l'arrêt de moins si l'économie reste ≤ 12 %), « on pousse / pas d'économie » (jamais d'économie),
  « on fait N arrêts », « stratégie automatique ». Dans la page Aide. Compris en FR et EN seulement.
- Voiture arrêtée : annoncée seulement à 3 virages ou moins (`MAX_CORNERS`), ~20 annonces par course avant ; dans un
  drapeau jaune plus loin : « voiture arrêtée plus loin ».
- Voix : « la voix fait robotique, Crew Chief est mieux » (Crew Chief = phrases enregistrées par un humain). Laurent
  garde Siwis. Ajouts : case **Effet radio** (⚙️ Ingénieur, `radio_fx`, cochée par défaut = comme avant) ; voix
  anglaises **Michael / Emma (Kokoro)** : Kokoro-82M (Apache 2.0) en ONNX (`voice.KokoroEngine`), sans nouvelle
  dépendance (onnxruntime de Piper, phonèmes par l'espeak-ng de Piper, vocabulaire `kokoro_vocab.json`), modèle
  ~350 Mo téléchargé depuis GitHub (kokoro-onnx) au choix de la voix. PAS TESTÉ SOUS WINDOWS (vitesse sur son PC,
  téléchargement) — testé dans le conteneur Linux (rendu OK, ~0,7 × temps réel sur 2 cœurs).
- Course du 13/12 (Watkins, en ligne, P8, +5 places) : briefing disait « course de 2 minutes » (compte à rebours de la
  grille) → le temps restant n'est cru qu'à partir de 5 min, comme need(). Menu des stands : « je n'ai pas réussi à
  régler » sur TIRES puis RL/RR TIRE → comparaison par TEXTE du choix (la liste des choix peut changer), TIRES ignorée
  si les 4 roues sont bonnes, journal « voulu / lu », et message précis « le jeu refuse les pneus neufs sur l'arrière ».
  À confirmer au prochain arrêt avec pneus (journal). Records par voiture : OK (« LMP2 | Oreca 07 »).
  Laurent : le menu avait des PNEUS PLUIE à l'arrière (corrigé à la main). Hypothèse : après l'écriture de TIRES, LMU
  refait la liste de chaque roue et le même numéro devient « Neuf Mouillé ». → 2e écriture par le TEXTE du choix
  (`_fix_by_text`), et filet : jamais de pluie non demandée (remis à « Aucun changement »). Test qui reproduit.
  Stratégie : au feu vert le jeu donnait 144 min (85 tours), damier au tour 62 (~1 h 45) : Apex a planifié 3 arrêts
  (2 faits, 3e préparé à l'arrivée). Journal : « Course : feu vert, temps restant lu… » et « damier … min après le
  départ » pour comprendre. Laurent : la course faisait bien 2 h 24 (85 tours), sa voiture a cassé au tour 62 ; un
  coéquipier a fait 2 arrêts. → strategy.GO_SAVE = 6 % : si un arrêt de moins ne demande qu'une petite économie, Apex
  VISE l'arrêt de moins (plein à chaque arrêt, « On vise 2 arrêts au lieu de 3 : économise 0,15 litre par tour »),
  le plan se recalcule chaque tour (l'arrêt revient si l'économie n'est pas tenue). Briefing aussi. Économie dite
  arrondie au-dessus au 0,05 (0,148 était dit « 0,1 »). Option `no_save_strategy` (pas encore dans l'interface).
- **Mode pitwall** (`pitwall.py`, `ui/pitwall.html`, `/pitwall`, `/api/pitwall`, bouton PITWALL du tableau de bord, de la
  vue téléphone et des pages) : écran d'ingénieur pour un 2e écran / tablette. À gauche ta voiture (appel BOX, position,
  tour, écarts avec tendance, chronos et secteurs, essence/énergie et stratégie complète, pneus temp/usure/pression/freins,
  relais, dégâts, limites de piste, pénalité). Au centre la carte (toutes les voitures par catégorie, jaunes, incidents),
  la météo à venir et la radio. À droite le classement détaillé (ma catégorie / toutes) : position générale et catégorie,
  tours, écart au leader, intervalle, écart avec toi + tendance sur 3 tours, dernier / meilleur (violet) / rythme
  (3 tours propres), arrêts, tours depuis l'arrêt, stands, abandon, « perd du temps ». Démo complétée (écarts, arrêts).
  PAS TESTÉ EN JEU (les écarts viennent de mTimeBehindLeader / mLapsBehindLeader). À mettre dans le CHANGELOG.
- Atelier setup, dernière étape (`suspension.py` → `Behavior.setup_findings()` → `Workshop.propose`) : sur les 3 derniers
  tours propres, par essieu, au moins 2 fois par tour : chocs sur les vibreurs → compression rapide −1 ; roue qui décolle
  juste après un choc (charge < 300 N) → détente rapide −1 ; suspension bloquée au même maxi et chocs en butée, sans fond
  plat qui touche → butée (PackerSetting) −1. Journal : « vibreurs AV/AR », « décolle », « sur butée % », « conseils ».
  Le relevé de Laurent (Oreca, Watkins) n'en déclenche aucun. Radiateurs selon la température moteur : déjà fait.
  PAS TESTÉ EN JEU (seuils à confirmer avec des relevés). À mettre dans le CHANGELOG.
- Page **« Que puis-je demander ? »** (`aide.py`, `/aide`, bouton ❓ AIDE du tableau de bord et des pages) : exemples de
  phrases par thème (tous vérifiés compris par `tests/test_aide.py`). « Aide » à la radio donne maintenant de vrais
  exemples. « J'ai assez pour finir ? » (sans dire « essence ») compris. À mettre dans le CHANGELOG.
- Voiture arrêtée / hors piste dite **en virages par rapport à toi** (idée d'un joueur en stream) : « au prochain virage »,
  « dans 2 virages », « juste devant toi, avant le prochain virage », « après 2 virages », + le nom du virage s'il en a un
  (« dans 2 virages, aux Esses »), plus jamais le numéro. Sans carte apprise : comme avant. À mettre dans le CHANGELOG.
- Records et tour de référence **par voiture** (clé « circuit | catégorie | modèle », modèle = `mVehicleModel` de LMU) :
  une voiture jamais conduite sur ce circuit n'est plus comparée au record fait avec une autre de la même catégorie
  (remarque d'un joueur, Ferrari au Mans). Un ancien record « circuit | catégorie » est repris seulement s'il a été fait
  avec la même voiture (`car` identique), avec son tour de référence. À mettre dans le CHANGELOG.

## 12/12/2026
- Overlay **Radar** (`radar.py`, bloc « radar » des overlays), inspiré de celui de TinyPedal, demandé par des joueurs :
  vue de dessus des voitures à moins de 20/30/50 m, chacune tournée dans son vrai sens (LMU : `mOri` de chaque voiture),
  couleur de la catégorie et position dans la catégorie, barre rose sur le côté quand une voiture est à ta hauteur
  (pâle = proche, vive = collée), flèches roses derrière une voiture qui arrive vite (> 4 m/s), caché quand personne
  n'est proche. Réglages : distance, étiquette (position / rien), couleurs (catégorie / « danger »), cacher.
  Garde-fou : le sens lu dans le jeu est comparé à ton déplacement (normal / à l'envers / miroir).
  AC EVO / AMS2 : positions seulement, voitures dessinées dans ton sens. Pas encore testé en jeu. À mettre dans le CHANGELOG.

## 11/12/2026
- **1.5.4 publiée** : overlays en jeu, radio sobre (`sobriete.py`), Watkins Glen et Indianapolis, free roam AC EVO, nouveau logo.
  Plugin Stream Deck 0.5.1 (nouveau logo) joint à la release ; sur l'Elgato Marketplace, en attente de la vidéo de démo
  demandée par Elgato (à envoyer à maker@elgato.com, puis nouvelle soumission dans le Maker Console).
- Fiche 7 : le relevé dit maintenant la part du tour où la garde au sol avant est à 0 et la garde au sol de chaque roue (11/12), à relire après une séance LMU.
- 12/12 (journal d'un joueur) : dégâts donnés en % (aéro, suspensions) quand on les demande ; plus de « 4 pneus neufs » promis quand le menu n'en propose plus. Arrêt avant le tour prévu : menu des stands réajusté à l'entrée de la voie des stands (essence/énergie pour un arrêt maintenant), et réponse à « si je rentre maintenant ». Pas encore testé en jeu. À mettre dans le CHANGELOG.
- À faire : fiche 7 (suite selon ce relevé). Page Comparer (volant, trajectoires), frise des relais (ligne « maintenant ») et mur des stands : déjà faits (vérifié le 11/12). Relais à la souris dans la frise (11/12) : poignée blanche au bout de chaque relais, pleins ou minutes par relais (`stint_tanks` / `stint_mins`), la radio s'y tient en course. Pas encore testé en vraie endurance. Heure dans le jeu (LMU, mTimeOfDay) à côté de l'heure réelle : vitesse du temps mesurée en course, nuits en jeu dans la frise. Pilote choisi par relais (doubles / triples relais, `stint_drivers`), temps de roulage par pilote et trains de pneus T1… et Q (qualifs), choisis par relais ou automatiques (nouveau train au changement de pilote, max N relais), pneus de secours, utilisation des trains, partage Discord avec heures en jeu et trains (planning 24 h du Mans de Cédric / Brice / Steeve reproduit à l'identique). À mettre dans le CHANGELOG à la prochaine version.

## 01/12/2026
- Dernière version publiée : **1.5.2**.
- Outils de qualité (phase 0), en deux PR empilées :
  1. `chore/pyproject-justfile` : pyproject + uv, justfile, premier test, CI ; ruff prévient sans bloquer.
  2. `chore/ruff-blocking` (part de la 1) : corrections ruff, formatage de tout le code, ruff bloquant, hooks Claude.
     Le formatage touche 46 fichiers : fusionner vite, avant d'autres gros changements.
- Branches distantes avec du travail pas fusionné sur main :
  - `test-iracing` (33 commits) : à reformater (`just fmt`) avant de la fusionner, pour éviter les conflits.
  - `apercus` (2), `test-1.2.3` (2), `test-acevo` (1) : à fusionner ou supprimer.
  - Toutes les autres branches `test-*`, `v1.*`, `voix-*`, `correctif-*` sont déjà dans main : supprimables.
- À confirmer par Laurent (reste à faire noté le 14/11, peut-être déjà fait) : course de test des touches Stream Deck
  Voiture/Aides/Tchat, durée du démarreur (1,5 s), dossier Caméras du profil.
