// Chiffres du site en direct (29/12) : la bande de l'accueil et les bandeaux des pages. Chaque <b data-ch="records"> est rempli.
import { LANG } from "./app.js";

// 1 234 -> « 1 234 » ; 18 600 -> « 18,6K » ; 2 270 000 -> « 2,27M » (le K et le M en couleur)
export function court(n) {
  n = Number(n) || 0;
  const v = (x, d) => {
    let t = x.toFixed(d);
    if (t.includes(".")) t = t.replace(/0+$/, "").replace(/\.$/, ""); // 18.60 -> 18.6, 20.0 -> 20 (mais 200 reste 200)
    return t.replace(".", LANG === "en" ? "." : ",");
  };
  if (n >= 1e6) return `${v(n / 1e6, n >= 1e7 ? 1 : 2)}<i>M</i>`;
  if (n >= 1e4) return `${v(n / 1e3, n >= 1e5 ? 0 : 1)}<i>K</i>`;
  return n.toLocaleString(LANG === "en" ? "en-US" : "fr-FR");
}

async function chiffres() {
  const cases = document.querySelectorAll("[data-ch]");
  if (!cases.length) return;
  try {
    const d = await (await fetch("/api/chiffres")).json();
    if (!d.ok) return;
    for (const e of cases) if (e.dataset.ch in d) e.innerHTML = court(d[e.dataset.ch]);
    for (const box of document.querySelectorAll(".chiffres[hidden], .bandeau-chiffres[hidden]")) box.hidden = false;
  } catch {
    // site injoignable : pas de chiffres, le reste de la page marche
  }
}

chiffres();
