# Assetto Corsa (1) support in Apex Radio

**Contributed by AtYpik** (community add-on for 1.5.6, merged into Apex Radio). Windows · Assetto Corsa 1 (Steam), with or without Content Manager.
**Status:** tested on the author's PC; feedback welcome on the Discord.

> 🇫🇷 La version française est plus bas.

## What it adds

- the game is detected automatically (`acs.exe`), and "Assetto Corsa" appears in the game menu;
- fuel, tyre temperatures and pressures, tyre wear (estimate, see below), brakes, position, laps and lap times, flags, air/track temperature;
- **spotter, gaps to the cars ahead/behind and rivals** through a small in-game app (`ApexRadioAC1`), because AC1's shared memory only exposes *your* car;
- left/right for the spotter is detected automatically from the position of your four wheels (no setting);
- the engineer says the car's full name ("Mercedes-AMG GT3"), read by the in-game app from the game's car data.

## Install the in-game app (once)

1. Start Assetto Corsa, then double-click **`Installer-app-AC1.bat`** in Apex Radio's folder. It finds the game folder (best with the game running) and copies the in-game app `ApexRadioAC1`.
2. In **Content Manager → Settings → Python apps**, tick **ApexRadioAC1**. In the game, a small window "Apex Radio — OK: N cars" shows it works (or click its icon on the right edge of the screen).

Without the in-game app everything else still works, but no spotter / gaps / rivals.

## What does not work / limits

- **Pit menu**: Apex Radio cannot set fuel or tyres for you in AC1 (LMU has an official interface for that, AC1 does not). You set it yourself; the engineer can still tell you how much fuel you need.
- **Tyre wear is an estimate.** AC1's raw value drops far slower than the percentage the game displays. A factor of 14 (displayed points lost per raw point lost) matches one measurement close to new tyres (raw 99.4/99.3/99.3/99.2 → game 92/91/90/89 %). It may drift on longer stints. Constants `TYRE_WEAR_TRUSTED` / `TYRE_WEAR_LOSS_FACTOR` at the top of `ac1.py`.
- **Damage**: read from AC1's 5 damage zones and announced as light / heavy. Works in basic testing; thresholds are a first guess. Reports welcome.
- **TC / ABS**: AC1 gives their setting in game units (e.g. 0.09), not in clicks (5/12), and 0 on cars without them. Apex Radio therefore says "traction control changed" without a number, and only gives traction-control advice on cars that have it. Changes are announced while moving (above ~18 km/h). Some cars (e.g. Nissan GT-R GT3) report no ABS value at all, so ABS changes cannot be announced on them.
- **Gaps** to other cars are estimated from track position and your lap time (like AC EVO): approximate, especially in the first laps.
- No sector times, no dynamic rain, no pit-stop menu control.
- Without the in-game app everything else still works, but no spotter / gaps / rivals.

## License & credits

GPL-3.0, like Apex Radio. Written by AtYpik with the help of an AI assistant (Claude). No warranty.

---

# 🇫🇷 Assetto Corsa (1) dans Apex Radio

**Proposé par AtYpik** (extension communautaire de la 1.5.6, intégrée à Apex Radio). Windows · Assetto Corsa 1 (Steam), avec ou sans Content Manager.

## Ce que ça ajoute

Assetto Corsa 1 comme jeu de plus : détection automatique, essence, pneus (températures, pressions, usure estimée), freins, position, tours et chronos, drapeaux, températures, et — grâce à une petite application dans le jeu — **spotter, écarts devant/derrière et rivaux**. Le côté gauche/droite du spotter est détecté tout seul.

## Installer l'application dans le jeu (une fois)

1. Lancez Assetto Corsa, puis double-cliquez sur **`Installer-app-AC1.bat`** dans le dossier d'Apex Radio (copie l'application `ApexRadioAC1` dans le jeu).
2. **Content Manager → Paramètres → Python apps** : cochez **ApexRadioAC1**. Une petite fenêtre « Apex Radio — OK : N voitures » s'affiche dans le jeu.

## Limites

Pas de pilotage du menu des stands (essence / pneus à régler soi-même) · TC/ABS : changement annoncé sans valeur (AC1 ne donne pas les crans), conseils seulement sur les voitures qui en ont · usure des pneus **estimée** (facteur 14 déduit d'une seule mesure) · dégâts lus et annoncés (légers / importants), seuils à affiner · écarts approximatifs · pas de secteurs ni de pluie dynamique. Sans l'application dans le jeu : pas de spotter ni d'écarts.

## Licence

GPL-3.0, comme Apex Radio. Écrit par AtYpik avec l'aide d'une IA (Claude). Aucune garantie.
