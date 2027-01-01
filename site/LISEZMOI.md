# Site Apex Radio

Accueil, classement des chronos, partage de setups et connexion avec Discord.
Un Worker Cloudflare (`src/index.js`), une base D1 (créée toute seule au premier déploiement, tables créées au premier passage)
et les pages fixes de `public/` (français et anglais, même style que le tableau de bord d'Apex).

## Ce que le site garde
Voir `public/donnees.html` : l'identifiant Discord et le pseudo, les meilleurs tours partagés, les setups partagés,
les trophées (si coché dans Apex), des empreintes de jetons (jamais les jetons eux-mêmes). Connexion simple : la clé d'accès
donnée par Discord est oubliée tout de suite (droit `identify`). Rôles liés (seulement si le joueur les relie) : droit
`role_connections.write` en plus, clés de Discord gardées **chiffrées** (AES-GCM, clé tirée de `DISCORD_CLIENT_SECRET`).
Chaque joueur peut tout effacer depuis « Mon compte ».

## Réglages dans Cloudflare (jamais dans le dépôt)
`DISCORD_CLIENT_ID` (public) est dans `wrangler.jsonc`.
- `DISCORD_CLIENT_SECRET` : sa clé secrète, en « secret ».
- `ADMIN_IDS` : identifiants Discord des modérateurs, séparés par des virgules (peuvent effacer n'importe quel chrono ou setup).
- `DISCORD_BOT_TOKEN` : jeton du bot de l'application Discord, en « secret » : seulement pour envoyer à Discord les critères
  des rôles liés (bouton « Envoyer les critères à Discord » dans « Mon compte » des modérateurs).

Dans l'application Discord (Developer Portal) :
- OAuth2 → adresse de retour : `https://<adresse du site>/connexion/retour` (sert aussi aux rôles liés) ;
- General Information → « Linked Roles Verification URL » : `https://<adresse du site>/roles-discord` ;
- le bot de l'application ajouté au serveur (sans permission), sinon l'application n'apparaît pas dans « Liens » des rôles.

## Rôles Discord liés (Linked Roles)
Critères enregistrés chez Discord (`METADONNEES` dans `src/index.js`, 5 au plus) : `palier` (égal à : 1 Rookie, 2 Pilote,
3 Pilote confirmé, 4 Pro, 5 Légende), `trophees`, `heures`, `victoires`, `relais` (au moins). Sur le serveur : Paramètres du
serveur → Rôles → un rôle → Liens → Ajouter une condition → Apex Radio. Avec `palier` égal à N, le joueur n'a que le rôle de
son palier ; avec `trophees` au moins N, il garde aussi les rôles d'avant. Les membres prennent leur rôle dans le menu du
serveur → Rôles liés. Le site redit les chiffres à Discord à chaque envoi de trophées qui change quelque chose.
La liste des trophées est dans `public/trophees-liste.js` (la même que `trophees.py` d'Apex : `tests/test_trophees.py` vérifie).

## Déployer
Cloudflare → Workers → importer le dépôt GitHub, dossier racine `site`, commande de déploiement `npx wrangler deploy`.

## Essayer en local
```
npm ci
npm test                      # tests de bout en bout, base D1 en mémoire, sans internet
printf 'DISCORD_CLIENT_ID=1\nDISCORD_CLIENT_SECRET=x\nADMIN_IDS=\n' > .dev.vars
npx wrangler dev              # http://127.0.0.1:8787
```

## Ce qu'Apex appelle (jeton dans `Authorization: Bearer …`)
| Quoi | Adresse |
| --- | --- |
| Relier : ouvrir dans le navigateur | `GET /relier-apex?etat=<secret tiré au sort par Apex, 24 à 100 caractères>` |
| Relier : attendre le oui du joueur (toutes les 2 à 3 s, 10 min au plus) | `POST /api/apex/attente {"etat": …}` → `{"pret": true, "jeton", "pseudo"}` une seule fois |
| Qui est relié ? | `GET /api/apex/moi` → `{"pseudo"}` (401 si le jeton ne marche plus) |
| Délier ce PC | `POST /api/apex/delier` |
| Envoyer un meilleur tour | `POST /api/tours {"jeu", "circuit", "voiture", "classe", "temps_ms", "secteurs"?, "quand"?, "version"?}` |
| Partager un setup | `POST /api/setups {"jeu", "circuit", "voiture", "classe"?, "titre", "note"?, "nom_fichier", "contenu", "temps_ms"?}` |
| Envoyer ses trophées (case cochée) | `POST /api/apex/trophees {"niveaux": {id: 0 à 3}, "chiffres": {"heures", "victoires", "relais", "depuis"?}, "version"?}` → `{"total", "palier", "role", "discord"}` |
| Retirer ses trophées (case décochée) | `POST /api/apex/trophees/effacer` |

`jeu` : `lmu`, `acevo`, `ac`, `iracing`, `acc`, `ams2`, `r3e`, `rf2`. Le site garde un tour par joueur, jeu, circuit et catégorie
(la voiture si la catégorie manque), et seulement s'il est meilleur. Setups : `.svm`, `.json` ou `.ini`, en texte, 64 Ko au plus.
