// Commun à toutes les pages : langue (français / anglais), connexion, petits outils.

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

function langue() {
  try {
    const l = localStorage.getItem("apex-lang");
    if (l === "fr" || l === "en") return l;
  } catch {
    /* stockage indisponible */
  }
  return (navigator.language || "fr").toLowerCase().startsWith("fr") ? "fr" : "en";
}

export const LANG = langue();
export const T = (fr, en) => (LANG === "en" ? en : fr);

/** Crée un élément sans jamais interpréter de HTML venu des données (textContent seulement). */
export function el(tag, attrs = {}, ...enfants) {
  const e = document.createElement(tag);
  for (const [k, v] of Object.entries(attrs)) {
    if (v === false || v == null) continue;
    if (k === "class") e.className = v;
    else if (k === "text") e.textContent = v;
    else if (k.startsWith("on")) e.addEventListener(k.slice(2), v);
    else e.setAttribute(k, v === true ? "" : v);
  }
  for (const c of enfants) if (c != null && c !== false) e.append(c);
  return e;
}

export async function api(chemin, options = {}) {
  const init = { credentials: "same-origin", ...options };
  if (options.body && typeof options.body !== "string") {
    init.body = JSON.stringify(options.body);
    init.headers = { "content-type": "application/json" };
  }
  const r = await fetch(chemin, init);
  let d = null;
  try {
    d = await r.json();
  } catch {
    /* pas du JSON */
  }
  if (!r.ok || !d || d.ok === false) throw new Error((d && d.message) || T("Erreur ", "Error ") + r.status);
  return d;
}

/** 102317 -> « 1:42.317 » */
export function chrono(ms) {
  if (!Number.isFinite(ms)) return "";
  const m = Math.floor(ms / 60000);
  const s = ((ms % 60000) / 1000).toFixed(3).padStart(6, "0");
  return m ? `${m}:${s}` : s;
}

export function ecart(ms) {
  return ms > 0 ? "+" + (ms / 1000).toFixed(3) : "";
}

export function date(ms) {
  return new Date(ms).toLocaleDateString(LANG === "en" ? "en-GB" : "fr-FR", { day: "numeric", month: "short", year: "numeric" });
}

/** « 1:42.317 » ou « 102.317 » -> millisecondes (null si illisible) */
export function lireChrono(t) {
  const m = String(t || "")
    .trim()
    .replace(",", ".")
    .match(/^(?:(\d{1,2}):)?(\d{1,2}(?:\.\d{1,3})?)$/);
  if (!m) return null;
  const ms = Math.round(((Number(m[1]) || 0) * 60 + Number(m[2])) * 1000);
  return ms >= 20000 && ms <= 3600000 ? ms : null;
}

export function lienConnexion() {
  return "/connexion?retour=" + encodeURIComponent(location.pathname + location.search);
}

/** Paramètres de l'adresse (?jeu=…&circuit=…) pour pouvoir partager un lien. */
export function parametres() {
  return new URLSearchParams(location.search);
}

export function garderParametres(p) {
  const q = new URLSearchParams();
  for (const [k, v] of Object.entries(p)) if (v) q.set(k, v);
  try {
    history.replaceState(null, "", location.pathname + (q.toString() ? "?" + q : ""));
  } catch {
    /* adresse non modifiable (page dans un cadre) : sans gravité */
  }
}

// ------------------------------------------------------------------ au chargement de chaque page
function traduire() {
  if (LANG !== "en") return;
  document.documentElement.lang = "en";
  for (const e of document.querySelectorAll("[data-en]")) e.textContent = e.dataset.en;
  for (const e of document.querySelectorAll("[data-en-placeholder]")) e.placeholder = e.dataset.enPlaceholder;
  for (const e of document.querySelectorAll("[data-en-title]")) e.title = e.dataset.enTitle;
}

function boutonLangue() {
  const b = document.getElementById("langue");
  if (!b) return;
  b.textContent = LANG === "en" ? "FR" : "EN";
  b.title = LANG === "en" ? "Passer en français" : "Switch to English";
  b.addEventListener("click", () => {
    try {
      localStorage.setItem("apex-lang", LANG === "en" ? "fr" : "en");
    } catch {
      /* stockage indisponible */
    }
    location.reload();
  });
}

function pageCourante() {
  for (const a of document.querySelectorAll("nav a[href^='/']")) {
    if (a.getAttribute("href") === location.pathname.replace(/\.html$/, "")) a.setAttribute("aria-current", "page");
  }
}

export const MOI = api("/api/moi").catch(() => ({ connecte: false, discord: false }));

traduire();
boutonLangue();
pageCourante();
MOI.then((m) => {
  const a = document.getElementById("nav-compte");
  if (!a) return;
  if (m.connecte) {
    a.textContent = m.pseudo;
    a.title = T("Mon compte", "My account");
  } else {
    a.textContent = T("Se connecter", "Log in");
    a.href = lienConnexion();
  }
});
