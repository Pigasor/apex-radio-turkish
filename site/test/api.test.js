// Le site de bout en bout, sans internet : base D1 en mémoire (wrangler), Worker appelé directement.
// node --test test/*.test.js
import assert from "node:assert/strict";
import { after, before, test } from "node:test";
import { getPlatformProxy } from "wrangler";
import worker, { empreinte } from "../src/index.js";

const SITE = "https://apex.example";
const ORIGINE = { origin: SITE };
let proxy;
let env;

const MOI = "111111111111111111";
const MODO = "222222222222222222";
const AUTRE = "333333333333333333";
const JETON = "jetonessai1234567890abcdefghijkl";
const JETON_AUTRE = "jetonautre1234567890abcdefghijkl";
const SESSION = "sessionessai1234567890abcdefghij";
const SESSION_MODO = "sessionmodo01234567890abcdefghij";

function appel(chemin, { methode = "GET", corps, entetes = {} } = {}) {
  const init = { method: methode, headers: { ...entetes } };
  if (corps !== undefined) {
    init.body = typeof corps === "string" ? corps : JSON.stringify(corps);
    if (typeof corps !== "string") init.headers["content-type"] = "application/json";
  }
  return worker.fetch(new Request(SITE + chemin, init), env);
}
const jeton = (j = JETON) => ({ authorization: "Bearer " + j });
const session = (s = SESSION) => ({ cookie: "session=" + s });
const json = async (r) => r.json();

before(async () => {
  proxy = await getPlatformProxy({ configPath: "wrangler.jsonc", persist: false });
  env = {
    DB: proxy.env.DB,
    ASSETS: { fetch: async () => new Response("<!doctype html><title>404</title>", { headers: { "content-type": "text/html" } }) },
    DISCORD_CLIENT_ID: "123456789",
    DISCORD_CLIENT_SECRET: "essai",
    ADMIN_IDS: MODO,
  };
  await appel("/api/moi"); // crée les tables
  const t = Date.now();
  for (const [id, pseudo] of [
    [MOI, "lolotuner"],
    [MODO, "Modo"],
    [AUTRE, "Autre"],
  ]) {
    await env.DB.prepare("INSERT INTO joueurs (id, pseudo, cree_le, vu_le) VALUES (?, ?, ?, ?)").bind(id, pseudo, t, t).run();
  }
  for (const [s, j] of [
    [SESSION, MOI],
    [SESSION_MODO, MODO],
  ]) {
    await env.DB.prepare("INSERT INTO sessions (hash, joueur, expire) VALUES (?, ?, ?)").bind(await empreinte(s), j, t + 3600000).run();
  }
  for (const [k, j] of [
    [JETON, MOI],
    [JETON_AUTRE, AUTRE],
  ]) {
    await env.DB.prepare("INSERT INTO jetons (hash, joueur, cree_le) VALUES (?, ?, ?)").bind(await empreinte(k), j, t).run();
  }
});

after(async () => {
  await proxy?.dispose();
});

const TOUR = { jeu: "lmu", circuit: "Watkins Glen International", voiture: "Oreca 07", classe: "LMP2", temps_ms: 102317 };

test("chronos : on garde le meilleur tour de chacun", async () => {
  assert.deepEqual(await json(await appel("/api/tours", { methode: "POST", corps: TOUR, entetes: jeton() })), { ok: true, ameliore: true, record: 102317 });
  assert.equal((await json(await appel("/api/tours", { methode: "POST", corps: { ...TOUR, temps_ms: 103000 }, entetes: jeton() }))).ameliore, false);
  assert.equal((await json(await appel("/api/tours", { methode: "POST", corps: { ...TOUR, temps_ms: 101999 }, entetes: jeton() }))).ameliore, true);
  await appel("/api/tours", { methode: "POST", corps: { ...TOUR, voiture: "<img src=x>", temps_ms: 104500 }, entetes: jeton(JETON_AUTRE) });
  const c = await json(await appel("/api/classement?jeu=lmu&circuit=" + encodeURIComponent(TOUR.circuit), { entetes: session() }));
  assert.deepEqual(
    c.lignes.map((l) => [l.pseudo, l.temps_ms, l.moi]),
    [
      ["lolotuner", 101999, true],
      ["Autre", 104500, false],
    ],
  );
  assert.equal(c.lignes[0].joueur, undefined); // l'identifiant Discord n'est montré qu'aux modérateurs
  const cm = await json(await appel("/api/classement?jeu=lmu&circuit=" + encodeURIComponent(TOUR.circuit), { entetes: session(SESSION_MODO) }));
  assert.equal(cm.lignes[1].joueur, AUTRE);
});

test("chronos par voiture (28/12) : filtre, record de catégorie, effacer une voiture", async () => {
  const MONZA = { jeu: "lmu", circuit: "Monza essai voitures", classe: "GT3" };
  const envoi = (voiture, temps_ms, j = JETON) => appel("/api/tours", { methode: "POST", corps: { ...MONZA, voiture, temps_ms }, entetes: jeton(j) });
  assert.equal((await json(await envoi("McLaren 720S", 112000))).ameliore, true);
  // plus lent avec une autre voiture : gardé pour cette voiture, pas pour la catégorie
  assert.equal((await json(await envoi("Ford Mustang", 115000))).ameliore, true);
  await envoi("Ford Mustang", 113000, JETON_AUTRE);
  const url = (q = "") => "/api/classement?jeu=lmu&circuit=" + encodeURIComponent(MONZA.circuit) + q;
  const tout = await json(await appel(url()));
  assert.deepEqual(
    tout.lignes.map((l) => [l.pseudo, l.voiture, l.temps_ms]),
    [
      ["lolotuner", "McLaren 720S", 112000],
      ["Autre", "Ford Mustang", 113000],
    ],
  );
  assert.equal(tout.voiture, null);
  assert.deepEqual(
    tout.voitures.map((v) => [v.voiture, v.n]),
    [
      ["Ford Mustang", 2],
      ["McLaren 720S", 1],
    ],
  );
  const mustang = await json(await appel(url("&voiture=" + encodeURIComponent("Ford Mustang"))));
  assert.equal(mustang.voiture, "Ford Mustang");
  assert.deepEqual(
    mustang.lignes.map((l) => [l.pseudo, l.temps_ms]),
    [
      ["Autre", 113000],
      ["lolotuner", 115000],
    ],
  );
  // voiture inconnue : on montre toute la catégorie
  assert.equal((await json(await appel(url("&voiture=xxx")))).voiture, null);
  // plus rapide avec la Mustang qu'avec la McLaren : nouveau record de catégorie
  await envoi("Ford Mustang", 111000);
  assert.deepEqual(
    (await json(await appel(url()))).lignes.map((l) => [l.pseudo, l.voiture, l.temps_ms])[0],
    ["lolotuner", "Ford Mustang", 111000],
  );
  // effacer la Mustang : la McLaren redevient son meilleur tour de la catégorie
  const ef = await appel("/api/tours/effacer", {
    methode: "POST",
    corps: { jeu: "lmu", circuit: MONZA.circuit, groupe: "GT3", voiture: "Ford Mustang" },
    entetes: { ...session(), ...ORIGINE },
  });
  assert.equal((await json(ef)).efface, 1);
  const apres = await json(await appel(url()));
  assert.deepEqual(
    apres.lignes.map((l) => [l.pseudo, l.voiture, l.temps_ms]),
    [
      ["lolotuner", "McLaren 720S", 112000],
      ["Autre", "Ford Mustang", 113000],
    ],
  );
});

test("records d'avant le 28/12 : retrouvés avec leur voiture", async () => {
  const t = Date.now();
  await env.DB.prepare("INSERT INTO tours (joueur, jeu, circuit, groupe, voiture, classe, temps_ms, quand) VALUES (?, 'lmu', 'Ancien circuit', 'GT3', 'BMW M4', 'GT3', 99000, ?)")
    .bind(AUTRE, t)
    .run();
  const { SCHEMA } = await import("../src/schema.js");
  await env.DB.batch(SCHEMA.map((q) => env.DB.prepare(q))); // comme au premier passage après la mise à jour
  const c = await json(await appel("/api/classement?jeu=lmu&circuit=Ancien%20circuit&voiture=" + encodeURIComponent("BMW M4")));
  assert.deepEqual(
    c.lignes.map((l) => [l.pseudo, l.temps_ms]),
    [["Autre", 99000]],
  );
});

test("récupérer mes records (28/12) : mes tours seulement, avec la clé d'Apex", async () => {
  const SEB = { jeu: "acevo", circuit: "Sebring essai", classe: "", voiture: "BMW M4 GT3", temps_ms: 125000, secteurs: [40000, 45000, 40000] };
  const cle = "Sebring essai (AC EVO) | AC EVO | BMW M4 GT3";
  await appel("/api/tours", { methode: "POST", corps: { ...SEB, cle }, entetes: jeton() });
  await appel("/api/tours", { methode: "POST", corps: { ...SEB, temps_ms: 124000 }, entetes: jeton(JETON_AUTRE) });
  const r = await json(await appel("/api/apex/mes-tours", { entetes: jeton() }));
  const t = r.tours.find((x) => x.circuit === SEB.circuit);
  assert.deepEqual([t.temps_ms, t.cle, t.voiture, t.secteurs], [125000, cle, "BMW M4 GT3", [40000, 45000, 40000]]);
  assert.ok(r.tours.every((x) => x.temps_ms !== 124000)); // pas les tours des autres
  assert.equal((await appel("/api/apex/mes-tours")).status, 401);
  // une clé trop longue ou avec des caractères de contrôle est ignorée, le tour reste accepté
  const r2 = await json(await appel("/api/tours", { methode: "POST", corps: { ...SEB, circuit: "Autre essai", cle: "x\u0001y" }, entetes: jeton() }));
  assert.equal(r2.ok, true);
  const t2 = (await json(await appel("/api/apex/mes-tours", { entetes: jeton() }))).tours.find((x) => x.circuit === "Autre essai");
  assert.equal(t2.cle, null);
});

test("chronos refusés : sans jeton, jeu inconnu, temps impossible, pas du JSON", async () => {
  assert.equal((await appel("/api/tours", { methode: "POST", corps: TOUR })).status, 401);
  assert.equal((await appel("/api/tours", { methode: "POST", corps: { ...TOUR, jeu: "xxx" }, entetes: jeton() })).status, 400);
  assert.equal((await appel("/api/tours", { methode: "POST", corps: { ...TOUR, temps_ms: 1000 }, entetes: jeton() })).status, 400);
  assert.equal((await appel("/api/tours", { methode: "POST", corps: "pas du json", entetes: jeton() })).status, 400);
});

test("setups : dépôt, liste, téléchargement, qui peut effacer", async () => {
  const contenu = '//VEH=C:\\Users\\laure\\Documents\\x.VEH\r\n[GENERAL]\r\nFuelSetting=55\r\n';
  const depot = { jeu: "lmu", circuit: TOUR.circuit, voiture: "Oreca 07", titre: "Course", nom_fichier: "../APEX Course.svm", contenu };
  assert.equal((await appel("/api/setups", { methode: "POST", corps: depot, entetes: session() })).status, 403); // depuis un autre site
  const { id } = await json(await appel("/api/setups", { methode: "POST", corps: depot, entetes: { ...session(), ...ORIGINE } }));
  assert.ok(id);
  assert.equal((await appel("/api/setups", { methode: "POST", corps: { ...depot, nom_fichier: "virus.exe" }, entetes: jeton() })).status, 400);
  assert.equal((await appel("/api/setups", { methode: "POST", corps: { ...depot, contenu: "x".repeat(70000) }, entetes: jeton() })).status, 400);
  const liste = await json(await appel("/api/setups?jeu=lmu", { entetes: session() }));
  assert.deepEqual([liste.setups[0].nom_fichier, liste.setups[0].moi, liste.setups[0].effacable], ["APEX Course.svm", true, true]);
  const dl = await appel(`/setups/${id}/telecharger`);
  assert.match(dl.headers.get("content-disposition"), /^attachment; filename="APEX Course\.svm"/);
  assert.equal(await dl.text(), contenu.replace("laure", "…")); // pas le nom du compte Windows
  // un autre joueur ne peut pas l'effacer, un modérateur si
  const autre = await env.DB.prepare("INSERT INTO sessions (hash, joueur, expire) VALUES (?, ?, ?)").bind(await empreinte("sessionautre0123456789abcdefghijk"), AUTRE, Date.now() + 3600000);
  await autre.run();
  const refus = await json(await appel(`/api/setups/${id}/effacer`, { methode: "POST", entetes: { ...session("sessionautre0123456789abcdefghijk"), ...ORIGINE } }));
  assert.equal(refus.efface, 0);
  assert.equal((await json(await appel(`/api/setups/${id}/effacer`, { methode: "POST", entetes: { ...session(SESSION_MODO), ...ORIGINE } }))).efface, 1);
});

test("relier Apex : le joueur dit oui sur le site, Apex reçoit son jeton une seule fois", async () => {
  const etat = "etatdapex1234567890abcdefghij";
  const r = await appel("/relier-apex?etat=" + etat);
  assert.equal(r.status, 302);
  assert.match(r.headers.get("location"), /^\/connexion\?retour=%2Frelier-apex/);
  assert.match(await (await appel("/relier-apex?etat=" + etat, { entetes: session() })).text(), /lolotuner/);
  assert.deepEqual(await json(await appel("/api/apex/attente", { methode: "POST", corps: { etat } })), { ok: true, pret: false });
  const form = { "content-type": "application/x-www-form-urlencoded" };
  assert.equal((await appel("/relier-apex", { methode: "POST", corps: "etat=" + etat, entetes: { ...session(), ...form } })).status, 403);
  assert.equal((await appel("/relier-apex", { methode: "POST", corps: "etat=" + etat, entetes: { ...session(), ...form, ...ORIGINE } })).status, 200);
  const ok = await json(await appel("/api/apex/attente", { methode: "POST", corps: { etat } }));
  assert.equal(ok.pret, true);
  assert.equal(ok.pseudo, "lolotuner");
  assert.equal((await json(await appel("/api/apex/attente", { methode: "POST", corps: { etat } }))).pret, false);
  assert.equal((await json(await appel("/api/apex/moi", { entetes: jeton(ok.jeton) }))).pseudo, "lolotuner");
  await appel("/api/apex/delier", { methode: "POST", entetes: jeton(ok.jeton) });
  assert.equal((await appel("/api/apex/moi", { entetes: jeton(ok.jeton) })).status, 401);
});

test("connexion : vers Discord, retour seulement sur le site", async () => {
  const r = await appel("/connexion?retour=" + encodeURIComponent("https://pirate.example/"));
  const lieu = new URL(r.headers.get("location"));
  assert.equal(lieu.origin + lieu.pathname, "https://discord.com/oauth2/authorize");
  assert.equal(lieu.searchParams.get("scope"), "identify");
  assert.equal(lieu.searchParams.get("redirect_uri"), SITE + "/connexion/retour");
  assert.match(r.headers.get("set-cookie"), new RegExp(`^etat=${lieu.searchParams.get("state")}%7C%2Fcompte;`));
  assert.equal((await appel("/connexion/retour?code=x&state=faux", { entetes: { cookie: "etat=vrai%7C%2Fcompte" } })).status, 400);
});

test("mon compte : pseudo, puis tout effacer", async () => {
  assert.equal((await json(await appel("/api/moi/pseudo", { methode: "POST", corps: { pseudo: "  Lolo   Tuner " }, entetes: { ...session(), ...ORIGINE } }))).pseudo, "Lolo Tuner");
  assert.equal((await appel("/api/moi/pseudo", { methode: "POST", corps: { pseudo: "x" }, entetes: { ...session(), ...ORIGINE } })).status, 400);
  const d = await json(await appel("/api/moi/donnees", { entetes: session() }));
  assert.equal(d.tours.length, 4); // Watkins Glen + Monza (test des voitures) + Sebring et Autre (récupérer mes records)
  assert.equal((await appel("/api/moi/effacer", { methode: "POST", entetes: session() })).status, 403);
  assert.equal((await appel("/api/moi/effacer", { methode: "POST", entetes: { ...session(), ...ORIGINE } })).status, 200);
  assert.equal((await json(await appel("/api/moi", { entetes: session() }))).connecte, false);
  assert.equal((await appel("/api/tours", { methode: "POST", corps: TOUR, entetes: jeton() })).status, 401);
  const c = await json(await appel("/api/classement?jeu=lmu&circuit=" + encodeURIComponent(TOUR.circuit)));
  assert.deepEqual(
    c.lignes.map((l) => l.pseudo),
    ["Autre"],
  );
});

test("en-têtes de sécurité et page introuvable", async () => {
  const r = await appel("/api/nexistepas");
  assert.equal(r.status, 404);
  assert.equal(r.headers.get("x-content-type-options"), "nosniff");
  assert.match(r.headers.get("content-security-policy"), /frame-ancestors 'none'/);
  assert.equal((await appel("/une-page-inconnue")).status, 404);
});

test("chiffres de l'accueil : en direct, gardés 5 minutes", async () => {
  const r = await appel("/api/chiffres");
  assert.equal(r.status, 200);
  assert.match(r.headers.get("cache-control"), /max-age=300/);
  const d = await json(r);
  assert.equal(d.ok, true);
  for (const k of ["pilotes", "records", "circuits", "setups", "trophees", "telechargements"]) assert.equal(typeof d[k], "number", k);
  assert.equal(d.jeux, 8);
});
