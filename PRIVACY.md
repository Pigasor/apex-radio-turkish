# Politique de confidentialité — Apex Radio

*Dernière mise à jour : 24 décembre 2026*

Apex Radio est un ingénieur de course vocal pour les jeux de course sur PC (Le Mans Ultimate, Assetto Corsa EVO, Assetto Corsa, Automobilista 2, Assetto Corsa Competizione, RaceRoom, rFactor 2, iRacing). Cette page explique quelles données l'application utilise et ce qu'elle en fait.

## En résumé

- **Sans action de ta part, Apex Radio ne collecte aucune donnée personnelle** et n'envoie rien à ses développeurs. Pas de publicité, pas de mesure d'audience, pas de traceur.
- Tout fonctionne **sur ton PC**. Aucun compte n'est obligatoire.
- Le **site Apex Radio** (classement des chronos, partage de setups) est **facultatif** : il ne reçoit quelque chose que si tu relies ton compte et que tu choisis de partager.

## Le micro

Quand tu appuies sur le bouton radio, Apex Radio écoute ta voix pour comprendre ta question. **La reconnaissance vocale se fait entièrement sur ton PC** : le son n'est envoyé nulle part. Les 30 dernières questions (son et texte) sont gardées sur ton PC, dans `%LOCALAPPDATA%\Apex Radio\questions`, pour t'aider en cas de souci. Tu peux les effacer quand tu veux.

## Les données du jeu

Apex Radio lit les informations que le jeu partage sur ton PC (vitesse, essence, pneus, positions, noms des pilotes de la séance…). Elles servent aux annonces de l'ingénieur et restent sur ton PC. Seuls tes records perso peuvent partir vers le site Apex Radio, si tu le choisis (voir plus bas).

## Ce qui est enregistré sur ton PC

Tes réglages, records, débriefs, setups et journaux sont enregistrés dans `Documents\Apex Radio` et `%LOCALAPPDATA%\Apex Radio`. Rien n'est envoyé ailleurs, sauf ce que tu choisis de partager (Discord, site Apex Radio).

## Site Apex Radio (facultatif)

Si tu relies Apex au site Apex Radio (https://apex-radio.lolotuner.workers.dev, dans ⚙️ Réglages → Site Apex Radio), tu te connectes sur le site avec ton compte Discord. Le site garde ton identifiant Discord et ton pseudo, pas ton e-mail ni tes messages. Ensuite, Apex envoie au site :

- **tes records perso**, seulement si tu coches « Envoyer mes records perso au classement » : jeu, circuit, voiture, catégorie, temps du tour et des secteurs, date et version d'Apex (tes meilleurs tours valides, sur le sec) ;
- **ton meilleur tour de la semaine au défi**, avec la même case : sur le circuit et dans la catégorie du défi de la semaine, ton meilleur tour valide sur le sec (voiture, temps du tour et des secteurs, date). Apex lit aussi le défi en cours sur le site (même sans compte relié) ;
- **un setup**, seulement quand tu cliques sur « Partager sur le site » ;
- **tes trophées**, seulement si tu coches « Envoyer mes trophées » : le niveau de chaque trophée, tes heures avec Apex, tes victoires, tes relais en équipe et la date de ta première séance. Décocher la case les retire du site.

Ces chronos et setups sont **publics** sur le site, sous ton pseudo Discord, et ton nombre de trophées s'affiche à côté de ton pseudo au classement. Si tu relies tes **rôles Discord** (sur Discord : nom du serveur → Rôles liés), le site donne à Discord ton palier, ton nombre de trophées, tes heures, tes victoires et tes relais, pour tes rôles liés. La clé qui relie ton Apex à ton compte reste sur ton PC (`%LOCALAPPDATA%\Apex Radio\site.json`). Le site est hébergé par Cloudflare. Tu peux délier Apex à tout moment (dans Apex ou sur le site) et **tout effacer** sur le site (Mon compte → Effacer toutes mes données). Détail : https://apex-radio.lolotuner.workers.dev/donnees

## Connexions à Internet

Apex Radio se connecte seulement pour :

- **télécharger les voix et la reconnaissance vocale** la première fois (depuis Hugging Face et GitHub) ;
- **vérifier s'il existe une nouvelle version** (GitHub), sauf dans la version Microsoft Store, mise à jour par le Store ;
- **charger les polices d'écriture** de ses pages (Google Fonts) ;
- **partager sur Discord**, seulement si **tu** le demandes (bouton « Partager », ou webhook d'équipe que tu as configuré toi-même) ;
- **le site Apex Radio**, seulement si tu as relié ton compte (voir plus haut).

Ces services ne reçoivent que ce qui est nécessaire à la demande (comme pour un navigateur web). Aucun enregistrement de voix ne leur est envoyé.

## Page téléphone

Si tu ouvres la page téléphone d'Apex Radio, ton téléphone se connecte directement à ton PC, sur ton réseau à la maison. Rien ne passe par Internet.

## Enfants

Apex Radio ne collecte aucune donnée sans action de ta part. Le site Apex Radio demande un compte Discord, donc l'âge minimum fixé par Discord.

## Contact

Une question ? Écris-nous sur le serveur Discord d'Apex Radio ou ouvre une demande sur https://github.com/ApexRadio/apex-radio/issues.

---

# Privacy policy — Apex Radio

*Last updated: December 24, 2026*

Apex Radio is a voice race engineer for PC racing games (Le Mans Ultimate, Assetto Corsa EVO, Assetto Corsa, Automobilista 2, Assetto Corsa Competizione, RaceRoom, rFactor 2, iRacing).

- **Unless you choose to share, Apex Radio collects no personal data** and sends nothing to its developers. No ads, no analytics, no trackers. No account is required.
- **Microphone:** when you press the radio button, your voice is recognised **entirely on your PC**; audio is never sent anywhere. The last 30 questions (audio and text) are kept locally in `%LOCALAPPDATA%\Apex Radio\questions` for troubleshooting; you can delete them at any time.
- **Game data:** read from the game on your PC and used for the engineer's calls. Only your personal bests can go to the Apex Radio website, if you choose so.
- **Stored on your PC:** settings, records, debriefs, setups and logs in `Documents\Apex Radio` and `%LOCALAPPDATA%\Apex Radio`.
- **Apex Radio website (optional):** if you link Apex to https://apex-radio.lolotuner.workers.dev (⚙️ Settings → Apex Radio website), you log in with Discord; the site keeps your Discord ID and name (not your e-mail or messages). Apex then sends your personal bests (game, track, car, class, lap and sector times, date, Apex version) only if you tick « Send my personal bests to the leaderboard », a setup only when you click « Share on the website », and your trophies (level of each trophy, hours with Apex, wins, team stints, date of your first session) only if you tick « Send my trophies » (unticking removes them from the site). These are **public** on the site under your Discord name (your number of trophies shows next to your name on the leaderboard). If you link your **Discord roles** (on Discord: server name → Linked Roles), the site gives Discord your level, trophies, hours, wins and stints for your linked roles. The link key stays on your PC (`%LOCALAPPDATA%\Apex Radio\site.json`). Hosted by Cloudflare. You can unlink at any time and **delete everything** on the site (My account → Delete all my data). Details: https://apex-radio.lolotuner.workers.dev/donnees
- **Internet:** only to download voices and speech recognition the first time (Hugging Face and GitHub), to check for a new version (GitHub; not in the Microsoft Store version), to load the fonts of its pages (Google Fonts), to share on Discord **when you ask for it**, and for the Apex Radio website if you linked your account.
- **Phone page:** your phone connects directly to your PC on your home network.
- **Contact:** Apex Radio Discord server, or https://github.com/ApexRadio/apex-radio/issues.
