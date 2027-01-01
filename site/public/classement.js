import { JEUX, MOI, T, api, chrono, date, ecart, el, garderParametres, parametres } from "/app.js";

const $ = (id) => document.getElementById(id);
const voulu = parametres();
let etat = { jeu: voulu.get("jeu"), circuit: voulu.get("circuit"), groupe: voulu.get("groupe"), voiture: voulu.get("voiture") };

function vide(texte) {
  $("vide").textContent = texte;
  $("vide").hidden = false;
  $("bloc").hidden = true;
  $("groupes").replaceChildren();
  $("voiture").replaceChildren();
}

async function chargerJeux() {
  let liste = [];
  try {
    liste = (await api("/api/jeux")).jeux;
  } catch (e) {
    return vide(e.message);
  }
  if (!liste.length) {
    $("jeu").replaceChildren(...Object.entries(JEUX).map(([k, nom]) => el("option", { value: k, text: nom })));
    $("circuit").replaceChildren();
    return vide(T("Pas encore de tour dans le classement : sois le premier !", "No lap on the leaderboard yet: be the first!"));
  }
  $("jeu").replaceChildren(...liste.map((j) => el("option", { value: j.jeu, text: j.nom })));
  if (!liste.some((j) => j.jeu === etat.jeu)) etat.jeu = liste[0].jeu;
  $("jeu").value = etat.jeu;
  await chargerCircuits();
}

async function chargerCircuits() {
  const { circuits } = await api("/api/circuits?jeu=" + encodeURIComponent(etat.jeu));
  $("circuit").replaceChildren(...circuits.map((c) => el("option", { value: c.circuit, text: `${c.circuit} (${c.n})` })));
  if (!circuits.length) return vide(T("Pas encore de tour sur ce jeu.", "No lap for this game yet."));
  if (!circuits.some((c) => c.circuit === etat.circuit)) etat.circuit = circuits[0].circuit;
  $("circuit").value = etat.circuit;
  await chargerClassement();
}

async function chargerClassement() {
  const q = new URLSearchParams({ jeu: etat.jeu, circuit: etat.circuit });
  if (etat.groupe) q.set("groupe", etat.groupe);
  if (etat.voiture) q.set("voiture", etat.voiture);
  let d;
  try {
    d = await api("/api/classement?" + q);
  } catch (e) {
    return vide(e.message);
  }
  etat.groupe = d.groupe;
  etat.voiture = d.voiture || null;
  garderParametres(etat);
  // 28/12 : filtre par voiture (« Toutes les voitures » = le meilleur de chaque pilote dans la catégorie)
  $("voiture").replaceChildren(
    el("option", { value: "", text: T("Toutes les voitures", "All cars") }),
    ...(d.voitures || []).map((v) => el("option", { value: v.voiture, text: `${v.voiture} (${v.n})` })),
  );
  $("voiture").value = etat.voiture || "";
  $("voiture").disabled = (d.voitures || []).length < 2 && !etat.voiture;
  $("groupes").replaceChildren(
    ...d.groupes.map((g) =>
      el("button", {
        type: "button",
        "aria-pressed": String(g.groupe === d.groupe),
        text: `${g.groupe} · ${g.n}`,
        onclick: () => {
          etat.groupe = g.groupe;
          etat.voiture = null;
          chargerClassement();
        },
      }),
    ),
  );
  if (!d.lignes.length) return vide(T("Pas encore de tour ici.", "No lap here yet."));
  const moi = await MOI;
  const admin = !!moi.admin;
  $("col-admin").hidden = !admin;
  const premier = d.lignes[0].temps_ms;
  $("lignes").replaceChildren(
    ...d.lignes.map((l, i) =>
      el(
        "tr",
        { class: [i < 3 ? "podium" : "", l.moi ? "moi" : ""].join(" ").trim() || null },
        el("td", { class: "rang", text: String(i + 1) }),
        el(
          "td",
          {},
          l.moi ? `${l.pseudo} (${T("toi", "you")})` : l.pseudo,
          l.trophees
            ? el("span", { class: "tro-badge", text: `🏆 ${l.trophees}`, title: T(`${l.trophees} trophées Apex sur 57`, `${l.trophees} Apex trophies out of 57`) })
            : null,
        ),
        el("td", { class: "masquer-mobile", text: l.voiture }),
        el("td", { class: "temps", text: chrono(l.temps_ms), title: l.secteurs ? l.secteurs.map(chrono).join(" · ") : null }),
        el("td", { class: "ecart", text: ecart(l.temps_ms - premier) }),
        el("td", { class: "masquer-mobile", text: date(l.quand) }),
        admin
          ? el(
              "td",
              {},
              el("button", {
                type: "button",
                class: "petit danger",
                text: T("Effacer", "Delete"),
                onclick: async () => {
                  if (!confirm(T(`Effacer le tour de ${l.pseudo} ?`, `Delete ${l.pseudo}'s lap?`))) return;
                  await api("/api/tours/effacer", { method: "POST", body: { joueur: l.joueur, jeu: d.jeu, circuit: d.circuit, groupe: d.groupe, voiture: l.voiture } });
                  chargerClassement();
                },
              }),
            )
          : null,
      ),
    ),
  );
  $("vide").hidden = true;
  $("bloc").hidden = false;
}

$("jeu").addEventListener("change", () => {
  etat = { jeu: $("jeu").value, circuit: null, groupe: null, voiture: null };
  chargerCircuits().catch((e) => vide(e.message));
});
$("circuit").addEventListener("change", () => {
  etat.circuit = $("circuit").value;
  etat.groupe = null;
  etat.voiture = null;
  chargerClassement();
});
$("voiture").addEventListener("change", () => {
  etat.voiture = $("voiture").value || null;
  chargerClassement();
});

chargerJeux().catch((e) => vide(e.message));
