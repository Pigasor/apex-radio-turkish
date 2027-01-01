import { JEUX, MOI, T, api, chrono, date, el } from "/app.js";
import { MAX, PALIERS, TROPHEES } from "/trophees-liste.js";

const $ = (id) => document.getElementById(id);
const MEDAILLES = ["", "🥉", "🥈", "🥇"];

function trophees(t) {
  $("tro-vide").hidden = !!t;
  $("tro-bloc").hidden = !t;
  if (!t) return;
  $("tro-total").textContent = `${t.total} / ${t.max || MAX}`;
  $("tro-quand").textContent = T("envoyés par Apex le ", "sent by Apex on ") + date(t.quand);
  $("tro-role").textContent = PALIERS[t.palier - 1]?.nom || T("pas encore de rôle", "no role yet");
  const suivant = PALIERS[t.palier];
  $("tro-prochain").textContent = suivant ? T(`prochain : ${suivant.nom} à ${suivant.n} trophées`, `next: ${suivant.nom} at ${suivant.n} trophies`) : "";
  const apart = [t.chiffres.victoires >= 1 ? "🏆 " + T("Vainqueur", "Winner") : null, t.chiffres.heures >= 100 ? "🌙 Marathonien" : null].filter(Boolean);
  $("tro-apart").textContent = apart.join(" · ") || T("pas encore", "not yet");
  $("tro-grille").replaceChildren(
    ...TROPHEES.map((x) => {
      const n = t.niveaux[x.id] || 0;
      const simple = x.seuils.length === 1;
      return el(
        "div",
        { class: "trophee" + (n ? " obtenu" : ""), title: x.seuils.length > 1 ? x.seuils.map((s, i) => MEDAILLES[i + 1] + " " + s).join("  ") : null },
        el("span", { class: "icone", text: x.icone }),
        el("span", { class: "medaille", text: simple ? (n ? "✅" : "⬜") : MEDAILLES[n] || "⬜" }),
        el("h3", { text: T(...x.nom) }),
        el("p", { text: T(...x.quoi) }),
      );
    }),
  );
}

function roles(r) {
  $("roles-etat").textContent = r.relie
    ? T("✅ Rôles Discord reliés depuis le ", "✅ Discord roles linked since ") + date(r.depuis)
    : T("Rôles Discord pas encore reliés.", "Discord roles not linked yet.");
  $("roles-etat").className = "message" + (r.relie ? " ok" : "");
  $("roles-relier").hidden = r.relie;
  $("roles-delier").hidden = !r.relie;
}

async function admin(methode) {
  const msg = $("admin-msg");
  msg.className = "message";
  msg.textContent = "…";
  try {
    const r = await api("/api/admin/roles-discord", { method: methode });
    msg.textContent =
      (methode === "POST" ? T("Envoyé à Discord :\n", "Sent to Discord:\n") : "") +
      (r.criteres.length ? r.criteres.map((c) => `${c.key} · ${c.name} (type ${c.type})`).join("\n") : T("Aucun critère chez Discord pour l'instant.", "No criteria on Discord yet."));
    msg.classList.add("ok");
  } catch (e) {
    msg.textContent = e.message;
    msg.classList.add("erreur");
  }
}

async function charger() {
  const d = await api("/api/moi/donnees");
  $("pseudo").value = d.pseudo;
  $("apex-etat").textContent = d.apex
    ? T(`Apex est relié sur ${d.apex} PC.`, `Apex is linked on ${d.apex} PC${d.apex > 1 ? "s" : ""}.`)
    : T("Aucun Apex relié pour l'instant.", "No Apex linked yet.");
  $("delier").hidden = !d.apex;
  trophees(d.trophees);
  roles(d.roles);
  $("admin-roles").hidden = !d.admin;

  $("tours").replaceChildren(
    ...d.tours.map((t) =>
      el(
        "tr",
        {},
        el("td", { text: JEUX[t.jeu] || t.jeu }),
        el("td", { text: t.circuit }),
        el("td", { class: "masquer-mobile", text: t.voiture }),
        el("td", { class: "temps", text: chrono(t.temps_ms), title: date(t.quand) }),
        el(
          "td",
          {},
          el("button", {
            type: "button",
            class: "petit danger",
            text: T("Effacer", "Delete"),
            onclick: async () => {
              if (!confirm(T("Effacer ce chrono du classement ?", "Remove this lap from the leaderboard?"))) return;
              await api("/api/tours/effacer", { method: "POST", body: { jeu: t.jeu, circuit: t.circuit, groupe: t.groupe } });
              charger();
            },
          }),
        ),
      ),
    ),
  );
  $("tours-vide").hidden = d.tours.length > 0;
  $("tours-bloc").hidden = !d.tours.length;

  $("setups").replaceChildren(
    ...d.setups.map((s) =>
      el(
        "div",
        { class: "carte setup" },
        el("h3", { text: s.titre }),
        el("p", { class: "meta", text: [JEUX[s.jeu] || s.jeu, s.circuit, s.voiture, date(s.quand), `⬇ ${s.telechargements}`].join(" · ") }),
        el(
          "div",
          { class: "actions" },
          el("a", { class: "bouton petit creux", href: `/setups/${s.id}/telecharger`, text: T("Télécharger", "Download") }),
          el("button", {
            type: "button",
            class: "petit danger",
            text: T("Effacer", "Delete"),
            onclick: async () => {
              if (!confirm(T(`Effacer « ${s.titre} » ?`, `Delete "${s.titre}"?`))) return;
              await api(`/api/setups/${s.id}/effacer`, { method: "POST" });
              charger();
            },
          }),
        ),
      ),
    ),
  );
  $("setups-vide").hidden = d.setups.length > 0;
}

$("form-pseudo").addEventListener("submit", async (ev) => {
  ev.preventDefault();
  const msg = $("msg-pseudo");
  msg.className = "message";
  try {
    const r = await api("/api/moi/pseudo", { method: "POST", body: { pseudo: $("pseudo").value } });
    $("pseudo").value = r.pseudo;
    $("nav-compte").textContent = r.pseudo;
    msg.textContent = T("Enregistré.", "Saved.");
    msg.classList.add("ok");
  } catch (e) {
    msg.textContent = e.message;
    msg.classList.add("erreur");
  }
});

$("delier").addEventListener("click", async () => {
  if (!confirm(T("Délier tous tes Apex ? Ils n'enverront plus rien au site.", "Unlink all your Apex? They will stop sending anything to the site."))) return;
  await api("/api/moi/delier-apex", { method: "POST" });
  charger();
});

$("roles-delier").addEventListener("click", async () => {
  if (!confirm(T("Délier tes rôles Discord ? Les rôles liés à Apex te seront retirés.", "Unlink your Discord roles? The roles linked to Apex will be removed."))) return;
  await api("/api/moi/delier-discord", { method: "POST" });
  charger();
});
$("admin-envoyer").addEventListener("click", () => admin("POST"));
$("admin-voir").addEventListener("click", () => admin("GET"));

$("sortir").addEventListener("click", async () => {
  await api("/api/deconnexion", { method: "POST" });
  location.href = "/";
});

$("effacer").addEventListener("click", async () => {
  if (!confirm(T("Tout effacer ? Ton compte, tes chronos et tes setups disparaissent tout de suite.", "Delete everything? Your account, lap times and setups disappear right away."))) return;
  await api("/api/moi/effacer", { method: "POST" });
  location.href = "/";
});

MOI.then((m) => {
  $("connecte").hidden = !m.connecte;
  $("deconnecte").hidden = !!m.connecte;
  $("pas-de-discord").hidden = m.connecte || m.discord !== false;
  if (m.connecte) {
    charger()
      .then(() => {
        if (new URLSearchParams(location.search).get("roles") === "relies") {
          const e = $("roles-etat");
          e.textContent = T(
            "✅ C'est relié ! Retourne sur Discord : nom du serveur → « Rôles liés », puis choisis ton rôle.",
            "✅ Linked! Go back to Discord: server name → « Linked Roles », then pick your role.",
          );
          e.scrollIntoView({ block: "center" });
        }
      })
      .catch((e) => alert(e.message));
  }
});
