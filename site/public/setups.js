import { JEUX, MOI, T, api, chrono, date, el, garderParametres, lienConnexion, lireChrono, parametres } from "/app.js";

const $ = (id) => document.getElementById(id);
const voulu = parametres();
let etat = { jeu: Object.hasOwn(JEUX, voulu.get("jeu")) ? voulu.get("jeu") : "lmu", circuit: voulu.get("circuit") || "" };

function taille(n) {
  return n < 1024 ? `${n} o` : `${(n / 1024).toFixed(1)} Ko`;
}

function carte(s) {
  const meta = [s.circuit, s.voiture + (s.classe ? ` (${s.classe})` : ""), s.pseudo + (s.moi ? ` (${T("toi", "you")})` : ""), date(s.quand)];
  return el(
    "div",
    { class: "carte setup" },
    el("h3", { text: s.titre }),
    el("p", { class: "meta", text: meta.join(" · ") }),
    s.note ? el("p", { class: "note", text: s.note }) : null,
    s.temps_ms ? el("p", { class: "meta", text: T("Chrono : ", "Lap time: ") + chrono(s.temps_ms) }) : null,
    el(
      "div",
      { class: "actions" },
      el("a", { class: "bouton petit", href: `/setups/${s.id}/telecharger`, text: T("Télécharger", "Download") }),
      s.effacable
        ? el("button", {
            type: "button",
            class: "petit danger",
            text: T("Effacer", "Delete"),
            onclick: async () => {
              if (!confirm(T(`Effacer « ${s.titre} » ?`, `Delete "${s.titre}"?`))) return;
              await api(`/api/setups/${s.id}/effacer`, { method: "POST" });
              charger();
            },
          })
        : null,
      el("span", { class: "compte-dl", text: `${s.nom_fichier} · ${taille(s.taille)} · ⬇ ${s.telechargements}` }),
    ),
  );
}

async function charger() {
  garderParametres(etat);
  let d;
  try {
    d = await api(`/api/setups?jeu=${encodeURIComponent(etat.jeu)}&circuit=${encodeURIComponent(etat.circuit)}`);
  } catch (e) {
    $("vide").textContent = e.message;
    $("vide").hidden = false;
    return;
  }
  const tous = el("option", { value: "", text: T("Tous les circuits", "All tracks") });
  $("circuit").replaceChildren(tous, ...d.circuits.map((c) => el("option", { value: c.circuit, text: `${c.circuit} (${c.n})` })));
  $("circuit").value = d.circuits.some((c) => c.circuit === etat.circuit) ? etat.circuit : "";
  $("circuits-connus").replaceChildren(...d.circuits.map((c) => el("option", { value: c.circuit })));
  $("liste").replaceChildren(...d.setups.map(carte));
  $("vide").textContent = T("Pas encore de setup ici : partage le tien !", "No setup here yet: share yours!");
  $("vide").hidden = d.setups.length > 0;
}

function remplirJeux(select, valeur) {
  select.replaceChildren(...Object.entries(JEUX).map(([k, nom]) => el("option", { value: k, text: nom })));
  select.value = valeur;
}

async function deposer(ev) {
  ev.preventDefault();
  const f = ev.target;
  const msg = $("depot-message");
  const fichier = f.fichier.files[0];
  msg.className = "message large";
  if (!fichier) return;
  if (fichier.size > 64 * 1024) {
    msg.textContent = T("Fichier trop gros : 64 Ko au plus.", "File too big: 64 KB at most.");
    msg.classList.add("erreur");
    return;
  }
  const temps = f.temps.value.trim() ? lireChrono(f.temps.value) : null;
  if (f.temps.value.trim() && !temps) {
    msg.textContent = T("Chrono illisible : écris-le comme 1:42.317.", "Unreadable lap time: write it like 1:42.317.");
    msg.classList.add("erreur");
    return;
  }
  const bouton = f.querySelector("button[type=submit]");
  bouton.disabled = true;
  msg.textContent = "…";
  try {
    await api("/api/setups", {
      method: "POST",
      body: {
        jeu: f.jeu.value,
        circuit: f.circuit.value,
        voiture: f.voiture.value,
        classe: f.classe.value,
        titre: f.titre.value,
        note: f.note.value,
        temps_ms: temps,
        nom_fichier: fichier.name,
        contenu: await fichier.text(),
      },
    });
    msg.textContent = T("Setup partagé, merci !", "Setup shared, thanks!");
    msg.classList.add("ok");
    etat = { jeu: f.jeu.value, circuit: f.circuit.value.trim() };
    $("jeu").value = etat.jeu;
    f.titre.value = f.note.value = f.temps.value = "";
    f.fichier.value = "";
    charger();
  } catch (e) {
    msg.textContent = e.message;
    msg.classList.add("erreur");
  } finally {
    bouton.disabled = false;
  }
}

remplirJeux($("jeu"), etat.jeu);
remplirJeux($("depot-jeu"), etat.jeu);
$("jeu").addEventListener("change", () => {
  etat = { jeu: $("jeu").value, circuit: "" };
  $("depot-jeu").value = etat.jeu;
  charger();
});
$("circuit").addEventListener("change", () => {
  etat.circuit = $("circuit").value;
  charger();
});
$("depot").addEventListener("submit", deposer);
MOI.then((m) => {
  $("depot").hidden = !m.connecte;
  $("pas-connecte").hidden = !!m.connecte;
  $("lien-connexion").href = lienConnexion();
});
charger();
