# État du projet / Project status

À tenir à jour (daté). Les règles durables vont dans CLAUDE.md, l'historique des versions dans CHANGELOG.md.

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
