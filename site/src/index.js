// Site Apex Radio : classement des chronos, partage de setups, connexion avec Discord.
// Un Worker Cloudflare + une base D1 (env.DB) + les pages fixes du dossier public/ (env.ASSETS).
// Réglages à mettre dans Cloudflare (jamais dans le code) : DISCORD_CLIENT_ID, DISCORD_CLIENT_SECRET (secret),
// ADMIN_IDS (identifiants Discord des modérateurs, séparés par des virgules), DISCORD_BOT_TOKEN (secret, seulement pour
// envoyer à Discord les critères des rôles liés, bouton dans « Mon compte » des modérateurs, et le rôle du champion du défi),
// KOFI_TOKEN (secret : jeton de vérification du webhook Ko-fi, mur des soutiens), DISCORD_WEBHOOK_DEFI (secret : salon de l'annonce du défi), DISCORD_GUILD_ID et DISCORD_ROLE_CHAMPION (rôle du gagnant).
import { MAX, PALIERS, TROPHEES, palier } from "../public/trophees-liste.js";
import { SCHEMA } from "./schema.js";

export const JEUX = {
  lmu: "Le Mans Ultimate",
  acevo: "Assetto Corsa EVO",
  ac: "Assetto Corsa",
  iracing: "iRacing",
  acc: "Assetto Corsa Competizione",
  ams2: "Automobilista 2",
  r3e: "RaceRoom",
  rf2: "rFactor 2",
};
const JOUR = 86400 * 1000;
const SESSION_JOURS = 30;
const LIAISON_MIN = 10;
const MAX_SETUP = 64 * 1024; // un setup LMU fait environ 6 Ko
const MAX_SETUPS_JOUEUR = 300;
const MAX_TOURS_JOUEUR = 2000;
const EXT_SETUP = [".svm", ".json", ".ini"];
const DISCORD_API = "https://discord.com/api/v10";
const MAX_CHIFFRE = 1000000;

// ------------------------------------------------------------------ outils
const enc = new TextEncoder();

export function b64url(bytes) {
  let s = "";
  for (const x of bytes) s += String.fromCharCode(x);
  return btoa(s).replace(/\+/g, "-").replace(/\//g, "_").replace(/=+$/, "");
}

export function aleatoire(n = 32) {
  const b = new Uint8Array(n);
  crypto.getRandomValues(b);
  return b64url(b);
}

function deb64url(s) {
  const t = atob(String(s).replace(/-/g, "+").replace(/_/g, "/"));
  return Uint8Array.from(t, (c) => c.charCodeAt(0));
}

/** Clé de chiffrement des clés Discord gardées pour les rôles liés : tirée de la clé secrète du site (jamais dans la base). */
async function cleRoles(env) {
  const h = await crypto.subtle.digest("SHA-256", enc.encode("apex-roles-discord|" + env.DISCORD_CLIENT_SECRET));
  return crypto.subtle.importKey("raw", h, "AES-GCM", false, ["encrypt", "decrypt"]);
}

export async function chiffrer(env, t) {
  const iv = new Uint8Array(12);
  crypto.getRandomValues(iv);
  const c = await crypto.subtle.encrypt({ name: "AES-GCM", iv }, await cleRoles(env), enc.encode(t));
  return b64url(iv) + "." + b64url(new Uint8Array(c));
}

/** null si illisible (clé secrète changée, donnée abîmée) */
export async function dechiffrer(env, s) {
  try {
    const [iv, c] = String(s).split(".");
    return new TextDecoder().decode(await crypto.subtle.decrypt({ name: "AES-GCM", iv: deb64url(iv) }, await cleRoles(env), deb64url(c)));
  } catch {
    return null;
  }
}

export async function empreinte(texte) {
  const h = await crypto.subtle.digest("SHA-256", enc.encode(texte));
  return b64url(new Uint8Array(h));
}

/** Texte d'une seule ligne, sans caractères de contrôle, entre min et max caractères (sinon null). */
export function texte(v, max, min = 1) {
  if (typeof v !== "string") return null;
  const t = v
    .replace(/[\u0000-\u001f\u007f]/g, " ")
    .replace(/\s+/g, " ")
    .trim();
  return t.length >= min && t.length <= max ? t : null;
}

/** Chemin du site seulement (« /compte », « /relier-apex?etat=… ») : jamais une autre adresse. */
export function cheminSur(r) {
  return typeof r === "string" && r.length <= 300 && /^\/(?![/\\])[^\s\\]*$/.test(r) ? r : null;
}

export function echapper(s) {
  return String(s).replace(/[&<>"']/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" })[c]);
}

/** Nom de fichier sans chemin ni caractère gênant, avec une extension de setup connue (sinon null). */
export function nomFichier(v) {
  const t = texte(v, 80);
  if (!t) return null;
  const n = t.split(/[\\/]/).pop().replace(/[^\p{L}\p{N} ._()#+-]/gu, "_").replace(/^\.+/, "");
  const ext = n.slice(n.lastIndexOf(".")).toLowerCase();
  return n.length > ext.length && EXT_SETUP.includes(ext) ? n : null;
}

/** Contenu d'un setup : du texte (pas de fichier binaire), sans le nom du compte Windows dans les chemins. */
export function contenuSetup(v) {
  if (typeof v !== "string" || !v.length || v.includes("\u0000")) return null;
  if (enc.encode(v).length > MAX_SETUP) return null;
  return v.replace(/([A-Za-z]:[\\/]+Users[\\/]+)[^\\/\r\n]+/gi, "$1…");
}

function json(data, status = 200, headers) {
  const h = new Headers(headers);
  h.set("content-type", "application/json; charset=utf-8");
  h.set("cache-control", "no-store");
  return new Response(JSON.stringify(data), { status, headers: h });
}

function erreur(status, code, message) {
  return json({ ok: false, erreur: code, message }, status);
}

function cookies(req) {
  const out = {};
  for (const part of (req.headers.get("cookie") || "").split(";")) {
    const i = part.indexOf("=");
    if (i > 0) {
      try {
        out[part.slice(0, i).trim()] = decodeURIComponent(part.slice(i + 1).trim());
      } catch {
        /* cookie illisible : ignoré */
      }
    }
  }
  return out;
}

function cookie(nom, valeur, maxAge) {
  return `${nom}=${encodeURIComponent(valeur)}; Path=/; HttpOnly; Secure; SameSite=Lax; Max-Age=${maxAge}`;
}

/** Les envois faits depuis les pages du site doivent venir du site lui-même (contre les formulaires piégés ailleurs). */
function memeOrigine(req) {
  const o = req.headers.get("origin");
  return !!o && o === new URL(req.url).origin;
}

async function lireJson(req, max) {
  const n = Number(req.headers.get("content-length") || 0);
  if (n > max) return null;
  const t = await req.text();
  if (t.length > max) return null;
  try {
    const d = JSON.parse(t);
    return d && typeof d === "object" && !Array.isArray(d) ? d : null;
  } catch {
    return null;
  }
}

function redirection(lieu, status = 302, headers) {
  const h = new Headers(headers);
  h.set("location", lieu);
  return new Response(null, { status, headers: h });
}

function estAdmin(env, j) {
  return !!j && (env.ADMIN_IDS || "").split(",").map((s) => s.trim()).filter(Boolean).includes(j.id);
}

async function joueurSession(req, env) {
  const s = cookies(req).session;
  if (!s || s.length > 100) return null;
  return (
    (await env.DB.prepare("SELECT j.* FROM sessions s JOIN joueurs j ON j.id = s.joueur WHERE s.hash = ? AND s.expire > ?")
      .bind(await empreinte(s), Date.now())
      .first()) || null
  );
}

async function joueurJeton(req, env) {
  const m = (req.headers.get("authorization") || "").match(/^Bearer ([A-Za-z0-9_-]{20,100})$/);
  if (!m) return null;
  return (await env.DB.prepare("SELECT j.* FROM jetons t JOIN joueurs j ON j.id = t.joueur WHERE t.hash = ?").bind(await empreinte(m[1])).first()) || null;
}

// ------------------------------------------------------------------ pages faites par le Worker (connexion, liaison)
const STYLE_PAGE =
  "body{margin:0;background:#06070B;color:#E8EDF5;font:16px/1.5 'Segoe UI',system-ui,sans-serif;display:grid;place-items:center;min-height:100vh}" +
  "main{max-width:460px;padding:32px;background:#0B0F16;border:1px solid #1A2330;border-radius:16px;text-align:center}" +
  "h1{font-size:20px;letter-spacing:.08em;color:#00E5FF}p{color:#9AA6B8}button,a.b{display:inline-block;margin-top:12px;padding:12px 22px;border:0;" +
  "border-radius:999px;background:#00E5FF;color:#06070B;font-weight:700;font-size:15px;cursor:pointer;text-decoration:none}img{width:56px;height:56px}";

function page(titre, corps, status = 200) {
  const html =
    `<!doctype html><html lang="fr"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">` +
    `<title>${echapper(titre)} · Apex Radio</title><link rel="icon" href="/favicon.svg"><style>${STYLE_PAGE}</style></head>` +
    `<body><main><img src="/logo.svg" alt=""><h1>${echapper(titre)}</h1>${corps}</main></body></html>`;
  return new Response(html, { status, headers: { "content-type": "text/html; charset=utf-8", "cache-control": "no-store" } });
}

function pageMessage(fr, en, status) {
  return page("Apex Radio", `<p>${echapper(fr)}</p><p lang="en">${echapper(en)}</p><a class="b" href="/">Accueil · Home</a>`, status);
}

// ------------------------------------------------------------------ connexion avec Discord
// /connexion : se connecter au site (droit « identify » seulement, la clé de Discord est oubliée tout de suite).
// /roles-discord : adresse de vérification des rôles liés (Developer Portal → « Linked Roles Verification URL ») ; en plus,
// le droit « role_connections.write » : le site garde alors la clé de Discord (chiffrée) pour lui dire les chiffres du joueur.
async function connexion(req, env, url, roles = false) {
  if (!env.DISCORD_CLIENT_ID || !env.DISCORD_CLIENT_SECRET) {
    return pageMessage("La connexion avec Discord n'est pas encore réglée sur ce site.", "Discord login isn't set up on this site yet.", 503);
  }
  const etat = aleatoire(18);
  const retour = (cheminSur(url.searchParams.get("retour")) || (roles ? "/compte?roles=relies" : "/compte")).replace(/\|/g, "");
  const auth = new URL("https://discord.com/oauth2/authorize");
  const q = {
    response_type: "code",
    client_id: env.DISCORD_CLIENT_ID,
    scope: roles ? "identify role_connections.write" : "identify",
    state: etat,
    redirect_uri: url.origin + "/connexion/retour",
  };
  if (!roles) q.prompt = "none";
  auth.search = new URLSearchParams(q).toString();
  return redirection(auth.toString(), 302, { "set-cookie": cookie("etat", (roles ? [etat, retour, "roles"] : [etat, retour]).join("|"), 600) });
}

async function connexionRetour(req, env, url) {
  const [etat, retour, mode] = (cookies(req).etat || "").split("|");
  if (!etat || url.searchParams.get("state") !== etat) {
    return pageMessage("La connexion a expiré : recommence.", "The login expired: please try again.", 400);
  }
  const code = url.searchParams.get("code");
  if (!code) return redirection(cheminSur(retour) || "/", 302, { "set-cookie": cookie("etat", "", 0) }); // refusé sur Discord
  const rep = await fetch("https://discord.com/api/oauth2/token", {
    method: "POST",
    headers: { "content-type": "application/x-www-form-urlencoded" },
    body: new URLSearchParams({
      grant_type: "authorization_code",
      code,
      redirect_uri: url.origin + "/connexion/retour",
      client_id: env.DISCORD_CLIENT_ID,
      client_secret: env.DISCORD_CLIENT_SECRET,
    }),
  });
  if (!rep.ok) return pageMessage("Discord a refusé la connexion : recommence.", "Discord refused the login: please try again.", 502);
  const cles = await rep.json();
  const { access_token } = cles;
  const moi = await fetch("https://discord.com/api/users/@me", { headers: { authorization: "Bearer " + access_token } });
  if (!moi.ok) return pageMessage("Discord n'a pas donné ton compte : recommence.", "Discord didn't share your account: please try again.", 502);
  const u = await moi.json();
  if (!/^\d{5,25}$/.test(String(u.id || ""))) return pageMessage("Compte Discord illisible.", "Unreadable Discord account.", 502);
  // connexion simple : on ne garde rien d'autre de Discord, le jeton d'accès est oublié ici
  const maintenant = Date.now();
  const pseudo = texte(u.global_name || u.username || "", 32) || "Pilote";
  await env.DB.prepare("INSERT INTO joueurs (id, pseudo, cree_le, vu_le) VALUES (?, ?, ?, ?) ON CONFLICT(id) DO UPDATE SET vu_le = excluded.vu_le")
    .bind(u.id, pseudo, maintenant, maintenant)
    .run();
  const s = aleatoire(32);
  await env.DB.batch([
    env.DB.prepare("INSERT INTO sessions (hash, joueur, expire) VALUES (?, ?, ?)").bind(await empreinte(s), u.id, maintenant + SESSION_JOURS * JOUR),
    env.DB.prepare("DELETE FROM sessions WHERE expire < ?").bind(maintenant),
  ]);
  const h = new Headers();
  h.append("set-cookie", cookie("session", s, SESSION_JOURS * 86400));
  h.append("set-cookie", cookie("etat", "", 0));
  if (mode === "roles") {
    // rôles liés : on garde les clés (chiffrées) et on dit tout de suite à Discord où en est le joueur
    if (!String(cles.scope || "").split(" ").includes("role_connections.write") || !cles.refresh_token) {
      return pageMessage("Discord n'a pas donné le droit de mettre à jour tes rôles : recommence.", "Discord didn't allow updating your roles: please try again.", 400);
    }
    await env.DB.prepare(
      `INSERT INTO roles_discord (joueur, acces, rafraichir, expire, envoye, cree_le) VALUES (?, ?, ?, ?, NULL, ?)
       ON CONFLICT(joueur) DO UPDATE SET acces = excluded.acces, rafraichir = excluded.rafraichir, expire = excluded.expire, envoye = NULL`,
    )
      .bind(u.id, await chiffrer(env, access_token), await chiffrer(env, cles.refresh_token), maintenant + (Number(cles.expires_in) || 3600) * 1000, maintenant)
      .run();
    try {
      await envoyerRoles(env, u.id);
    } catch (e) {
      console.error("roles", e && e.stack ? e.stack : e); // on réessaiera au prochain envoi de trophées
    }
  }
  return redirection(cheminSur(retour) || "/compte", 302, h);
}

// ------------------------------------------------------------------ rôles Discord liés (Linked Roles)
/** Ce que Discord compare aux critères des rôles (5 au plus, enregistrés par un modérateur avec le bouton de « Mon compte »). */
export const METADONNEES = [
  {
    key: "palier",
    type: 3, // égal à
    name: "Palier Apex (1 à 5)",
    name_localizations: { "en-US": "Apex level (1 to 5)", "en-GB": "Apex level (1 to 5)" },
    description: "1 Rookie, 2 Pilote, 3 Pilote confirmé, 4 Pro, 5 Légende (selon le nombre de trophées Apex)",
    description_localizations: {
      "en-US": "1 Rookie, 2 Pilote, 3 Pilote confirmé, 4 Pro, 5 Légende (from the number of Apex trophies)",
      "en-GB": "1 Rookie, 2 Pilote, 3 Pilote confirmé, 4 Pro, 5 Légende (from the number of Apex trophies)",
    },
  },
  {
    key: "trophees",
    type: 2, // au moins
    name: "Trophées Apex",
    name_localizations: { "en-US": "Apex trophies", "en-GB": "Apex trophies" },
    description: `Nombre de trophées Apex Radio (sur ${MAX})`,
    description_localizations: { "en-US": `Number of Apex Radio trophies (out of ${MAX})`, "en-GB": `Number of Apex Radio trophies (out of ${MAX})` },
  },
  {
    key: "heures",
    type: 2,
    name: "Heures avec Apex",
    name_localizations: { "en-US": "Hours with Apex", "en-GB": "Hours with Apex" },
    description: "Heures au volant avec Apex Radio",
    description_localizations: { "en-US": "Hours at the wheel with Apex Radio", "en-GB": "Hours at the wheel with Apex Radio" },
  },
  {
    key: "victoires",
    type: 2,
    name: "Victoires avec Apex",
    name_localizations: { "en-US": "Wins with Apex", "en-GB": "Wins with Apex" },
    description: "Victoires en course avec Apex Radio",
    description_localizations: { "en-US": "Race wins with Apex Radio", "en-GB": "Race wins with Apex Radio" },
  },
  {
    key: "relais",
    type: 2,
    name: "Relais en équipe",
    name_localizations: { "en-US": "Team stints", "en-GB": "Team stints" },
    description: "Relais faits en équipe avec Apex Radio",
    description_localizations: { "en-US": "Team stints driven with Apex Radio", "en-GB": "Team stints driven with Apex Radio" },
  },
];

/** Clé d'accès Discord valable pour ce joueur (renouvelée si besoin), ou null si le lien n'existe plus. */
async function accesDiscord(env, joueur, forcer = false) {
  const r = await env.DB.prepare("SELECT * FROM roles_discord WHERE joueur = ?").bind(joueur).first();
  if (!r) return null;
  if (!forcer && r.expire > Date.now() + 60000) {
    const a = await dechiffrer(env, r.acces);
    if (a) return a;
  }
  const rafraichir = await dechiffrer(env, r.rafraichir);
  if (!rafraichir) {
    await env.DB.prepare("DELETE FROM roles_discord WHERE joueur = ?").bind(joueur).run();
    return null;
  }
  const rep = await fetch(DISCORD_API + "/oauth2/token", {
    method: "POST",
    headers: { "content-type": "application/x-www-form-urlencoded" },
    body: new URLSearchParams({ grant_type: "refresh_token", refresh_token: rafraichir, client_id: env.DISCORD_CLIENT_ID, client_secret: env.DISCORD_CLIENT_SECRET }),
  });
  if (rep.status === 400 || rep.status === 401) {
    await env.DB.prepare("DELETE FROM roles_discord WHERE joueur = ?").bind(joueur).run(); // le joueur a retiré l'autorisation
    return null;
  }
  if (!rep.ok) throw new Error("discord token " + rep.status);
  const c = await rep.json();
  await env.DB.prepare("UPDATE roles_discord SET acces = ?, rafraichir = ?, expire = ? WHERE joueur = ?")
    .bind(await chiffrer(env, c.access_token), await chiffrer(env, c.refresh_token || rafraichir), Date.now() + (Number(c.expires_in) || 3600) * 1000, joueur)
    .run();
  return c.access_token;
}

/** Chiffres du joueur pour Discord (des textes, comme Discord les veut). */
export function chiffresRoles(t) {
  const c = t ? JSON.parse(t.chiffres) : {};
  return {
    palier: String(t ? t.palier : 0),
    trophees: String(t ? t.total : 0),
    heures: String(c.heures || 0),
    victoires: String(c.victoires || 0),
    relais: String(c.relais || 0),
  };
}

/** Dit à Discord où en est le joueur (s'il a relié ses rôles) : « ok », « non-relie » ou « erreur ». */
async function envoyerRoles(env, joueur) {
  const r = await env.DB.prepare("SELECT envoye FROM roles_discord WHERE joueur = ?").bind(joueur).first();
  if (!r) return "non-relie";
  const [t, j] = await env.DB.batch([
    env.DB.prepare("SELECT total, palier, chiffres FROM trophees WHERE joueur = ?").bind(joueur),
    env.DB.prepare("SELECT pseudo FROM joueurs WHERE id = ?").bind(joueur),
  ]);
  const corps = { platform_name: "Apex Radio", platform_username: j.results[0]?.pseudo || "Pilote", metadata: chiffresRoles(t.results[0]) };
  const empreinteCorps = JSON.stringify(corps);
  if (r.envoye === empreinteCorps) return "ok"; // rien de neuf
  for (const forcer of [false, true]) {
    const acces = await accesDiscord(env, joueur, forcer);
    if (!acces) return "non-relie";
    const rep = await fetch(`${DISCORD_API}/users/@me/applications/${env.DISCORD_CLIENT_ID}/role-connection`, {
      method: "PUT",
      headers: { authorization: "Bearer " + acces, "content-type": "application/json" },
      body: empreinteCorps,
    });
    if (rep.ok) {
      await env.DB.prepare("UPDATE roles_discord SET envoye = ? WHERE joueur = ?").bind(empreinteCorps, joueur).run();
      return "ok";
    }
    if (rep.status !== 401) {
      console.error("roles discord", rep.status, (await rep.text()).slice(0, 300));
      return "erreur";
    }
  }
  return "erreur";
}

/** Oublier le lien avec Discord : rôles liés retirés (chiffres vides), autorisation rendue, clés effacées. */
async function oublierRoles(env, joueur) {
  try {
    const acces = await accesDiscord(env, joueur);
    if (acces) {
      await fetch(`${DISCORD_API}/users/@me/applications/${env.DISCORD_CLIENT_ID}/role-connection`, {
        method: "PUT",
        headers: { authorization: "Bearer " + acces, "content-type": "application/json" },
        body: JSON.stringify({ platform_name: "Apex Radio", metadata: {} }),
      });
      const r = await env.DB.prepare("SELECT rafraichir FROM roles_discord WHERE joueur = ?").bind(joueur).first();
      const rafraichir = r && (await dechiffrer(env, r.rafraichir));
      if (rafraichir) {
        await fetch(DISCORD_API + "/oauth2/token/revoke", {
          method: "POST",
          headers: { "content-type": "application/x-www-form-urlencoded" },
          body: new URLSearchParams({ token: rafraichir, token_type_hint: "refresh_token", client_id: env.DISCORD_CLIENT_ID, client_secret: env.DISCORD_CLIENT_SECRET }),
        });
      }
    }
  } catch (e) {
    console.error("oublier roles", e && e.stack ? e.stack : e);
  }
  await env.DB.prepare("DELETE FROM roles_discord WHERE joueur = ?").bind(joueur).run();
}

async function delierDiscord(req, env) {
  if (!memeOrigine(req)) return erreur(403, "origine", "Envoi refusé");
  const j = await joueurSession(req, env);
  if (!j) return erreur(401, "session", "Connecte-toi d'abord");
  await oublierRoles(env, j.id);
  return json({ ok: true });
}

/** Modérateurs : envoyer à Discord (ou relire) les critères des rôles liés. Il faut le secret DISCORD_BOT_TOKEN dans Cloudflare. */
async function criteresDiscord(req, env) {
  if (req.method === "POST" && !memeOrigine(req)) return erreur(403, "origine", "Envoi refusé");
  const j = await joueurSession(req, env);
  if (!estAdmin(env, j)) return erreur(403, "admin", "Réservé aux modérateurs");
  if (!env.DISCORD_BOT_TOKEN) return erreur(503, "bot", "Il manque le secret DISCORD_BOT_TOKEN dans Cloudflare");
  const rep = await fetch(`${DISCORD_API}/applications/${env.DISCORD_CLIENT_ID}/role-connections/metadata`, {
    method: req.method === "POST" ? "PUT" : "GET",
    headers: { authorization: "Bot " + env.DISCORD_BOT_TOKEN, "content-type": "application/json" },
    body: req.method === "POST" ? JSON.stringify(METADONNEES) : undefined,
  });
  const d = await rep.json().catch(() => null);
  if (!rep.ok) return erreur(502, "discord", `Discord a refusé (${rep.status}) : ${JSON.stringify(d).slice(0, 300)}`);
  return json({ ok: true, criteres: d });
}

async function deconnexion(req, env) {
  if (!memeOrigine(req)) return erreur(403, "origine", "Envoi refusé");
  const s = cookies(req).session;
  if (s) await env.DB.prepare("DELETE FROM sessions WHERE hash = ?").bind(await empreinte(s)).run();
  return json({ ok: true }, 200, { "set-cookie": cookie("session", "", 0) });
}

// ------------------------------------------------------------------ mon compte
async function moi(req, env) {
  const j = await joueurSession(req, env);
  if (!j) return json({ ok: true, connecte: false, discord: !!(env.DISCORD_CLIENT_ID && env.DISCORD_CLIENT_SECRET) });
  return json({ ok: true, connecte: true, pseudo: j.pseudo, admin: estAdmin(env, j), depuis: j.cree_le });
}

async function mesDonnees(req, env) {
  const j = await joueurSession(req, env);
  if (!j) return erreur(401, "session", "Connecte-toi d'abord");
  const [tours, setups, apex, tro, roles, defis] = await env.DB.batch([
    env.DB.prepare("SELECT jeu, circuit, groupe, voiture, temps_ms, quand FROM tours WHERE joueur = ? ORDER BY quand DESC").bind(j.id),
    env.DB.prepare("SELECT id, jeu, circuit, voiture, titre, nom_fichier, taille, quand, telechargements FROM setups WHERE joueur = ? ORDER BY quand DESC").bind(j.id),
    env.DB.prepare("SELECT COUNT(*) AS n FROM jetons WHERE joueur = ?").bind(j.id),
    env.DB.prepare("SELECT total, palier, niveaux, chiffres, quand FROM trophees WHERE joueur = ?").bind(j.id),
    env.DB.prepare("SELECT cree_le FROM roles_discord WHERE joueur = ?").bind(j.id),
    env.DB.prepare("SELECT t.semaine, d.circuit, d.groupe, t.voiture, t.temps_ms, t.quand FROM defi_tours t JOIN defis d ON d.semaine = t.semaine WHERE t.joueur = ? ORDER BY t.semaine DESC").bind(j.id),
  ]);
  const t = tro.results[0];
  return json({
    ok: true,
    pseudo: j.pseudo,
    depuis: j.cree_le,
    tours: tours.results,
    setups: setups.results,
    apex: apex.results[0].n,
    trophees: t ? { total: t.total, max: MAX, palier: t.palier, niveaux: JSON.parse(t.niveaux), chiffres: JSON.parse(t.chiffres), quand: t.quand } : null,
    roles: { relie: !!roles.results[0], depuis: roles.results[0]?.cree_le || null },
    defis: defis.results,
    admin: estAdmin(env, j),
  });
}

async function changerPseudo(req, env) {
  if (!memeOrigine(req)) return erreur(403, "origine", "Envoi refusé");
  const j = await joueurSession(req, env);
  if (!j) return erreur(401, "session", "Connecte-toi d'abord");
  const d = await lireJson(req, 1024);
  const pseudo = d && texte(d.pseudo, 32, 2);
  if (!pseudo) return erreur(400, "pseudo", "Pseudo de 2 à 32 caractères");
  await env.DB.prepare("UPDATE joueurs SET pseudo = ? WHERE id = ?").bind(pseudo, j.id).run();
  return json({ ok: true, pseudo });
}

async function delierApex(req, env) {
  if (!memeOrigine(req)) return erreur(403, "origine", "Envoi refusé");
  const j = await joueurSession(req, env);
  if (!j) return erreur(401, "session", "Connecte-toi d'abord");
  await env.DB.prepare("DELETE FROM jetons WHERE joueur = ?").bind(j.id).run();
  return json({ ok: true });
}

/** Tout effacer : le compte, ses tours, ses setups, ses trophées, ses liaisons avec Apex et avec les rôles Discord. */
async function effacerTout(req, env) {
  if (!memeOrigine(req)) return erreur(403, "origine", "Envoi refusé");
  const j = await joueurSession(req, env);
  if (!j) return erreur(401, "session", "Connecte-toi d'abord");
  await oublierRoles(env, j.id);
  await env.DB.batch(
    ["tours", "tours_voitures", "cles_records", "setups", "jetons", "liaisons", "sessions", "trophees", "defi_tours"]
      .map((t) => env.DB.prepare(`DELETE FROM ${t} WHERE joueur = ?`).bind(j.id))
      .concat([env.DB.prepare("DELETE FROM joueurs WHERE id = ?").bind(j.id)]),
  );
  return json({ ok: true }, 200, { "set-cookie": cookie("session", "", 0) });
}

// ------------------------------------------------------------------ relier Apex à son compte
// Apex ouvre /relier-apex?etat=<secret tiré au sort par Apex>, le joueur dit oui sur le site,
// puis Apex vient chercher son jeton avec le même « etat » (POST /api/apex/attente). Rien ne passe par le PC du joueur.
function etatValide(e) {
  return typeof e === "string" && /^[A-Za-z0-9_-]{24,100}$/.test(e);
}

async function relierPage(req, env, url) {
  const etat = url.searchParams.get("etat");
  if (!etatValide(etat)) return pageMessage("Lien incomplet : relance la liaison depuis Apex.", "Incomplete link: start again from Apex.", 400);
  const j = await joueurSession(req, env);
  if (!j) return redirection("/connexion?retour=" + encodeURIComponent(url.pathname + url.search));
  return page(
    "Relier Apex Radio",
    `<p>Relier l'Apex Radio de ce PC à ton compte <b>${echapper(j.pseudo)}</b> ?</p>` +
      `<p lang="en">Link this PC's Apex Radio to your account?</p>` +
      `<form method="post" action="/relier-apex"><input type="hidden" name="etat" value="${echapper(etat)}">` +
      `<button type="submit">Relier · Link</button></form>`,
  );
}

async function relierOk(req, env) {
  if (!memeOrigine(req)) return pageMessage("Envoi refusé.", "Request refused.", 403);
  const j = await joueurSession(req, env);
  if (!j) return pageMessage("Connecte-toi d'abord.", "Please log in first.", 401);
  const form = await req.formData();
  const etat = form.get("etat");
  if (!etatValide(etat)) return pageMessage("Lien incomplet : relance la liaison depuis Apex.", "Incomplete link: start again from Apex.", 400);
  const maintenant = Date.now();
  await env.DB.batch([
    env.DB.prepare("DELETE FROM liaisons WHERE expire < ?").bind(maintenant),
    env.DB.prepare("INSERT OR REPLACE INTO liaisons (hash, joueur, expire) VALUES (?, ?, ?)").bind(await empreinte(etat), j.id, maintenant + LIAISON_MIN * 60000),
  ]);
  return page("C'est relié !", `<p>Tu peux revenir dans Apex : il affiche ton pseudo dans quelques secondes.</p><p lang="en">You can go back to Apex.</p>`);
}

/** Apex demande toutes les 2 à 3 secondes si le joueur a dit oui ; si oui, il reçoit son jeton (une seule fois). */
async function apexAttente(req, env) {
  const d = await lireJson(req, 1024);
  if (!d || !etatValide(d.etat)) return erreur(400, "etat", "Demande incomplète");
  const h = await empreinte(d.etat);
  const l = await env.DB.prepare("SELECT l.joueur, j.pseudo FROM liaisons l JOIN joueurs j ON j.id = l.joueur WHERE l.hash = ? AND l.expire > ?")
    .bind(h, Date.now())
    .first();
  if (!l) return json({ ok: true, pret: false });
  const jeton = aleatoire(32);
  await env.DB.batch([
    env.DB.prepare("DELETE FROM liaisons WHERE hash = ?").bind(h),
    env.DB.prepare("INSERT INTO jetons (hash, joueur, cree_le) VALUES (?, ?, ?)").bind(await empreinte(jeton), l.joueur, Date.now()),
  ]);
  return json({ ok: true, pret: true, jeton, pseudo: l.pseudo });
}

async function apexMoi(req, env) {
  const j = await joueurJeton(req, env);
  if (!j) return erreur(401, "jeton", "Apex n'est plus relié à un compte");
  return json({ ok: true, pseudo: j.pseudo });
}

async function apexDelier(req, env) {
  const m = (req.headers.get("authorization") || "").match(/^Bearer ([A-Za-z0-9_-]{20,100})$/);
  if (m) await env.DB.prepare("DELETE FROM jetons WHERE hash = ?").bind(await empreinte(m[1])).run();
  return json({ ok: true });
}

// ------------------------------------------------------------------ trophées (envoyés par Apex si le joueur l'a coché)
function niveauAttendu(seuils, v) {
  return seuils.filter((x) => v >= x).length;
}

/** Trophées envoyés par Apex, vérifiés ; null si illisibles. Les trophées inconnus (Apex plus récent) sont ignorés. */
export function lireTrophees(d) {
  if (!d || !d.niveaux || typeof d.niveaux !== "object" || Array.isArray(d.niveaux)) return null;
  if (!d.chiffres || typeof d.chiffres !== "object" || Array.isArray(d.chiffres)) return null;
  const niveaux = {};
  let total = 0;
  for (const t of TROPHEES) {
    const v = d.niveaux[t.id] ?? 0;
    if (!Number.isInteger(v) || v < 0 || v > t.seuils.length) return null;
    niveaux[t.id] = v;
    total += v;
  }
  const chiffres = {};
  for (const k of ["heures", "victoires", "relais"]) {
    const v = d.chiffres[k] ?? 0;
    if (!Number.isInteger(v) || v < 0 || v > MAX_CHIFFRE) return null;
    chiffres[k] = v;
  }
  const seuils = Object.fromEntries(TROPHEES.map((t) => [t.id, t.seuils]));
  // les chiffres doivent aller avec les niveaux (sinon c'est un envoi abîmé)
  if (niveaux.heures !== niveauAttendu(seuils.heures, chiffres.heures)) return null;
  if (niveaux.victoire !== niveauAttendu(seuils.victoire, chiffres.victoires)) return null;
  if (niveaux.relais !== niveauAttendu(seuils.relais, chiffres.relais)) return null;
  if (d.chiffres.depuis != null && d.chiffres.depuis !== "") {
    if (typeof d.chiffres.depuis !== "string" || !/^20\d\d-[01]\d-[0-3]\d$/.test(d.chiffres.depuis)) return null;
    chiffres.depuis = d.chiffres.depuis;
  }
  return { niveaux, chiffres, total, palier: palier(total) };
}

/** 28/12 : un PC réinitialisé renvoie des trophées presque à zéro : on garde le meilleur niveau jamais atteint. */
export function garderMeilleurs(t, ancien) {
  if (!ancien) return t;
  let av, ac;
  try {
    av = JSON.parse(ancien.niveaux || "{}");
    ac = JSON.parse(ancien.chiffres || "{}");
  } catch {
    return t;
  }
  const niveaux = {};
  let total = 0;
  for (const id of Object.keys(t.niveaux)) {
    const a = Number.isInteger(av[id]) ? av[id] : 0;
    niveaux[id] = Math.max(t.niveaux[id], a);
    total += niveaux[id];
  }
  const chiffres = { ...t.chiffres };
  for (const k of ["heures", "victoires", "relais"]) if (Number.isInteger(ac[k])) chiffres[k] = Math.max(chiffres[k], ac[k]);
  if (typeof ac.depuis === "string" && ac.depuis && (!chiffres.depuis || ac.depuis < chiffres.depuis)) chiffres.depuis = ac.depuis;
  return { niveaux, chiffres, total, palier: palier(total) };
}

async function recevoirTrophees(req, env) {
  const j = await joueurJeton(req, env);
  if (!j) return erreur(401, "jeton", "Apex n'est pas relié à un compte");
  const d = await lireJson(req, 4096);
  const lu = lireTrophees(d);
  if (!lu) return erreur(400, "donnees", "Trophées illisibles");
  const t = garderMeilleurs(lu, await env.DB.prepare("SELECT niveaux, chiffres FROM trophees WHERE joueur = ?").bind(j.id).first());
  const version = d.version == null ? null : texte(d.version, 20);
  await env.DB.prepare(
    `INSERT INTO trophees (joueur, total, palier, niveaux, chiffres, quand, version) VALUES (?, ?, ?, ?, ?, ?, ?)
     ON CONFLICT(joueur) DO UPDATE SET total = excluded.total, palier = excluded.palier, niveaux = excluded.niveaux,
     chiffres = excluded.chiffres, quand = excluded.quand, version = excluded.version`,
  )
    .bind(j.id, t.total, t.palier, JSON.stringify(t.niveaux), JSON.stringify(t.chiffres), Date.now(), version)
    .run();
  let discord = "erreur";
  try {
    discord = await envoyerRoles(env, j.id);
  } catch (e) {
    console.error("roles", e && e.stack ? e.stack : e);
  }
  return json({ ok: true, total: t.total, palier: t.palier, role: PALIERS[t.palier - 1]?.nom || null, discord });
}

/** Les trophées d'Apex ne partent plus : on les retire du site (et des rôles Discord). */
async function effacerTrophees(req, env) {
  const j = await joueurJeton(req, env);
  if (!j) return erreur(401, "jeton", "Apex n'est pas relié à un compte");
  await env.DB.prepare("DELETE FROM trophees WHERE joueur = ?").bind(j.id).run();
  let discord = "erreur";
  try {
    discord = await envoyerRoles(env, j.id);
  } catch (e) {
    console.error("roles", e && e.stack ? e.stack : e);
  }
  return json({ ok: true, discord });
}

// ------------------------------------------------------------------ chronos
async function envoyerTour(req, env) {
  const j = await joueurJeton(req, env);
  if (!j) return erreur(401, "jeton", "Apex n'est pas relié à un compte");
  const d = await lireJson(req, 4096);
  if (!d) return erreur(400, "donnees", "Tour illisible");
  const jeu = Object.hasOwn(JEUX, d.jeu) ? d.jeu : null;
  const circuit = texte(d.circuit, 80);
  const voiture = texte(d.voiture, 80);
  const classe = d.classe == null || d.classe === "" ? "" : texte(d.classe, 40);
  const t = Number.isInteger(d.temps_ms) && d.temps_ms >= 20000 && d.temps_ms <= 3600000 ? d.temps_ms : null;
  if (!jeu || !circuit || !voiture || classe === null || !t) return erreur(400, "donnees", "Tour incomplet");
  const secteurs =
    Array.isArray(d.secteurs) && d.secteurs.length && d.secteurs.length <= 3 && d.secteurs.every((x) => Number.isInteger(x) && x > 0 && x < t)
      ? JSON.stringify(d.secteurs)
      : null;
  const maintenant = Date.now();
  const quand = Number.isInteger(d.quand) && d.quand > Date.UTC(2020, 0, 1) && d.quand < maintenant + JOUR ? d.quand : maintenant;
  const version = d.version == null ? null : texte(d.version, 20);
  const groupe = classe || voiture;
  // 28/12 : clé du record dans Apex (gardée même si le tour n'est pas meilleur : sert à « Récupérer mes records »)
  const cleApex = typeof d.cle === "string" && d.cle.length <= 200 && !/[\u0000-\u001f]/.test(d.cle) ? d.cle : null;
  if (cleApex)
    await env.DB.prepare(
      `INSERT INTO cles_records (joueur, jeu, circuit, groupe, voiture, cle) VALUES (?, ?, ?, ?, ?, ?)
       ON CONFLICT(joueur, jeu, circuit, groupe, voiture) DO UPDATE SET cle = excluded.cle`,
    )
      .bind(j.id, jeu, circuit, groupe, voiture, cleApex)
      .run();
  // record avec cette voiture (28/12 : classement filtrable par voiture), puis meilleur de la catégorie
  const existe = await env.DB.prepare("SELECT temps_ms FROM tours_voitures WHERE joueur = ? AND jeu = ? AND circuit = ? AND groupe = ? AND voiture = ?")
    .bind(j.id, jeu, circuit, groupe, voiture)
    .first();
  if (!existe) {
    const n = await env.DB.prepare("SELECT COUNT(*) AS n FROM tours_voitures WHERE joueur = ?").bind(j.id).first("n");
    if (n >= MAX_TOURS_JOUEUR) return erreur(429, "limite", "Trop de chronos pour un seul joueur");
  } else if (existe.temps_ms <= t) {
    return json({ ok: true, ameliore: false, record: existe.temps_ms });
  }
  const valeurs = [j.id, jeu, circuit, groupe, voiture, classe || null, t, secteurs, quand, version];
  await env.DB.batch([
    env.DB.prepare(
      `INSERT INTO tours_voitures (joueur, jeu, circuit, groupe, voiture, classe, temps_ms, secteurs, quand, version) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
       ON CONFLICT(joueur, jeu, circuit, groupe, voiture) DO UPDATE SET classe = excluded.classe, temps_ms = excluded.temps_ms,
       secteurs = excluded.secteurs, quand = excluded.quand, version = excluded.version WHERE excluded.temps_ms < tours_voitures.temps_ms`,
    ).bind(...valeurs),
    env.DB.prepare(
      `INSERT INTO tours (joueur, jeu, circuit, groupe, voiture, classe, temps_ms, secteurs, quand, version) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
       ON CONFLICT(joueur, jeu, circuit, groupe) DO UPDATE SET voiture = excluded.voiture, classe = excluded.classe, temps_ms = excluded.temps_ms,
       secteurs = excluded.secteurs, quand = excluded.quand, version = excluded.version WHERE excluded.temps_ms < tours.temps_ms`,
    ).bind(...valeurs),
  ]);
  return json({ ok: true, ameliore: true, record: t });
}

// 29/12 : la bande de chiffres de la page d'accueil (en direct, gardée 5 minutes en cache)
async function chiffres(env) {
  const un = (sql) => env.DB.prepare(sql).first("n");
  const [pilotes, records, circuits, setups, trophees, telechargements] = await Promise.all([
    un("SELECT COUNT(*) AS n FROM joueurs"),
    un("SELECT COUNT(*) AS n FROM tours_voitures"),
    un("SELECT COUNT(*) AS n FROM (SELECT DISTINCT jeu, circuit FROM tours)"),
    un("SELECT COUNT(*) AS n FROM setups"),
    un("SELECT COALESCE(SUM(total), 0) AS n FROM trophees"),
    un("SELECT COALESCE(SUM(telechargements), 0) AS n FROM setups"),
  ]);
  const r = json({ ok: true, pilotes, records, circuits, setups, trophees, telechargements, jeux: Object.keys(JEUX).length });
  r.headers.set("cache-control", "public, max-age=300"); // json() met no-store : ces chiffres peuvent attendre 5 min
  return r;
}

/** 28/12 : « Récupérer mes records » dans Apex, après une réinstallation : tous les records de ce joueur. */
async function mesTours(req, env) {
  const j = await joueurJeton(req, env);
  if (!j) return erreur(401, "jeton", "Apex n'est pas relié à un compte");
  const r = await env.DB.prepare(
    `SELECT t.jeu, t.circuit, t.groupe, t.voiture, t.classe, t.temps_ms, t.secteurs, t.quand, c.cle FROM tours_voitures t
     LEFT JOIN cles_records c ON c.joueur = t.joueur AND c.jeu = t.jeu AND c.circuit = t.circuit AND c.groupe = t.groupe AND c.voiture = t.voiture
     WHERE t.joueur = ? ORDER BY t.quand DESC LIMIT ?`,
  )
    .bind(j.id, MAX_TOURS_JOUEUR)
    .all();
  return json({ ok: true, tours: r.results.map((x) => ({ ...x, secteurs: x.secteurs ? JSON.parse(x.secteurs) : null })) });
}

async function jeux(env) {
  const r = await env.DB.prepare("SELECT jeu, COUNT(*) AS n FROM tours GROUP BY jeu ORDER BY n DESC").all();
  return json({ ok: true, jeux: r.results.filter((x) => Object.hasOwn(JEUX, x.jeu)).map((x) => ({ ...x, nom: JEUX[x.jeu] })) });
}

async function circuits(env, url) {
  const jeu = url.searchParams.get("jeu");
  if (!Object.hasOwn(JEUX, jeu)) return erreur(400, "jeu", "Jeu inconnu");
  const r = await env.DB.prepare("SELECT circuit, COUNT(*) AS n FROM tours WHERE jeu = ? GROUP BY circuit ORDER BY n DESC, circuit LIMIT 300").bind(jeu).all();
  return json({ ok: true, circuits: r.results });
}

async function classement(req, env, url) {
  const jeu = url.searchParams.get("jeu");
  const circuit = texte(url.searchParams.get("circuit") || "", 80);
  if (!Object.hasOwn(JEUX, jeu) || !circuit) return erreur(400, "donnees", "Jeu et circuit demandés");
  const groupes = (
    await env.DB.prepare("SELECT groupe, COUNT(*) AS n, MIN(temps_ms) AS meilleur FROM tours WHERE jeu = ? AND circuit = ? GROUP BY groupe ORDER BY n DESC, groupe")
      .bind(jeu, circuit)
      .all()
  ).results;
  const voulu = url.searchParams.get("groupe");
  const groupe = groupes.some((g) => g.groupe === voulu) ? voulu : groupes[0]?.groupe;
  const j = await joueurSession(req, env);
  const admin = estAdmin(env, j);
  let lignes = [];
  let voitures = [];
  let voiture = null;
  if (groupe) {
    // 28/12 : les voitures de la catégorie (nombre de pilotes), pour filtrer ; sans filtre, le meilleur de chacun toutes voitures
    voitures = (
      await env.DB.prepare(
        "SELECT voiture, COUNT(*) AS n FROM tours_voitures WHERE jeu = ? AND circuit = ? AND groupe = ? GROUP BY voiture ORDER BY n DESC, voiture",
      )
        .bind(jeu, circuit, groupe)
        .all()
    ).results;
    const vv = url.searchParams.get("voiture");
    voiture = voitures.some((v) => v.voiture === vv) ? vv : null;
    const table = voiture ? "tours_voitures" : "tours";
    const r = await env.DB.prepare(
      `SELECT t.joueur, t.voiture, t.classe, t.temps_ms, t.secteurs, t.quand, j.pseudo, tr.total AS trophees FROM ${table} t
       JOIN joueurs j ON j.id = t.joueur LEFT JOIN trophees tr ON tr.joueur = t.joueur
       WHERE t.jeu = ? AND t.circuit = ? AND t.groupe = ? AND (? IS NULL OR t.voiture = ?) ORDER BY t.temps_ms, t.quand LIMIT 100`,
    )
      .bind(jeu, circuit, groupe, voiture, voiture)
      .all();
    lignes = r.results.map((x) => ({
      pseudo: x.pseudo,
      voiture: x.voiture,
      temps_ms: x.temps_ms,
      secteurs: x.secteurs ? JSON.parse(x.secteurs) : null,
      quand: x.quand,
      trophees: x.trophees ?? null,
      moi: !!j && x.joueur === j.id,
      ...(admin ? { joueur: x.joueur } : {}),
    }));
  }
  return json({ ok: true, jeu, circuit, groupe: groupe || null, groupes, voitures, voiture, lignes });
}

/** Effacer un chrono : le sien, ou n'importe lequel pour un modérateur. */
async function effacerTour(req, env) {
  if (!memeOrigine(req)) return erreur(403, "origine", "Envoi refusé");
  const j = await joueurSession(req, env);
  if (!j) return erreur(401, "session", "Connecte-toi d'abord");
  const d = await lireJson(req, 1024);
  if (!d) return erreur(400, "donnees", "Demande illisible");
  const qui = estAdmin(env, j) && typeof d.joueur === "string" ? d.joueur : j.id;
  const cle = [qui, String(d.jeu || ""), String(d.circuit || ""), String(d.groupe || "")];
  const ou = "joueur = ? AND jeu = ? AND circuit = ? AND groupe = ?";
  if (typeof d.voiture !== "string" || !d.voiture) {
    // toute la catégorie, toutes voitures
    const r = await env.DB.batch([
      env.DB.prepare(`DELETE FROM tours_voitures WHERE ${ou}`).bind(...cle),
      env.DB.prepare(`DELETE FROM tours WHERE ${ou}`).bind(...cle),
    ]);
    return json({ ok: true, efface: r[1].meta.changes || r[0].meta.changes });
  }
  // une seule voiture (28/12) : le meilleur de la catégorie est recalculé avec les autres voitures du joueur
  const r = await env.DB.batch([
    env.DB.prepare(`DELETE FROM tours_voitures WHERE ${ou} AND voiture = ?`).bind(...cle, d.voiture),
    env.DB.prepare(`DELETE FROM tours WHERE ${ou}`).bind(...cle),
    env.DB.prepare(
      `INSERT INTO tours (joueur, jeu, circuit, groupe, voiture, classe, temps_ms, secteurs, quand, version)
       SELECT joueur, jeu, circuit, groupe, voiture, classe, temps_ms, secteurs, quand, version FROM tours_voitures
       WHERE ${ou} ORDER BY temps_ms, quand LIMIT 1`,
    ).bind(...cle),
  ]);
  return json({ ok: true, efface: r[0].meta.changes });
}

// ------------------------------------------------------------------ setups
async function listeSetups(req, env, url) {
  const jeu = url.searchParams.get("jeu");
  if (!Object.hasOwn(JEUX, jeu)) return erreur(400, "jeu", "Jeu inconnu");
  const circuit = texte(url.searchParams.get("circuit") || "", 80);
  const [liste, lieux] = await env.DB.batch([
    env.DB.prepare(
      `SELECT s.id, s.joueur, s.jeu, s.circuit, s.voiture, s.classe, s.titre, s.note, s.nom_fichier, s.taille, s.temps_ms, s.quand,
       s.telechargements, j.pseudo FROM setups s JOIN joueurs j ON j.id = s.joueur
       WHERE s.jeu = ? AND (? = '' OR s.circuit = ?) ORDER BY s.quand DESC LIMIT 200`,
    ).bind(jeu, circuit || "", circuit || ""),
    env.DB.prepare("SELECT circuit, COUNT(*) AS n FROM setups WHERE jeu = ? GROUP BY circuit ORDER BY circuit").bind(jeu),
  ]);
  const j = await joueurSession(req, env);
  const admin = estAdmin(env, j);
  const setups = liste.results.map(({ joueur, ...x }) => ({ ...x, moi: !!j && joueur === j.id, effacable: admin || (!!j && joueur === j.id) }));
  return json({ ok: true, setups, circuits: lieux.results, connecte: !!j });
}

async function deposerSetup(req, env) {
  // depuis le site (connecté) ou depuis Apex (jeton)
  let j = await joueurJeton(req, env);
  if (!j) {
    if (!memeOrigine(req)) return erreur(403, "origine", "Envoi refusé");
    j = await joueurSession(req, env);
  }
  if (!j) return erreur(401, "session", "Connecte-toi d'abord");
  const d = await lireJson(req, MAX_SETUP * 2 + 4096);
  if (!d) return erreur(400, "donnees", "Setup trop gros ou illisible (64 Ko au plus)");
  const jeu = Object.hasOwn(JEUX, d.jeu) ? d.jeu : null;
  const circuit = texte(d.circuit, 80);
  const voiture = texte(d.voiture, 80);
  const classe = d.classe == null || d.classe === "" ? null : texte(d.classe, 40);
  const titre = texte(d.titre, 60, 2);
  const note = d.note == null || d.note === "" ? null : texte(d.note, 300);
  const fichier = nomFichier(d.nom_fichier);
  const contenu = contenuSetup(d.contenu);
  const t = Number.isInteger(d.temps_ms) && d.temps_ms >= 20000 && d.temps_ms <= 3600000 ? d.temps_ms : null;
  if (!jeu || !circuit || !voiture || !titre || !fichier) return erreur(400, "donnees", "Il manque le jeu, le circuit, la voiture, un titre ou un fichier .svm, .json ou .ini");
  if (!contenu) return erreur(400, "fichier", "Le fichier doit être un setup en texte de 64 Ko au plus");
  const n = await env.DB.prepare("SELECT COUNT(*) AS n FROM setups WHERE joueur = ?").bind(j.id).first("n");
  if (n >= MAX_SETUPS_JOUEUR) return erreur(429, "limite", "Trop de setups pour un seul joueur : efface les anciens");
  const id = aleatoire(9);
  await env.DB.prepare(
    `INSERT INTO setups (id, joueur, jeu, circuit, voiture, classe, titre, note, nom_fichier, contenu, taille, temps_ms, quand)
     VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)`,
  )
    .bind(id, j.id, jeu, circuit, voiture, classe, titre, note, fichier, contenu, enc.encode(contenu).length, t, Date.now())
    .run();
  return json({ ok: true, id });
}

async function telecharger(env, id) {
  const s = await env.DB.prepare("SELECT nom_fichier, contenu FROM setups WHERE id = ?").bind(id).first();
  if (!s) return pageMessage("Ce setup n'existe plus.", "This setup no longer exists.", 404);
  await env.DB.prepare("UPDATE setups SET telechargements = telechargements + 1 WHERE id = ?").bind(id).run();
  const ascii = s.nom_fichier.replace(/[^\x20-\x7e]/g, "_").replace(/["\\]/g, "_");
  return new Response(s.contenu, {
    headers: {
      "content-type": "application/octet-stream",
      "content-disposition": `attachment; filename="${ascii}"; filename*=UTF-8''${encodeURIComponent(s.nom_fichier)}`,
      "cache-control": "no-store",
    },
  });
}

async function effacerSetup(req, env, id) {
  if (!memeOrigine(req)) return erreur(403, "origine", "Envoi refusé");
  const j = await joueurSession(req, env);
  if (!j) return erreur(401, "session", "Connecte-toi d'abord");
  const r = estAdmin(env, j)
    ? await env.DB.prepare("DELETE FROM setups WHERE id = ?").bind(id).run()
    : await env.DB.prepare("DELETE FROM setups WHERE id = ? AND joueur = ?").bind(id, j.id).run();
  return json({ ok: true, efface: r.meta.changes });
}

// ------------------------------------------------------------------ défi de la semaine (25/12, idée de Laurent)
// Chaque lundi à 0 h (UTC), le site tire un circuit + une catégorie de LMU parmi ceux qui ont déjà des chronos
// (les noms viennent donc d'Apex, ils correspondent toujours). Apex envoie le meilleur tour valide sur le sec de la semaine.
// Le lundi suivant : podium gardé, annonce sur Discord (DISCORD_WEBHOOK_DEFI, secret) et rôle « champion » au gagnant
// (DISCORD_GUILD_ID + DISCORD_ROLE_CHAMPION, bot avec le droit « Gérer les rôles »). Sans ces réglages : rien n'est posté.
const SEMAINE_MS = 7 * JOUR;
const LUNDI_0 = Date.UTC(2026, 0, 5); // un lundi : les semaines du défi commencent le lundi à 0 h UTC
const DEFI_SANS_REDITE = 4; // pas le même circuit que les 4 défis d'avant

export function debutSemaine(ms) {
  return LUNDI_0 + Math.floor((ms - LUNDI_0) / SEMAINE_MS) * SEMAINE_MS;
}
export const idSemaine = (debut) => new Date(debut).toISOString().slice(0, 10); // « 2026-12-21 » : le lundi

/** Tirage reproductible : même semaine, mêmes chronos -> même défi. */
export function tirage(candidats, debut, recents = []) {
  const libres = candidats.filter((c) => !recents.includes(c.circuit));
  const liste = (libres.length ? libres : candidats).slice().sort((a, b) => (a.circuit + a.groupe).localeCompare(b.circuit + b.groupe));
  if (!liste.length) return null;
  let h = 2166136261;
  for (const ch of idSemaine(debut)) h = Math.imul(h ^ ch.charCodeAt(0), 16777619) >>> 0;
  return liste[h % liste.length];
}

async function defiDe(env, debut, creer = true) {
  const semaine = idSemaine(debut);
  let d = await env.DB.prepare("SELECT * FROM defis WHERE semaine = ?").bind(semaine).first();
  if (d || !creer) return d;
  const cand = (
    await env.DB.prepare(
      "SELECT circuit, groupe, COUNT(DISTINCT joueur) AS n FROM tours WHERE jeu = 'lmu' AND classe IS NOT NULL AND classe != '' GROUP BY circuit, groupe",
    ).all()
  ).results;
  const recents = (await env.DB.prepare("SELECT circuit FROM defis WHERE debut < ? ORDER BY debut DESC LIMIT ?").bind(debut, DEFI_SANS_REDITE).all()).results.map(
    (x) => x.circuit,
  );
  const t = tirage(cand, debut, recents);
  if (!t) return null;
  await env.DB.prepare("INSERT OR IGNORE INTO defis (semaine, jeu, circuit, groupe, debut, fin) VALUES (?, 'lmu', ?, ?, ?, ?)")
    .bind(semaine, t.circuit, t.groupe, debut, debut + SEMAINE_MS)
    .run();
  return env.DB.prepare("SELECT * FROM defis WHERE semaine = ?").bind(semaine).first();
}

async function classementDefi(env, semaine, limite = 50) {
  return (
    await env.DB.prepare(
      `SELECT d.joueur, d.voiture, d.temps_ms, d.secteurs, d.quand, j.pseudo FROM defi_tours d JOIN joueurs j ON j.id = d.joueur
       WHERE d.semaine = ? ORDER BY d.temps_ms, d.quand LIMIT ?`,
    )
      .bind(semaine, limite)
      .all()
  ).results;
}

const publicDefi = (d) => (d ? { semaine: d.semaine, jeu: d.jeu, circuit: d.circuit, groupe: d.groupe, debut: d.debut, fin: d.fin } : null);

/** GET /api/defi : le défi en cours, son classement, et les derniers vainqueurs. Sans connexion (Apex le lit aussi). */
async function voirDefi(req, env) {
  const d = await defiDe(env, debutSemaine(Date.now()));
  const j = await joueurSession(req, env);
  const lignes = d
    ? (await classementDefi(env, d.semaine)).map((x, i) => ({
        rang: i + 1,
        pseudo: x.pseudo,
        voiture: x.voiture,
        temps_ms: x.temps_ms,
        secteurs: x.secteurs ? JSON.parse(x.secteurs) : null,
        quand: x.quand, // 28/12 : « fait il y a 12 min » sur la page du défi
        moi: !!j && x.joueur === j.id,
      }))
    : [];
  const passes = (await env.DB.prepare("SELECT semaine, circuit, groupe, resultat FROM defis WHERE resultat IS NOT NULL ORDER BY debut DESC LIMIT 8").all()).results.map(
    (x) => ({ semaine: x.semaine, circuit: x.circuit, groupe: x.groupe, podium: JSON.parse(x.resultat).podium.map(({ joueur, ...p }) => p) }),
  );
  return json({ ok: true, defi: publicDefi(d), lignes, passes });
}

/** POST /api/apex/defi : le meilleur tour de la semaine d'un pilote sur le circuit et la catégorie du défi. */
async function envoyerDefi(req, env) {
  const j = await joueurJeton(req, env);
  if (!j) return erreur(401, "jeton", "Apex n'est pas relié à un compte");
  const b = await lireJson(req, 4096);
  if (!b) return erreur(400, "donnees", "Tour illisible");
  const maintenant = Date.now();
  const d = await defiDe(env, debutSemaine(maintenant), false);
  if (!d || b.semaine !== d.semaine) return erreur(409, "semaine", "Ce n'est plus le défi de la semaine");
  if (b.jeu !== d.jeu || b.circuit !== d.circuit || (b.classe || "") !== d.groupe) return erreur(400, "defi", "Pas le circuit ou la catégorie du défi");
  const t = Number.isInteger(b.temps_ms) && b.temps_ms >= 20000 && b.temps_ms <= 3600000 ? b.temps_ms : null;
  const voiture = texte(b.voiture, 80);
  if (!t || !voiture) return erreur(400, "donnees", "Tour incomplet");
  const quand = Number.isInteger(b.quand) && b.quand >= d.debut && b.quand <= maintenant + 60000 ? b.quand : maintenant;
  if (quand >= d.fin) return erreur(409, "semaine", "Ce n'est plus le défi de la semaine");
  const secteurs =
    Array.isArray(b.secteurs) && b.secteurs.length && b.secteurs.length <= 3 && b.secteurs.every((x) => Number.isInteger(x) && x > 0 && x < t)
      ? JSON.stringify(b.secteurs)
      : null;
  await env.DB.prepare(
    `INSERT INTO defi_tours (semaine, joueur, voiture, temps_ms, secteurs, quand) VALUES (?, ?, ?, ?, ?, ?)
     ON CONFLICT(semaine, joueur) DO UPDATE SET voiture = excluded.voiture, temps_ms = excluded.temps_ms, secteurs = excluded.secteurs,
     quand = excluded.quand WHERE excluded.temps_ms < defi_tours.temps_ms`,
  )
    .bind(d.semaine, j.id, voiture, t, secteurs, quand)
    .run();
  const moi = await env.DB.prepare("SELECT temps_ms FROM defi_tours WHERE semaine = ? AND joueur = ?").bind(d.semaine, j.id).first("temps_ms");
  const rang = 1 + (await env.DB.prepare("SELECT COUNT(*) AS n FROM defi_tours WHERE semaine = ? AND temps_ms < ?").bind(d.semaine, moi).first("n"));
  const n = await env.DB.prepare("SELECT COUNT(*) AS n FROM defi_tours WHERE semaine = ?").bind(d.semaine).first("n");
  return json({ ok: true, meilleur: moi, rang, pilotes: n });
}

/** GET /api/apex/defi/moi : ses résultats aux défis terminés (pour le trophée « Défi de la semaine » d'Apex), et le défi en cours. */
async function monDefi(req, env) {
  const j = await joueurJeton(req, env);
  if (!j) return erreur(401, "jeton", "Apex n'est pas relié à un compte");
  const fins = (
    await env.DB.prepare("SELECT d.resultat FROM defi_tours t JOIN defis d ON d.semaine = t.semaine WHERE t.joueur = ? AND d.resultat IS NOT NULL")
      .bind(j.id)
      .all()
  ).results;
  let podiums = 0;
  let victoires = 0;
  for (const f of fins) {
    const p = JSON.parse(f.resultat).podium;
    const i = p.findIndex((x) => x.joueur === j.id);
    if (i >= 0) podiums++;
    if (i === 0) victoires++;
  }
  const d = await defiDe(env, debutSemaine(Date.now()));
  let encours = null;
  if (d) {
    const moi = await env.DB.prepare("SELECT temps_ms FROM defi_tours WHERE semaine = ? AND joueur = ?").bind(d.semaine, j.id).first("temps_ms");
    const n = await env.DB.prepare("SELECT COUNT(*) AS n FROM defi_tours WHERE semaine = ?").bind(d.semaine).first("n");
    const rang = moi == null ? null : 1 + (await env.DB.prepare("SELECT COUNT(*) AS n FROM defi_tours WHERE semaine = ? AND temps_ms < ?").bind(d.semaine, moi).first("n"));
    encours = { ...publicDefi(d), meilleur: moi ?? null, rang, pilotes: n };
  }
  return json({ ok: true, participations: fins.length, podiums, victoires, defi: encours });
}

export function texteAnnonce(fini, podium, suivant) {
  const med = ["🥇", "🥈", "🥉"];
  const l = [];
  if (fini) {
    l.push(`🏁 **Défi de la semaine terminé / Weekly challenge over** — ${fini.circuit} · ${fini.groupe}`);
    if (podium.length) podium.forEach((p, i) => l.push(`${med[i]} ${p.pseudo} — ${chronoTexte(p.temps_ms)} (${p.voiture})`));
    else l.push("Personne cette fois-ci / Nobody this time");
  }
  if (suivant) {
    l.push("");
    l.push(`🆕 **Nouveau défi / New challenge** : ${suivant.circuit} · ${suivant.groupe} (Le Mans Ultimate), jusqu'à lundi prochain / until next Monday.`);
    l.push("Roule avec Apex Radio relié au site (records perso partagés) : ton meilleur tour compte tout seul. / Drive with Apex Radio linked to the website: your best lap counts by itself.");
    l.push("https://apex-radio.lolotuner.workers.dev/defi");
  }
  return l.join("\n").slice(0, 1900);
}

function chronoTexte(ms) {
  const m = Math.floor(ms / 60000);
  const s = ((ms % 60000) / 1000).toFixed(3).padStart(6, "0");
  return `${m}:${s}`;
}

async function roleChampion(env, ancien, nouveau) {
  if (!env.DISCORD_BOT_TOKEN || !env.DISCORD_GUILD_ID || !env.DISCORD_ROLE_CHAMPION) return "sans-reglage";
  const h = { authorization: "Bot " + env.DISCORD_BOT_TOKEN, "x-audit-log-reason": "Apex Radio : champion du défi de la semaine" };
  const url = (u) => `${DISCORD_API}/guilds/${env.DISCORD_GUILD_ID}/members/${u}/roles/${env.DISCORD_ROLE_CHAMPION}`;
  if (ancien && ancien !== nouveau) await fetch(url(ancien), { method: "DELETE", headers: h });
  if (nouveau) {
    const r = await fetch(url(nouveau), { method: "PUT", headers: h });
    return r.ok ? "ok" : "refuse " + r.status;
  }
  return "ok";
}

/** Lien du webhook du défi, ou null. 28/12 : tolère les espaces copiés avec, et les liens de Discord PTB / Canary. */
export function webhookDefi(env) {
  const h = String(env.DISCORD_WEBHOOK_DEFI || "")
    .trim()
    .replace(/^["']|["']$/g, "");
  return /^https:\/\/(?:(?:ptb|canary)\.)?(?:discord\.com|discordapp\.com)\/api\/webhooks\/\d+\/[\w-]+$/.test(h) ? h : null;
}

/** Clôture les défis finis (podium, annonce, rôle) et prépare celui de la semaine. Appelé chaque lundi (cron) et à la demande d'un modérateur. */
export async function tournerDefis(env, maintenant = Date.now()) {
  const finis = (await env.DB.prepare("SELECT * FROM defis WHERE resultat IS NULL AND fin <= ? ORDER BY debut").bind(maintenant).all()).results;
  const suivant = await defiDe(env, debutSemaine(maintenant));
  const fait = [];
  for (const f of finis) {
    const podium = (await classementDefi(env, f.semaine, 3)).map((x) => ({ joueur: x.joueur, pseudo: x.pseudo, temps_ms: x.temps_ms, voiture: x.voiture }));
    const pilotes = await env.DB.prepare("SELECT COUNT(*) AS n FROM defi_tours WHERE semaine = ?").bind(f.semaine).first("n");
    await env.DB.prepare("UPDATE defis SET resultat = ? WHERE semaine = ?").bind(JSON.stringify({ podium, pilotes }), f.semaine).run();
    fait.push({ f, podium });
  }
  const dernier = fait[fait.length - 1];
  // 28/12 : résultats clos mais jamais postés (lien du webhook refusé) : on les annonce la fois suivante
  let rattrape = null;
  if (!dernier) {
    const v = await env.DB.prepare("SELECT * FROM defis WHERE resultat IS NOT NULL ORDER BY debut DESC LIMIT 1").first();
    const res = v ? JSON.parse(v.resultat) : null;
    if (res && !res.poste) rattrape = { f: v, podium: res.podium || [], res };
  }
  const aDire = dernier || rattrape;
  let annonce = "rien";
  if (aDire || (suivant && !suivant.annonce)) {
    const hook = webhookDefi(env);
    if (hook) {
      const r = await fetch(hook, {
        method: "POST",
        headers: { "content-type": "application/json" },
        body: JSON.stringify({ content: texteAnnonce(aDire?.f, aDire?.podium || [], suivant && !suivant.annonce ? suivant : null), allowed_mentions: { parse: [] } }),
      });
      annonce = r.ok ? "ok" : "refuse " + r.status;
    } else annonce = "sans-reglage";
    if (annonce === "ok") {
      if (suivant) await env.DB.prepare("UPDATE defis SET annonce = 1 WHERE semaine = ?").bind(suivant.semaine).run();
      for (const x of rattrape ? [rattrape] : fait) {
        const res = rattrape ? rattrape.res : JSON.parse((await env.DB.prepare("SELECT resultat FROM defis WHERE semaine = ?").bind(x.f.semaine).first("resultat")) || "{}");
        await env.DB.prepare("UPDATE defis SET resultat = ? WHERE semaine = ?").bind(JSON.stringify({ ...res, poste: true }), x.f.semaine).run();
      }
    }
  }
  let role = "rien";
  if (dernier) {
    const prev = await env.DB.prepare("SELECT resultat FROM defis WHERE resultat IS NOT NULL AND debut < ? ORDER BY debut DESC LIMIT 1")
      .bind(dernier.f.debut)
      .first("resultat");
    const avant = prev ? JSON.parse(prev).podium[0]?.joueur : null;
    try {
      role = await roleChampion(env, avant || null, dernier.podium[0]?.joueur || null);
    } catch (e) {
      console.error("role champion", e && e.stack ? e.stack : e);
      role = "erreur";
    }
  }
  return { clotures: fait.length, defi: publicDefi(suivant), annonce, role };
}

/** Bouton des modérateurs : faire tourner les défis tout de suite (essai de l'annonce). */
async function tournerDefisAdmin(req, env) {
  if (!memeOrigine(req)) return erreur(403, "origine", "Envoi refusé");
  const j = await joueurSession(req, env);
  if (!estAdmin(env, j)) return erreur(403, "admin", "Réservé aux modérateurs");
  return json({ ok: true, ...(await tournerDefis(env)) });
}

// ------------------------------------------------------------------ mur des soutiens (25/12)
// Les modérateurs ajoutent à la main le nom choisi par la personne qui soutient Apex (Ko-fi, Patreon), avec son accord.
async function listeSoutiens(env) {
  const r = await env.DB.prepare("SELECT id, nom FROM soutiens ORDER BY ajoute, id LIMIT 500").all();
  return r.results;
}

async function voirSoutiens(req, env) {
  const j = await joueurSession(req, env);
  const admin = estAdmin(env, j);
  const l = await listeSoutiens(env);
  return json({ ok: true, soutiens: l.map((x) => (admin ? x : { nom: x.nom })), admin });
}

/** Ko-fi (webhook, 25/12) : chaque don ou abonnement PUBLIC ajoute le nom choisi par le donateur au mur des soutiens.
 * Ko-fi envoie un formulaire avec un champ « data » (JSON) ; verification_token doit être celui de la page webhooks de Ko-fi
 * (secret KOFI_TOKEN dans Cloudflare). Les achats en boutique et les dons privés ne sont pas affichés. */
export async function recevoirKofi(req, env) {
  if (!env.KOFI_TOKEN) return erreur(503, "reglage", "Ko-fi pas encore réglé");
  if (Number(req.headers.get("content-length") || 0) > 16384) return erreur(413, "taille", "Trop gros");
  let d = null;
  try {
    const f = new URLSearchParams(await req.text());
    d = JSON.parse(f.get("data") || "null");
  } catch {
    d = null;
  }
  if (!d || typeof d !== "object") return erreur(400, "donnees", "Données illisibles");
  const a = enc.encode(String(d.verification_token || ""));
  const b = enc.encode(String(env.KOFI_TOKEN));
  let diff = a.length ^ b.length;
  for (let i = 0; i < Math.max(a.length, b.length); i++) diff |= (a[i] || 0) ^ (b[i] || 0);
  if (diff) return erreur(403, "jeton", "Jeton refusé");
  const nom = texte(d.from_name, 40, 2);
  const essai = /@example\.com$/i.test(String(d.email || "")); // bouton « envoyer un test » de Ko-fi
  if (d.is_public === true && (d.type === "Donation" || d.type === "Subscription") && nom && !essai) {
    const deja = await env.DB.prepare("SELECT id FROM soutiens WHERE nom = ?").bind(nom).first();
    if (!deja) await env.DB.prepare("INSERT INTO soutiens (nom, ajoute) VALUES (?, ?)").bind(nom, Date.now()).run();
  }
  return json({ ok: true });
}

async function changerSoutiens(req, env) {
  if (!memeOrigine(req)) return erreur(403, "origine", "Envoi refusé");
  const j = await joueurSession(req, env);
  if (!estAdmin(env, j)) return erreur(403, "admin", "Réservé aux modérateurs");
  const d = await lireJson(req, 1024);
  if (!d) return erreur(400, "donnees", "Demande illisible");
  if (Number.isInteger(d.effacer)) await env.DB.prepare("DELETE FROM soutiens WHERE id = ?").bind(d.effacer).run();
  else {
    const nom = texte(d.nom, 40, 2);
    if (!nom) return erreur(400, "nom", "Nom de 2 à 40 caractères");
    await env.DB.prepare("INSERT INTO soutiens (nom, ajoute) VALUES (?, ?)").bind(nom, Date.now()).run();
  }
  return json({ ok: true, soutiens: await listeSoutiens(env) });
}

// ------------------------------------------------------------------ aiguillage
async function aiguiller(req, env, url) {
  const p = url.pathname;
  const m = req.method;
  let x;
  if (p === "/api/moi" && m === "GET") return moi(req, env);
  if (p === "/api/moi/donnees" && m === "GET") return mesDonnees(req, env);
  if (p === "/api/moi/pseudo" && m === "POST") return changerPseudo(req, env);
  if (p === "/api/moi/delier-apex" && m === "POST") return delierApex(req, env);
  if (p === "/api/moi/effacer" && m === "POST") return effacerTout(req, env);
  if (p === "/api/moi/delier-discord" && m === "POST") return delierDiscord(req, env);
  if (p === "/api/admin/roles-discord" && (m === "GET" || m === "POST")) return criteresDiscord(req, env);
  if (p === "/roles-discord" && m === "GET") return connexion(req, env, url, true);
  if (p === "/api/deconnexion" && m === "POST") return deconnexion(req, env);
  if (p === "/connexion" && m === "GET") return connexion(req, env, url);
  if (p === "/connexion/retour" && m === "GET") return connexionRetour(req, env, url);
  if (p === "/relier-apex" && m === "GET") return relierPage(req, env, url);
  if (p === "/relier-apex" && m === "POST") return relierOk(req, env);
  if (p === "/api/apex/attente" && m === "POST") return apexAttente(req, env);
  if (p === "/api/apex/moi" && m === "GET") return apexMoi(req, env);
  if (p === "/api/apex/delier" && m === "POST") return apexDelier(req, env);
  if (p === "/api/apex/trophees" && m === "POST") return recevoirTrophees(req, env);
  if (p === "/api/apex/trophees/effacer" && m === "POST") return effacerTrophees(req, env);
  if (p === "/api/soutiens" && m === "GET") return voirSoutiens(req, env);
  if (p === "/kofi" && m === "POST") return recevoirKofi(req, env);
  if (p === "/api/admin/soutiens" && m === "POST") return changerSoutiens(req, env);
  if (p === "/api/defi" && m === "GET") return voirDefi(req, env);
  if (p === "/api/apex/defi" && m === "POST") return envoyerDefi(req, env);
  if (p === "/api/apex/defi/moi" && m === "GET") return monDefi(req, env);
  if (p === "/api/apex/mes-tours" && m === "GET") return mesTours(req, env);
  if (p === "/api/admin/defi/tourner" && m === "POST") return tournerDefisAdmin(req, env);
  if (p === "/api/jeux" && m === "GET") return jeux(env);
  if (p === "/api/chiffres" && m === "GET") return chiffres(env);
  if (p === "/api/circuits" && m === "GET") return circuits(env, url);
  if (p === "/api/classement" && m === "GET") return classement(req, env, url);
  if (p === "/api/tours" && m === "POST") return envoyerTour(req, env);
  if (p === "/api/tours/effacer" && m === "POST") return effacerTour(req, env);
  if (p === "/api/setups" && m === "GET") return listeSetups(req, env, url);
  if (p === "/api/setups" && m === "POST") return deposerSetup(req, env);
  if ((x = p.match(/^\/api\/setups\/([A-Za-z0-9_-]{6,20})\/effacer$/)) && m === "POST") return effacerSetup(req, env, x[1]);
  if ((x = p.match(/^\/setups\/([A-Za-z0-9_-]{6,20})\/telecharger$/)) && m === "GET") return telecharger(env, x[1]);
  if (p.startsWith("/api/")) return erreur(404, "introuvable", "Adresse inconnue");
  return null;
}

const ENTETES = {
  "x-content-type-options": "nosniff",
  "referrer-policy": "same-origin",
  "x-frame-options": "DENY",
  "content-security-policy": "default-src 'self'; style-src 'self' 'unsafe-inline'; img-src 'self' data:; frame-ancestors 'none'; base-uri 'none'; form-action 'self'",
};

function securiser(r) {
  const out = new Response(r.body, r);
  for (const [k, v] of Object.entries(ENTETES)) if (!out.headers.has(k)) out.headers.set(k, v);
  return out;
}

let tablesPretes = false;

async function tables(env) {
  if (!tablesPretes) {
    await env.DB.batch(SCHEMA.map((q) => env.DB.prepare(q)));
    tablesPretes = true;
  }
}

export default {
  // chaque lundi peu après 0 h UTC (wrangler.jsonc, « triggers ») : podium du défi fini, nouveau défi, annonce Discord
  async scheduled(event, env, ctx) {
    await tables(env);
    ctx.waitUntil(tournerDefis(env).then((r) => console.log("defi", JSON.stringify(r))));
  },
  async fetch(req, env) {
    const url = new URL(req.url);
    try {
      await tables(env);
      const r = await aiguiller(req, env, url);
      if (r) return securiser(r);
      const p = await env.ASSETS.fetch(new Request(new URL("/404.html", url)));
      return securiser(new Response(p.body, { status: 404, headers: p.headers }));
    } catch (e) {
      console.error("erreur", e && e.stack ? e.stack : e);
      return securiser(erreur(500, "serveur", "Erreur du serveur, réessaie dans un moment"));
    }
  },
};
