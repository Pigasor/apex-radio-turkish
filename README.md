# APEX//RADIO

**A free voice race engineer for sim racing** · *Un ingénieur de course vocal gratuit pour le sim racing*  
Le Mans Ultimate, Assetto Corsa EVO and Automobilista 2. · *Le Mans Ultimate, Assetto Corsa EVO et Automobilista 2.*

[![Téléchargements / Downloads](https://img.shields.io/github/downloads/ApexRadio/apex-radio/total?label=t%C3%A9l%C3%A9chargements%20%2F%20downloads&color=00b8d4)](https://github.com/ApexRadio/apex-radio/releases) [![Version](https://img.shields.io/github/v/release/ApexRadio/apex-radio?label=version&color=00b8d4)](https://github.com/ApexRadio/apex-radio/releases/latest)

> ## 🇹🇷 Apex Radio — Türkçe sürüm
> Bu depo, [Apex Radio](https://github.com/ApexRadio/apex-radio)'nun Türkçe sürümüdür (GPL v3): arayüz, telsiz cümleleri,
> sesli komutlar, oyun içi kaplamalar ve 5 dakikalık eğitim Türkçe. Mühendis sesleri: **Ceren** ve **Kaan**
> (Microsoft'un doğal sesleri, internet gerekir; internet yoksa çevrimdışı Kaan konuşur).
>
> **⬇️ [Türkçe kurulum dosyasını indir (.exe)](https://github.com/Pigasor/apex-radio-turkish/releases/latest)** — Türkçe ses,
> ses tanıma ve hızlı komutlar kurulumla gelir; ilk açılışta indirme yapılmaz. Uygulama içi güncellemeler bu sayfadan gelir.
> Orijinal proje ve emeği: Laurent (lolotuner) ve [Apex Radio](https://github.com/ApexRadio/apex-radio) katkıcıları.

🇬🇧 [English](#english) · 🇫🇷 [Français](#français)

**⬇️ [Microsoft Store](https://apps.microsoft.com/detail/9NPPNPFX1LRB)** · **⬇️ [Download / Télécharger (.exe)](https://github.com/ApexRadio/apex-radio/releases/latest)** · 💬 [Discord](https://discord.gg/ZHg4qXd26g) · ❤️ [Patreon](https://www.patreon.com/lolotuner) · ☕ [Ko-fi](https://ko-fi.com/apexradio)

![Apex Radio dashboard](docs/dashboard-en.png)

---

## English

Apex Radio reads Le Mans Ultimate (and Assetto Corsa EVO, Automobilista 2) in real time and talks to you on the radio, like a real race engineer.
Push a button on your wheel, ask a question, get an answer. Voice and speech recognition run on your PC: no subscription,
no account. Internet is only needed the first time (to download the voice) and to check for updates.

### Supported games

| Game | Status |
|---|---|
| Le Mans Ultimate | ✅ Supported (all features) |
| Assetto Corsa EVO | ✅ Supported (no pit menu or setup workshop yet) |
| Automobilista 2 | ✅ Supported (no pit menu or setup workshop yet). In AMS2: Options → System → Shared Memory → "Project CARS 2" |
| RaceRoom | ✅ Supported (no pit menu or weather) |
| ACC | ✅ Supported |
| rFactor 2 | ✅ Supported (plugin installed automatically) |
| Assetto Corsa (2014) | ✅ Supported, contributed by AtYpik (in-game app for spotter and gaps, see [README-AC1.md](README-AC1.md)) |
| iRacing | 🧪 Beta |

Want another sim? Tell us on [Discord](https://discord.gg/ZHg4qXd26g).

### What it does
- **Strategy**: fuel and energy per lap, range, pit lap, how much fuel to add, tyre change or not.
- **Pit menu** (LMU): sets the pit menu about a lap before your stop (fuel or virtual energy, tyres, repairs), or only when you ask. Voice orders work too ("wet tyres at the next stop").
- **Voice questions** (push-to-talk on your wheel or keyboard): fuel, tyres, gaps, position, weather, sectors, records…
- **Spotter** (car left / right), faster class coming, cars stopped on track ahead.
- **Live dashboard**: track map with all cars, gaps, fuel, tyres, weather forecast, live delta to your best lap.
- **Car behaviour analysis**: understeer, oversteer, lock-ups, wheelspin, corner by corner, with setup advice.
- **Setup workshop** (LMU): builds one Qualifying and one Race setup file per track from what it measured
  (never touches your own setup files), one file per car. It knows the real limits of 16 LMU cars and tunes wings, anti-roll bars,
  springs, dampers, toe, diff, brake bias, TC, pressures and camber, and learns from your runs. Starting fuel calculated from your consumption.
- **Compare my laps** (pro telemetry): Gap / Throttle / Brake / Speed panels, track map with both cars at the same moment, lap replay, an engineer tip for each corner, lap sharing between drivers (.apexlap file).
- **Rain**: in the wet, you're compared with your wet laps and wet record, not your dry ones.
- **Choose what the engineer calls out** (Settings → Engineer's calls): lap times per session, race gaps, yellow flags, beep on the radio button.
- **Reference lap**: keeps your best clean lap per car and track and tells you where you lose time, corner by corner (not while you're battling).
- **Stint planner** for team endurance: race name, date and start time, drivers and their unavailability, stints in tanks or in time with real clock times, a timeline, Discord sharing, driver change called at the right stop.
- **Live pit wall** (Stints page): driver at the wheel, stint progress, next driver and clock time, position, gaps, track map, weather and stint lap chart. Send the race to your team as a file.
- **Your own dashboard**: hide any panel with an ✕, resize the track map.
- **Teammate mode**: when your teammate drives, Apex follows your team car (position, gaps, lap times, stops) instead of waiting for the game.
- **1-click updates**: the new version downloads inside the app, one click on INSTALL and Apex reinstalls and reopens.
- **Records and debriefs**: best lap per track and class, progress chart, a report for every session.
- **Phone view**: scan the QR code (📱 button) with your phone, on the same Wi-Fi.
- **Assetto Corsa EVO**: strategy, gaps and full race order, spotter, track cuts to give back, penalties, tyre temperatures. Pit menu and setup workshop are LMU only for now.
- **Automobilista 2**: driver names, class positions, gaps, fuel, tyres, brakes, damage, flags, safety car, spotter, lap times and driving tips. Turn on Options → System → Shared Memory → "Project CARS 2" in the game.
- **French and English**, voice included (button at the top of the dashboard, or set on first launch from Windows language), with several voices to choose from (female and male).

### Install
**Option 1, the easiest: [Microsoft Store](https://apps.microsoft.com/detail/9NPPNPFX1LRB)**. Click "Get": no blue Windows message, and updates install by themselves.

**Option 2: the installer.**

1. Download **[ApexRadio-Setup.exe](https://github.com/ApexRadio/apex-radio/releases/latest)** and run it (Python and everything is included).
   If Windows says "Windows protected your PC": **More info** → **Run anyway** (the app isn't signed yet).
   It's not a virus warning: Windows just doesn't know unsigned apps yet. The installer is built automatically by GitHub from this public code.

   ![Installing past the blue Windows message](docs/installation-guide.png)
2. Launch **Apex Radio** from the desktop icon (its window opens), then start LMU, AC EVO or AMS2 and get in your car: the dashboard fills in by itself.
3. Click **CHOOSE THE RADIO BUTTON** and press the wheel button you want for push-to-talk.

The **Apex Radio (demo)** shortcut in the Start menu runs a simulated race to try everything without the game.
Developers: you can also run from source with `Lancer.bat` (needs Python 3.11+).

### Credits and licences
Apex Radio is free software under the **GNU GPL v3** (see `LICENSE`).
It uses: Piper TTS (GPL-3.0), faster-whisper and Whisper (MIT), pyLMUSharedMemory (MIT), pygame-ce (LGPL-2.1),
and others listed in `THIRD_PARTY_LICENSES.txt`.
Voices (pick one in the dashboard): French "Estelle" and "Paul" (**Pocket TTS** by Kyutai, CC BY 4.0), "Siwis" (SIWIS, CC BY 4.0);
English "LJ" (**LJ Speech**, public domain), "Kristin" and "John" (LibriVox, public domain), "Northern" (OpenSLR 83, CC BY-SA 4.0).
Not affiliated with Studio 397, Motorsport Games or the ACO.

### Community and support
Questions, bugs, ideas: join the [Discord](https://discord.gg/ZHg4qXd26g). The app is free and will stay free;
if it helps you find a few tenths, you can support its development on [Patreon](https://www.patreon.com/lolotuner) or with a coffee on [Ko-fi](https://ko-fi.com/apexradio).

---

## Français

Apex Radio lit Le Mans Ultimate (et Assetto Corsa EVO, Automobilista 2) en direct et te parle à la radio, comme un vrai ingénieur de course.
Tu appuies sur un bouton du volant, tu poses ta question, il te répond. La voix et la reconnaissance vocale tournent sur ton PC :
pas d'abonnement, pas de compte. Internet sert seulement la première fois (téléchargement de la voix) et pour vérifier les mises à jour.

### Jeux supportés

| Jeu | État |
|---|---|
| Le Mans Ultimate | ✅ Supporté (toutes les fonctions) |
| Assetto Corsa EVO | ✅ Supporté (sans menu des stands ni atelier setup pour l'instant) |
| Automobilista 2 | ✅ Supporté (sans menu des stands ni atelier setup pour l'instant). Dans AMS2 : Options → Système → Mémoire partagée → « Project CARS 2 » |
| RaceRoom | ✅ Supporté (sans menu des stands ni météo) |
| ACC | ✅ Supporté |
| rFactor 2 | ✅ Supporté (module installé tout seul) |
| Assetto Corsa (2014) | ✅ Supporté, proposé par AtYpik (application dans le jeu pour le spotter et les écarts, voir [README-AC1.md](README-AC1.md)) |
| iRacing | 🧪 Bêta |

Tu veux un autre simulateur ? Dis-le sur [Discord](https://discord.gg/ZHg4qXd26g).

### Ce qu'il fait
- **Stratégie** : conso essence et énergie, autonomie, tour d'arrêt, quantité à remettre, pneus ou pas.
- **Menu des stands** (LMU) : il règle le menu environ un tour avant ton arrêt (essence ou énergie virtuelle, pneus, réparations), ou seulement quand tu le demandes. Marche aussi à la voix (« pneus pluie au prochain arrêt »).
- **Questions à la voix** (bouton radio sur le volant ou le clavier) : essence, pneus, écarts, position, météo, secteurs, records…
- **Spotter** (voiture à gauche / à droite), catégorie plus rapide qui arrive, voitures arrêtées devant.
- **Tableau de bord en direct** : carte du circuit avec toutes les voitures, écarts, essence, pneus, prévisions météo, delta en direct.
- **Analyse du comportement** : sous-virage, survirage, blocages, patinage, virage par virage, avec conseils de réglage.
- **Atelier setup** (LMU) : un fichier Qualif et un fichier Course par circuit, construits à partir des mesures
  (il ne touche jamais à tes propres setups), un fichier par voiture. Il connaît les vraies limites de 16 voitures LMU, règle ailerons,
  barres antiroulis, ressorts, amortisseurs, pincement, différentiel, freinage, TC, pressions et carrossage, et apprend de tes essais. Essence de départ calculée d'après ta conso.
- **Comparer mes tours** (télémétrie façon pro) : panneaux Écart / Gaz / Frein / Vitesse, carte avec les deux voitures au même instant, lecture du tour, conseil d'ingé virage par virage, partage de tours entre pilotes (fichier .apexlap).
- **Pluie** : sur piste mouillée, tu es comparé à tes tours et ton record sous la pluie, pas à ceux du sec.
- **Tu choisis ce que l'ingé annonce** (Réglages → Annonces de l'ingé) : chronos par séance, écarts en course, drapeaux jaunes, bip du bouton radio.
- **Tour de référence** : il garde ton meilleur tour propre par voiture et circuit et te dit où tu perds du temps, virage par virage (pas pendant une bagarre).
- **Planning des relais** pour l'endurance en équipe : nom, date et heure de départ de la course, pilotes et leurs indisponibilités, relais en pleins ou en durée avec les vraies heures, frise, partage Discord, changement de pilote annoncé au bon arrêt.
- **Mur des stands en direct** (page Relais) : pilote au volant, progression du relais, prochain pilote et heure, position, écarts, carte, météo et graphique des tours. Envoi de la course à l'équipe en un fichier.
- **Tableau de bord à ta façon** : une ✕ pour masquer chaque case, taille du circuit réglable.
- **Mode équipier** : quand ton coéquipier roule, Apex suit votre voiture (position, écarts, temps au tour, arrêts) au lieu d'attendre le jeu.
- **Mise à jour en 1 clic** : la nouvelle version se télécharge dans l'appli, un clic sur INSTALLER et Apex se réinstalle puis se rouvre.
- **Records et débriefs** : meilleur tour par circuit et catégorie, courbe de progression, un rapport par session.
- **Affichage téléphone** : scanne le QR code (bouton 📱) avec ton téléphone, sur le même Wi-Fi.
- **Assetto Corsa EVO** : stratégie, écarts et classement complet, spotter, coupes de piste à rendre, pénalités, température des pneus. Menu des stands et atelier setup : LMU seulement pour l'instant.
- **Automobilista 2** : noms des pilotes, positions par catégorie, écarts, essence, pneus, freins, dégâts, drapeaux, voiture de sécurité, spotter, chronos et conseils de pilotage. Active Options → Système → Mémoire partagée → « Project CARS 2 » dans le jeu.
- **Français et anglais**, voix comprise (bouton en haut du tableau de bord), avec plusieurs voix au choix (femme et homme).

### Installation
**Option 1, la plus simple : [Microsoft Store](https://apps.microsoft.com/detail/9NPPNPFX1LRB)**. Clique sur « Obtenir » : pas de message bleu de Windows, et les mises à jour se font toutes seules.

**Option 2 : l'installateur.**

1. Télécharge **[ApexRadio-Setup.exe](https://github.com/ApexRadio/apex-radio/releases/latest)** et lance-le (Python et tout le reste sont inclus).
   Si Windows affiche « Windows a protégé votre ordinateur » : **Informations complémentaires** → **Exécuter quand même** (l'appli n'est pas encore signée).
   Ce n'est pas une alerte virus : Windows ne connaît simplement pas encore les applis non signées. L'installateur est fabriqué automatiquement par GitHub à partir de ce code public.

   ![Installer malgré le message bleu de Windows](docs/installation-guide.png)
2. Ouvre **Apex Radio** avec l'icône du bureau (sa fenêtre s'ouvre), puis lance LMU, AC EVO ou AMS2 et monte dans ta voiture : le tableau de bord se remplit tout seul.
3. Clique sur **CHOISIR LE BOUTON RADIO** et appuie sur le bouton du volant que tu veux utiliser.

Le raccourci **Apex Radio (demo)** du menu Démarrer lance une course simulée pour tout essayer sans le jeu.
Pour les développeurs : on peut aussi lancer depuis le code avec `Lancer.bat` (Python 3.11+ requis).

### Crédits et licences
Apex Radio est un logiciel libre sous licence **GNU GPL v3** (voir `LICENSE`).
Composants : Piper TTS (GPL-3.0), faster-whisper et Whisper (MIT), pyLMUSharedMemory (MIT), pygame-ce (LGPL-2.1),
et les autres listés dans `THIRD_PARTY_LICENSES.txt`.
Voix (au choix dans le tableau de bord) : « Estelle » et « Paul » (**Pocket TTS** de Kyutai, CC BY 4.0), « Siwis » (SIWIS, CC BY 4.0) ;
en anglais « LJ » (**LJ Speech**, domaine public), « Kristin » et « John » (LibriVox, domaine public), « Northern » (OpenSLR 83, CC BY-SA 4.0).
Sans lien avec Studio 397, Motorsport Games ou l'ACO.

### Communauté et soutien
Questions, bugs, idées : rejoins le [Discord](https://discord.gg/ZHg4qXd26g). L'appli est gratuite et le restera ;
si elle t'aide à gagner quelques dixièmes, tu peux soutenir son développement sur [Patreon](https://www.patreon.com/lolotuner) ou m'offrir un café sur [Ko-fi](https://ko-fi.com/apexradio).
