// Défi de la semaine : tirage, envoi des tours, clôture (podium), résultats pour le trophée d'Apex.
import assert from "node:assert/strict";
import { after, before, test } from "node:test";
import { getPlatformProxy } from "wrangler";
import worker, { debutSemaine, empreinte, idSemaine, texteAnnonce, tirage, tournerDefis, webhookDefi } from "../src/index.js";

const SITE = "https://apex.example";
let proxy;
let env;
const A = "444444444444444444";
const B = "555555555555555555";
const JA = "jetondefiA1234567890abcdefghijkl";
const JB = "jetondefiB1234567890abcdefghijkl";

function appel(chemin, { methode = "GET", corps, entetes = {} } = {}) {
  const init = { method: methode, headers: { ...entetes } };
  if (corps !== undefined) {
    init.body = JSON.stringify(corps);
    init.headers["content-type"] = "application/json";
  }
  return worker.fetch(new Request(SITE + chemin, init), env);
}
const jeton = (j) => ({ authorization: "Bearer " + j });

before(async () => {
  proxy = await getPlatformProxy({ configPath: "wrangler.jsonc", persist: false });
  env = { DB: proxy.env.DB, ASSETS: { fetch: async () => new Response("404") }, DISCORD_CLIENT_ID: "1", DISCORD_CLIENT_SECRET: "x", ADMIN_IDS: "" };
  await appel("/api/defi"); // crée les tables (pas encore de chronos : pas de défi)
  const t = Date.now();
  for (const [id, pseudo, jet] of [
    [A, "Alice", JA],
    [B, "Bob", JB],
  ]) {
    await env.DB.prepare("INSERT INTO joueurs (id, pseudo, cree_le, vu_le) VALUES (?, ?, ?, ?)").bind(id, pseudo, t, t).run();
    await env.DB.prepare("INSERT INTO jetons (hash, joueur, cree_le) VALUES (?, ?, ?)").bind(await empreinte(jet), id, t).run();
  }
});
after(async () => proxy?.dispose());

test("semaines : du lundi 0 h UTC au lundi suivant", () => {
  const d = debutSemaine(Date.UTC(2026, 11, 25, 15)); // vendredi 25/12/2026
  assert.equal(idSemaine(d), "2026-12-21");
  assert.equal(new Date(d).getUTCDay(), 1);
  assert.equal(debutSemaine(d), d);
});

test("tirage : reproductible, sans les circuits des défis d'avant", () => {
  const c = [
    { circuit: "Spa", groupe: "Hyper" },
    { circuit: "Monza", groupe: "LMP2" },
    { circuit: "Le Mans", groupe: "GT3" },
  ];
  const d = debutSemaine(Date.UTC(2026, 11, 25));
  assert.deepEqual(tirage(c, d), tirage([...c].reverse(), d));
  assert.equal(tirage(c, d, ["Spa", "Monza"]).circuit, "Le Mans");
  assert.ok(tirage(c, d, ["Spa", "Monza", "Le Mans"])); // tout déjà fait : on reprend quand même
  assert.equal(tirage([], d), null);
});

test("pas de chronos : pas de défi", async () => {
  const r = await (await appel("/api/defi")).json();
  assert.equal(r.defi, null);
});

test("défi : tirage parmi les chronos, meilleur tour gardé, rang, clôture et résultats", async () => {
  await appel("/api/tours", { methode: "POST", corps: { jeu: "lmu", circuit: "Spa-Francorchamps", voiture: "Toyota", classe: "Hyper", temps_ms: 125000 }, entetes: jeton(JA) });
  const d = (await (await appel("/api/defi")).json()).defi;
  assert.deepEqual([d.circuit, d.groupe, d.jeu], ["Spa-Francorchamps", "Hyper", "lmu"]);
  const tour = { semaine: d.semaine, jeu: "lmu", circuit: d.circuit, classe: d.groupe, voiture: "Toyota TR010", temps_ms: 124500 };
  let r = await (await appel("/api/apex/defi", { methode: "POST", corps: tour, entetes: jeton(JA) })).json();
  assert.deepEqual([r.meilleur, r.rang, r.pilotes], [124500, 1, 1]);
  r = await (await appel("/api/apex/defi", { methode: "POST", corps: { ...tour, temps_ms: 126000 }, entetes: jeton(JA) })).json();
  assert.equal(r.meilleur, 124500); // plus lent : pas gardé
  r = await (await appel("/api/apex/defi", { methode: "POST", corps: { ...tour, voiture: "Peugeot 9X8", temps_ms: 123900 }, entetes: jeton(JB) })).json();
  assert.deepEqual([r.rang, r.pilotes], [1, 2]);
  // mauvais circuit, mauvaise semaine
  assert.equal((await appel("/api/apex/defi", { methode: "POST", corps: { ...tour, circuit: "Monza" }, entetes: jeton(JA) })).status, 400);
  assert.equal((await appel("/api/apex/defi", { methode: "POST", corps: { ...tour, semaine: "2020-01-06" }, entetes: jeton(JA) })).status, 409);
  assert.equal((await appel("/api/apex/defi", { methode: "POST", corps: tour })).status, 401);
  const vue = await (await appel("/api/defi")).json();
  assert.deepEqual(
    vue.lignes.map((l) => [l.rang, l.pseudo, l.temps_ms]),
    [
      [1, "Bob", 123900],
      [2, "Alice", 124500],
    ],
  );
  assert.ok(!("joueur" in vue.lignes[0])); // les identifiants Discord ne sortent pas
  assert.ok(Number.isInteger(vue.lignes[0].quand)); // 28/12 : « fait il y a 12 min » sur la page
  // une semaine plus tard : clôture, podium gardé, rien posté sans réglage
  const res = await tournerDefis(env, d.fin + 60000);
  assert.equal(res.clotures, 1);
  assert.equal(res.annonce, "sans-reglage");
  assert.equal(res.role, "sans-reglage");
  const passe = (await (await appel("/api/defi")).json()).passes.find((p) => p.semaine === d.semaine);
  assert.deepEqual(
    passe.podium.map((p) => p.pseudo),
    ["Bob", "Alice"],
  );
  const moiB = await (await appel("/api/apex/defi/moi", { entetes: jeton(JB) })).json();
  assert.deepEqual([moiB.participations, moiB.podiums, moiB.victoires], [1, 1, 1]);
  const moiA = await (await appel("/api/apex/defi/moi", { entetes: jeton(JA) })).json();
  assert.deepEqual([moiA.participations, moiA.podiums, moiA.victoires], [1, 1, 0]);
  assert.equal((await tournerDefis(env, d.fin + 120000)).clotures, 0); // déjà clos
  // 28/12 : résultats clos mais jamais postés (webhook refusé) : rattrapés à la fois suivante, une seule fois
  const vus = [];
  const vrai = globalThis.fetch;
  globalThis.fetch = async (u, o) => (vus.push(JSON.parse(o.body).content), new Response(null, { status: 204 }));
  try {
    const e2 = { ...env, DISCORD_WEBHOOK_DEFI: " https://discord.com/api/webhooks/123456/abc-DEF_9 " };
    assert.equal((await tournerDefis(e2, d.fin + 180000)).annonce, "ok");
    assert.ok(vus[0].includes("Bob") && vus[0].includes("terminé"), vus[0]);
    assert.equal((await tournerDefis(e2, d.fin + 240000)).annonce, "rien"); // pas deux fois
  } finally {
    globalThis.fetch = vrai;
  }
});

test("lien du webhook : espaces, guillemets, Discord PTB acceptés ; le reste refusé", () => {
  const ok = "https://discord.com/api/webhooks/123456/abc-DEF_9";
  assert.equal(webhookDefi({ DISCORD_WEBHOOK_DEFI: ` ${ok}\n` }), ok);
  assert.equal(webhookDefi({ DISCORD_WEBHOOK_DEFI: `"${ok}"` }), ok);
  assert.ok(webhookDefi({ DISCORD_WEBHOOK_DEFI: "https://ptb.discord.com/api/webhooks/1/x" }));
  assert.equal(webhookDefi({ DISCORD_WEBHOOK_DEFI: "https://exemple.com/api/webhooks/1/x" }), null);
  assert.equal(webhookDefi({}), null);
});

test("annonce Discord : podium et nouveau défi, FR + EN", () => {
  const t = texteAnnonce(
    { circuit: "Spa", groupe: "Hyper" },
    [
      { pseudo: "Bob", temps_ms: 123900, voiture: "Peugeot" },
      { pseudo: "Alice", temps_ms: 124500, voiture: "Toyota" },
    ],
    { circuit: "Monza", groupe: "LMP2" },
  );
  assert.match(t, /🥇 Bob — 2:03\.900 \(Peugeot\)/);
  assert.match(t, /Nouveau défi \/ New challenge\*\* : Monza · LMP2/);
  assert.ok(t.length < 2000);
});

test("mur des soutiens : public en lecture, les modérateurs ajoutent et retirent", async () => {
  const MODO = "666666666666666666";
  const SES = "sessionsoutien1234567890abcdefgh";
  env.ADMIN_IDS = MODO;
  const t = Date.now();
  await env.DB.prepare("INSERT INTO joueurs (id, pseudo, cree_le, vu_le) VALUES (?, 'Modo', ?, ?)").bind(MODO, t, t).run();
  await env.DB.prepare("INSERT INTO sessions (hash, joueur, expire) VALUES (?, ?, ?)").bind(await empreinte(SES), MODO, t + 3600000).run();
  const modo = { cookie: "session=" + SES, origin: SITE };
  assert.equal((await appel("/api/admin/soutiens", { methode: "POST", corps: { nom: "Winnie" }, entetes: { origin: SITE } })).status, 403);
  const r = await (await appel("/api/admin/soutiens", { methode: "POST", corps: { nom: "Winnie" }, entetes: modo })).json();
  assert.deepEqual(r.soutiens.map((s) => s.nom), ["Winnie"]);
  const pub = await (await appel("/api/soutiens")).json();
  assert.deepEqual(pub.soutiens, [{ nom: "Winnie" }]); // pas d'identifiant pour le public
  await appel("/api/admin/soutiens", { methode: "POST", corps: { effacer: r.soutiens[0].id }, entetes: modo });
  assert.deepEqual((await (await appel("/api/soutiens")).json()).soutiens, []);
});

test("Ko-fi : un don public ajoute le nom au mur, une fois ; les dons privés, la boutique et les faux envois non", async () => {
  env.KOFI_TOKEN = "jeton-kofi-essai";
  const kofi = (d) =>
    worker.fetch(
      new Request(SITE + "/kofi", {
        method: "POST",
        headers: { "content-type": "application/x-www-form-urlencoded" },
        body: new URLSearchParams({ data: JSON.stringify(d) }).toString(),
      }),
      env,
    );
  const don = { verification_token: "jeton-kofi-essai", type: "Donation", is_public: true, from_name: "Jacky R.", email: "j@mail.fr" };
  assert.equal((await kofi(don)).status, 200);
  assert.equal((await kofi(don)).status, 200); // deuxième don : pas de doublon
  assert.equal((await kofi({ ...don, from_name: "Prive", is_public: false })).status, 200);
  assert.equal((await kofi({ ...don, from_name: "Boutique", type: "Shop Order" })).status, 200);
  assert.equal((await kofi({ ...don, from_name: "Jo Example", email: "jo.example@example.com" })).status, 200);
  assert.equal((await kofi({ ...don, from_name: "Pirate", verification_token: "faux" })).status, 403);
  const noms = (await (await appel("/api/soutiens")).json()).soutiens.map((s) => s.nom);
  assert.deepEqual(noms, ["Jacky R."]);
  delete env.KOFI_TOKEN;
  assert.equal((await kofi(don)).status, 503);
});
