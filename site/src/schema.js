// Tables de la base D1. Créées au premier passage (CREATE ... IF NOT EXISTS) : rien à lancer à la main.
export const SCHEMA = [
  // un joueur = un compte Discord (on ne garde que son identifiant et le pseudo affiché)
  `CREATE TABLE IF NOT EXISTS joueurs (
    id TEXT PRIMARY KEY,
    pseudo TEXT NOT NULL,
    cree_le INTEGER NOT NULL,
    vu_le INTEGER NOT NULL
  )`,
  // connexion au site (cookie) : on garde l'empreinte du jeton, jamais le jeton
  `CREATE TABLE IF NOT EXISTS sessions (
    hash TEXT PRIMARY KEY,
    joueur TEXT NOT NULL,
    expire INTEGER NOT NULL
  )`,
  `CREATE INDEX IF NOT EXISTS sessions_joueur ON sessions(joueur)`,
  // un Apex relié à un compte (un par PC) : empreinte du jeton
  `CREATE TABLE IF NOT EXISTS jetons (
    hash TEXT PRIMARY KEY,
    joueur TEXT NOT NULL,
    cree_le INTEGER NOT NULL
  )`,
  `CREATE INDEX IF NOT EXISTS jetons_joueur ON jetons(joueur)`,
  // liaison Apex en cours : le joueur a dit oui sur le site, Apex vient chercher son jeton (10 min)
  `CREATE TABLE IF NOT EXISTS liaisons (
    hash TEXT PRIMARY KEY,
    joueur TEXT NOT NULL,
    expire INTEGER NOT NULL
  )`,
  // meilleur tour d'un joueur, par jeu, circuit et groupe (la catégorie, sinon la voiture)
  `CREATE TABLE IF NOT EXISTS tours (
    joueur TEXT NOT NULL,
    jeu TEXT NOT NULL,
    circuit TEXT NOT NULL,
    groupe TEXT NOT NULL,
    voiture TEXT NOT NULL,
    classe TEXT,
    temps_ms INTEGER NOT NULL,
    secteurs TEXT,
    quand INTEGER NOT NULL,
    version TEXT,
    PRIMARY KEY (joueur, jeu, circuit, groupe)
  )`,
  `CREATE INDEX IF NOT EXISTS tours_classement ON tours(jeu, circuit, groupe, temps_ms)`,
  // 28/12 (idée de Laurent) : aussi le meilleur tour de chaque joueur avec chaque voiture, pour filtrer le classement par
  // voiture. « tours » garde le meilleur de la catégorie (toutes voitures confondues), comme avant
  `CREATE TABLE IF NOT EXISTS tours_voitures (
    joueur TEXT NOT NULL,
    jeu TEXT NOT NULL,
    circuit TEXT NOT NULL,
    groupe TEXT NOT NULL,
    voiture TEXT NOT NULL,
    classe TEXT,
    temps_ms INTEGER NOT NULL,
    secteurs TEXT,
    quand INTEGER NOT NULL,
    version TEXT,
    PRIMARY KEY (joueur, jeu, circuit, groupe, voiture)
  )`,
  // 28/12 : la clé du record dans Apex (records.json), pour le rendre tel quel après une réinstallation
  `CREATE TABLE IF NOT EXISTS cles_records (
    joueur TEXT NOT NULL,
    jeu TEXT NOT NULL,
    circuit TEXT NOT NULL,
    groupe TEXT NOT NULL,
    voiture TEXT NOT NULL,
    cle TEXT NOT NULL,
    PRIMARY KEY (joueur, jeu, circuit, groupe, voiture)
  )`,
  `CREATE INDEX IF NOT EXISTS tours_voitures_classement ON tours_voitures(jeu, circuit, groupe, voiture, temps_ms)`,
  // les records d'avant le 28/12 : chacun avec sa voiture (rien à faire s'ils y sont déjà)
  `INSERT OR IGNORE INTO tours_voitures (joueur, jeu, circuit, groupe, voiture, classe, temps_ms, secteurs, quand, version)
    SELECT joueur, jeu, circuit, groupe, voiture, classe, temps_ms, secteurs, quand, version FROM tours`,
  `CREATE TABLE IF NOT EXISTS setups (
    id TEXT PRIMARY KEY,
    joueur TEXT NOT NULL,
    jeu TEXT NOT NULL,
    circuit TEXT NOT NULL,
    voiture TEXT NOT NULL,
    classe TEXT,
    titre TEXT NOT NULL,
    note TEXT,
    nom_fichier TEXT NOT NULL,
    contenu TEXT NOT NULL,
    taille INTEGER NOT NULL,
    temps_ms INTEGER,
    quand INTEGER NOT NULL,
    telechargements INTEGER NOT NULL DEFAULT 0
  )`,
  `CREATE INDEX IF NOT EXISTS setups_liste ON setups(jeu, circuit, quand)`,
  `CREATE INDEX IF NOT EXISTS setups_joueur ON setups(joueur)`,
  // trophées envoyés par Apex (si le joueur a coché l'envoi) : niveaux et chiffres, pour son compte et ses rôles Discord
  `CREATE TABLE IF NOT EXISTS trophees (
    joueur TEXT PRIMARY KEY,
    total INTEGER NOT NULL,
    palier INTEGER NOT NULL,
    niveaux TEXT NOT NULL,
    chiffres TEXT NOT NULL,
    quand INTEGER NOT NULL,
    version TEXT
  )`,
  // rôles Discord liés : les clés données par Discord (droit « role_connections.write »), chiffrées avec la clé secrète du site
  `CREATE TABLE IF NOT EXISTS roles_discord (
    joueur TEXT PRIMARY KEY,
    acces TEXT NOT NULL,
    rafraichir TEXT NOT NULL,
    expire INTEGER NOT NULL,
    envoye TEXT,
    cree_le INTEGER NOT NULL
  )`,
  // défi de la semaine (25/12) : un circuit + une catégorie de LMU tirés au sort chaque lundi (0 h UTC)
  `CREATE TABLE IF NOT EXISTS defis (
    semaine TEXT PRIMARY KEY,
    jeu TEXT NOT NULL,
    circuit TEXT NOT NULL,
    groupe TEXT NOT NULL,
    debut INTEGER NOT NULL,
    fin INTEGER NOT NULL,
    resultat TEXT,
    annonce INTEGER NOT NULL DEFAULT 0
  )`,
  // meilleur tour de chaque joueur pendant la semaine du défi
  `CREATE TABLE IF NOT EXISTS defi_tours (
    semaine TEXT NOT NULL,
    joueur TEXT NOT NULL,
    voiture TEXT NOT NULL,
    temps_ms INTEGER NOT NULL,
    secteurs TEXT,
    quand INTEGER NOT NULL,
    PRIMARY KEY (semaine, joueur)
  )`,
  `CREATE INDEX IF NOT EXISTS defi_classement ON defi_tours(semaine, temps_ms)`,
  // mur des soutiens (25/12) : noms ajoutés à la main par un modérateur (avec l'accord de la personne), affichés sur le site et dans Apex
  `CREATE TABLE IF NOT EXISTS soutiens (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    nom TEXT NOT NULL,
    ajoute INTEGER NOT NULL
  )`,
];
