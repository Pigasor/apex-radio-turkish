// Trophées envoyés par Apex et rôles Discord liés, sans internet : base D1 en mémoire, Discord imité (fetch remplacé).
// node --test test/*.test.js
import assert from "node:assert/strict";
import { after, before, beforeEach, test } from "node:test";
import { getPlatformProxy } from "wrangler";
import { MAX, TROPHEES } from "../public/trophees-liste.js";
import worker, { METADONNEES, chiffrer, dechiffrer, empreinte, lireTrophees } from "../src/index.js";

const SITE = "https://apex.example";
const ORIGINE = { origin: SITE };
const MOI = "111111111111111111";
const MODO = "222222222222222222";
const JETON = "jetonessai1234567890abcdefghijkl";
const SESSION = "sessionessai1234567890abcdefghij";
const SESSION_MODO = "sessionmodo01234567890abcdefghij";
let proxy;
let env;

// ------------------------------------------------------------------ Discord imité
const vraiFetch = globalThis.fetch;
let appels = [];
let discord = {};

function reponse(corps, status = 200) {
  return new Response(JSON.stringify(corps), { status, headers: { "content-type": "application/json" } });
}

function imiterDiscord() {
  globalThis.fetch = async (entree, init = {}) => {
    const u = String(entree instanceof Request ? entree.url : entree);
    if (!u.startsWith("https://discord.com/")) return vraiFetch(entree, init);
    const corps = init.body instanceof URLSearchParams ? Object.fromEntries(init.body) : init.body ? JSON.parse(init.body) : null;
    const appel = { methode: init.method || "GET", chemin: u.replace("https://discord.com/api/v10", "").replace("https://discord.com/api", ""), corps, auth: init.headers?.authorization };
    appels.push(appel);
    const f = discord[appel.chemin];
    return f ? f(appel) : reponse({ message: "inconnu" }, 404);
  };
}

function discordNormal() {
  discord = {
    "/oauth2/token": (a) =>
      a.corps.grant_type === "authorization_code"
        ? reponse({ access_token: "acces-1", refresh_token: "rafraichir-1", expires_in: 604800, scope: "identify role_connections.write", token_type: "Bearer" })
        : reponse({ access_token: "acces-2", refresh_token: "rafraichir-2", expires_in: 604800, scope: "identify role_connections.write", token_type: "Bearer" }),
    "/users/@me": () => reponse({ id: MOI, username: "lolotuner", global_name: "lolotuner" }),
    "/users/@me/applications/123456789/role-connection": () => reponse({ platform_name: "Apex Radio" }),
    "/oauth2/token/revoke": () => reponse({}),
    "/applications/123456789/role-connections/metadata": (a) => reponse(a.methode === "PUT" ? a.corps : []),
  };
}

function appel(chemin, { methode = "GET", corps, entetes = {} } = {}) {
  const init = { method: methode, headers: { ...entetes }, redirect: "manual" };
  if (corps !== undefined) {
    init.body = typeof corps === "string" ? corps : JSON.stringify(corps);
    if (typeof corps !== "string") init.headers["content-type"] = "application/json";
  }
  return worker.fetch(new Request(SITE + chemin, init), env);
}
const jeton = () => ({ authorization: "Bearer " + JETON });
const session = (s = SESSION) => ({ cookie: "session=" + s });
const json = async (r) => r.json();
const envoisRoles = () => appels.filter((a) => a.chemin.endsWith("/role-connection"));

/** Les trophées de Laurent (31 / 54) comme Apex les envoie. */
function tropheesLaurent() {
  const niveaux = { contact: 1, tuto: 1, course1: 1, rouleur: 2, heures: 1, habitue: 2, globe: 2, collection: 2, podium: 2, victoire: 2 };
  Object.assign(niveaux, { remontada: 3, endurance: 2, box: 0, atelier: 3, partage: 1, chrono: 3, propre: 0, relais: 0, bavard: 0, multijeux: 3 });
  return { niveaux, chiffres: { trophees: 31, heures: 46, victoires: 13, relais: 0, depuis: "2026-11-01" }, version: "1.5.9" };
}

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
  ]) {
    await env.DB.prepare("INSERT INTO joueurs (id, pseudo, cree_le, vu_le) VALUES (?, ?, ?, ?)").bind(id, pseudo, t, t).run();
  }
  for (const [s, j] of [
    [SESSION, MOI],
    [SESSION_MODO, MODO],
  ]) {
    await env.DB.prepare("INSERT INTO sessions (hash, joueur, expire) VALUES (?, ?, ?)").bind(await empreinte(s), j, t + 3600000).run();
  }
  await env.DB.prepare("INSERT INTO jetons (hash, joueur, cree_le) VALUES (?, ?, ?)").bind(await empreinte(JETON), MOI, t).run();
  imiterDiscord();
});

beforeEach(() => {
  appels = [];
  discordNormal();
});

after(async () => {
  globalThis.fetch = vraiFetch;
  await proxy?.dispose();
});

test("liste des trophées : 21 trophées, 57 niveaux", () => {
  assert.equal(TROPHEES.length, 21);
  assert.equal(MAX, 57);
  assert.equal(new Set(TROPHEES.map((t) => t.id)).size, 21);
});

test("trophées envoyés par Apex : vérifiés", () => {
  const t = lireTrophees(tropheesLaurent());
  assert.equal(t.total, 31);
  assert.equal(t.palier, 3); // Pilote confirmé
  assert.deepEqual(t.chiffres, { heures: 46, victoires: 13, relais: 0, depuis: "2026-11-01" });
  const mauvais = [
    null,
    { niveaux: [], chiffres: {} },
    { ...tropheesLaurent(), niveaux: { ...tropheesLaurent().niveaux, rouleur: 4 } }, // 3 niveaux au plus
    { ...tropheesLaurent(), niveaux: { ...tropheesLaurent().niveaux, tuto: 2 } },
    { ...tropheesLaurent(), niveaux: { ...tropheesLaurent().niveaux, box: 1.5 } },
    { ...tropheesLaurent(), chiffres: { ...tropheesLaurent().chiffres, heures: 3 } }, // ne va pas avec le niveau « Heures de vol »
    { ...tropheesLaurent(), chiffres: { ...tropheesLaurent().chiffres, victoires: -1 } },
    { ...tropheesLaurent(), chiffres: { ...tropheesLaurent().chiffres, depuis: "hier" } },
  ];
  for (const m of mauvais) assert.equal(lireTrophees(m), null, JSON.stringify(m));
  // un trophée inconnu (Apex plus récent que le site) est ignoré
  assert.equal(lireTrophees({ ...tropheesLaurent(), niveaux: { ...tropheesLaurent().niveaux, nouveau: 3 } }).total, 31);
});

test("clés Discord chiffrées avec la clé secrète du site", async () => {
  const c = await chiffrer(env, "acces-secret");
  assert.ok(!c.includes("acces-secret"));
  assert.equal(await dechiffrer(env, c), "acces-secret");
  assert.equal(await dechiffrer({ DISCORD_CLIENT_SECRET: "autre" }, c), null);
  assert.equal(await dechiffrer(env, "abime"), null);
});

test("trophées : reçus d'Apex, montrés dans le compte et au classement", async () => {
  assert.equal((await appel("/api/apex/trophees", { methode: "POST", corps: tropheesLaurent() })).status, 401);
  assert.equal((await appel("/api/apex/trophees", { methode: "POST", corps: { niveaux: {} }, entetes: jeton() })).status, 400);
  const r = await json(await appel("/api/apex/trophees", { methode: "POST", corps: tropheesLaurent(), entetes: jeton() }));
  assert.deepEqual(r, { ok: true, total: 31, palier: 3, role: "Pilote confirmé", discord: "non-relie" });
  assert.equal(appels.length, 0); // rôles pas reliés : rien vers Discord
  const d = await json(await appel("/api/moi/donnees", { entetes: session() }));
  assert.equal(d.trophees.total, 31);
  assert.equal(d.trophees.niveaux.remontada, 3);
  assert.equal(d.roles.relie, false);
  await appel("/api/tours", { methode: "POST", corps: { jeu: "lmu", circuit: "Fuji Speedway", voiture: "Oreca 07", classe: "LMP2", temps_ms: 91374 }, entetes: jeton() });
  const c = await json(await appel("/api/classement?jeu=lmu&circuit=Fuji%20Speedway"));
  assert.equal(c.lignes[0].trophees, 31);
});

test("PC réinitialisé (28/12) : les trophées renvoyés à zéro ne font rien perdre", async () => {
  await appel("/api/apex/trophees", { methode: "POST", corps: tropheesLaurent(), entetes: jeton() });
  const zero = { niveaux: { contact: 1 }, chiffres: { heures: 0, victoires: 0, relais: 0, depuis: "2026-12-28" }, version: "1.6.0" };
  const r = await json(await appel("/api/apex/trophees", { methode: "POST", corps: zero, entetes: jeton() }));
  assert.equal(r.total, 31);
  const d = await json(await appel("/api/moi/donnees", { entetes: session() }));
  assert.equal(d.trophees.niveaux.remontada, 3);
  assert.equal(d.trophees.chiffres.heures, 46);
  assert.equal(d.trophees.chiffres.depuis, "2026-11-01"); // la première séance reste la plus ancienne
});

test("rôles Discord : adresse de vérification, puis Discord reçoit les chiffres", async () => {
  const r = await appel("/roles-discord");
  const lieu = new URL(r.headers.get("location"));
  assert.equal(lieu.searchParams.get("scope"), "identify role_connections.write");
  assert.equal(lieu.searchParams.get("prompt"), null);
  const etat = lieu.searchParams.get("state");
  const cookieEtat = r.headers.get("set-cookie").match(/^etat=([^;]+)/)[1];
  assert.match(decodeURIComponent(cookieEtat), /\|\/compte\?roles=relies\|roles$/);
  const retour = await appel(`/connexion/retour?code=code-1&state=${etat}`, { entetes: { cookie: "etat=" + cookieEtat } });
  assert.equal(retour.status, 302);
  assert.equal(retour.headers.get("location"), "/compte?roles=relies");
  const [envoi] = envoisRoles();
  assert.equal(envoi.methode, "PUT");
  assert.equal(envoi.auth, "Bearer acces-1");
  assert.deepEqual(envoi.corps, {
    platform_name: "Apex Radio",
    platform_username: "lolotuner",
    metadata: { palier: "3", trophees: "31", heures: "46", victoires: "13", relais: "0" },
  });
  // les clés de Discord ne sont jamais gardées en clair
  const ligne = await env.DB.prepare("SELECT * FROM roles_discord WHERE joueur = ?").bind(MOI).first();
  assert.ok(!ligne.acces.includes("acces-1") && !ligne.rafraichir.includes("rafraichir-1"));
  assert.equal((await json(await appel("/api/moi/donnees", { entetes: session() }))).roles.relie, true);
});

test("rôles Discord : mis à jour seulement quand les trophées changent", async () => {
  const pareil = await json(await appel("/api/apex/trophees", { methode: "POST", corps: tropheesLaurent(), entetes: jeton() }));
  assert.equal(pareil.discord, "ok");
  assert.equal(envoisRoles().length, 0); // rien de neuf : rien envoyé
  const t = tropheesLaurent();
  t.niveaux.box = 1; // 32 trophées
  assert.equal((await json(await appel("/api/apex/trophees", { methode: "POST", corps: t, entetes: jeton() }))).discord, "ok");
  assert.equal(envoisRoles().length, 1);
  assert.equal(envoisRoles()[0].corps.metadata.trophees, "32");
});

test("rôles Discord : clé expirée renouvelée, autorisation retirée = lien oublié", async () => {
  await env.DB.prepare("UPDATE roles_discord SET expire = 0, envoye = NULL WHERE joueur = ?").bind(MOI).run();
  await appel("/api/apex/trophees", { methode: "POST", corps: tropheesLaurent(), entetes: jeton() });
  assert.deepEqual(
    appels.map((a) => a.chemin),
    ["/oauth2/token", "/users/@me/applications/123456789/role-connection"],
  );
  assert.equal(appels[0].corps.grant_type, "refresh_token");
  assert.equal(appels[0].corps.refresh_token, "rafraichir-1");
  assert.equal(appels[1].auth, "Bearer acces-2");
  // le joueur a retiré Apex Radio de ses applications Discord
  appels = [];
  discord["/users/@me/applications/123456789/role-connection"] = () => reponse({ message: "401: Unauthorized" }, 401);
  discord["/oauth2/token"] = () => reponse({ error: "invalid_grant" }, 400);
  const t = tropheesLaurent();
  t.niveaux.box = 2;
  assert.equal((await json(await appel("/api/apex/trophees", { methode: "POST", corps: t, entetes: jeton() }))).discord, "non-relie");
  assert.equal(await env.DB.prepare("SELECT COUNT(*) AS n FROM roles_discord").first("n"), 0);
});

test("rôles Discord : délier depuis le site", async () => {
  const r = await appel("/roles-discord");
  const lieu = new URL(r.headers.get("location"));
  const cookieEtat = r.headers.get("set-cookie").match(/^etat=([^;]+)/)[1];
  await appel(`/connexion/retour?code=code-2&state=${lieu.searchParams.get("state")}`, { entetes: { cookie: "etat=" + cookieEtat } });
  appels = [];
  assert.equal((await appel("/api/moi/delier-discord", { methode: "POST", entetes: session() })).status, 403); // pas depuis le site
  assert.equal((await appel("/api/moi/delier-discord", { methode: "POST", entetes: { ...session(), ...ORIGINE } })).status, 200);
  assert.deepEqual(envoisRoles()[0].corps, { platform_name: "Apex Radio", metadata: {} }); // rôles retirés
  assert.ok(appels.some((a) => a.chemin === "/oauth2/token/revoke"));
  assert.equal(await env.DB.prepare("SELECT COUNT(*) AS n FROM roles_discord").first("n"), 0);
});

test("critères des rôles : seulement les modérateurs, avec le jeton du bot", async () => {
  assert.equal((await appel("/api/admin/roles-discord", { methode: "POST", entetes: { ...session(), ...ORIGINE } })).status, 403);
  assert.equal((await appel("/api/admin/roles-discord", { methode: "POST", entetes: { ...session(SESSION_MODO), ...ORIGINE } })).status, 503);
  env.DISCORD_BOT_TOKEN = "bot-essai";
  try {
    assert.equal((await appel("/api/admin/roles-discord", { methode: "POST", entetes: session(SESSION_MODO) })).status, 403); // pas depuis le site
    const r = await json(await appel("/api/admin/roles-discord", { methode: "POST", entetes: { ...session(SESSION_MODO), ...ORIGINE } }));
    assert.equal(r.criteres.length, 5);
    const [envoi] = appels;
    assert.equal(envoi.methode, "PUT");
    assert.equal(envoi.auth, "Bot bot-essai");
    assert.deepEqual(
      envoi.corps.map((m) => [m.key, m.type]),
      [
        ["palier", 3],
        ["trophees", 2],
        ["heures", 2],
        ["victoires", 2],
        ["relais", 2],
      ],
    );
    for (const m of METADONNEES) {
      assert.match(m.key, /^[a-z0-9_]{1,50}$/);
      assert.ok(m.name.length <= 100 && m.description.length <= 200);
    }
  } finally {
    delete env.DISCORD_BOT_TOKEN;
  }
});

test("tout effacer : trophées et rôles Discord aussi", async () => {
  await env.DB.prepare("INSERT INTO roles_discord (joueur, acces, rafraichir, expire, envoye, cree_le) VALUES (?, ?, ?, ?, NULL, ?)")
    .bind(MOI, await chiffrer(env, "acces-3"), await chiffrer(env, "rafraichir-3"), Date.now() + 3600000, Date.now())
    .run();
  assert.equal((await appel("/api/moi/effacer", { methode: "POST", entetes: { ...session(), ...ORIGINE } })).status, 200);
  assert.ok(appels.some((a) => a.chemin === "/oauth2/token/revoke"));
  for (const t of ["trophees", "roles_discord"]) assert.equal(await env.DB.prepare(`SELECT COUNT(*) AS n FROM ${t}`).first("n"), 0, t);
});
