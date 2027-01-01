// Mur des soutiens (accueil) : les noms, et pour les modérateurs, ajouter / retirer.
import { T, api, el } from "/app.js";

const $ = (id) => document.getElementById(id);

function afficher(d) {
  $("merci").hidden = !d.soutiens.length;
  $("merci-noms").replaceChildren(
    ...d.soutiens.map((s) =>
      el(
        "span",
        { class: "pastille" },
        "❤️ " + s.nom,
        d.admin && s.id
          ? el("button", {
              type: "button",
              class: "petit danger",
              text: "✕",
              title: T("Retirer", "Remove"),
              onclick: async () => {
                if (!confirm(T(`Retirer ${s.nom} du mur ?`, `Remove ${s.nom} from the wall?`))) return;
                afficher({ ...(await api("/api/admin/soutiens", { method: "POST", body: { effacer: s.id } })), admin: true });
              },
            })
          : null,
      ),
    ),
  );
  $("merci-admin").hidden = !d.admin;
}

$("merci-ajout")?.addEventListener("click", async () => {
  try {
    afficher({ ...(await api("/api/admin/soutiens", { method: "POST", body: { nom: $("merci-nom").value } })), admin: true });
    $("merci-nom").value = "";
    $("merci-msg").textContent = "✓";
  } catch (e) {
    $("merci-msg").textContent = e.message;
  }
});

api("/api/soutiens").then(afficher).catch(() => {});
