import { MOI, T, api, chrono, ecart, el } from "/app.js";

const $ = (id) => document.getElementById(id);

function vide(texte) {
  $("vide").textContent = texte;
  $("vide").hidden = false;
  $("bloc").hidden = true;
}

function ilYa(ms) {
  // 28/12 : quand le tour a été fait (« il y a 12 min »)
  const m = Math.max(0, Math.round((Date.now() - ms) / 60000));
  if (m < 1) return T("à l'instant", "just now");
  if (m < 60) return T(`il y a ${m} min`, `${m} min ago`);
  const h = Math.round(m / 60);
  if (h < 48) return T(`il y a ${h} h`, `${h} h ago`);
  return T(`il y a ${Math.round(h / 24)} jours`, `${Math.round(h / 24)} days ago`);
}

function finDans(ms) {
  const h = Math.max(0, Math.round((ms - Date.now()) / 3600000));
  return h >= 48 ? T(`encore ${Math.round(h / 24)} jours`, `${Math.round(h / 24)} days left`) : T(`encore ${h} h`, `${h} h left`);
}

async function charger() {
  let d;
  try {
    d = await api("/api/defi");
  } catch (e) {
    return vide(e.message);
  }
  if (!d.defi) {
    $("encours").hidden = true;
    vide(T("Pas encore de défi : il faut d'abord des chronos de Le Mans Ultimate au classement.", "No challenge yet: Le Mans Ultimate laps are needed on the leaderboard first."));
  } else {
    $("encours").hidden = false;
    $("titre").textContent = `🏁 ${d.defi.circuit} · ${d.defi.groupe}`;
    // 29/12 : les chiffres du bandeau en haut de la page
    const h = Math.max(0, Math.round((d.defi.fin - Date.now()) / 3600000));
    $("dc-quoi").textContent = `🏁 ${d.defi.circuit} · ${d.defi.groupe}`;
    $("dc-quoi").hidden = false;
    $("dc-pilotes").textContent = String(d.lignes.length);
    $("dc-fin").textContent = h >= 48 ? T(`${Math.round(h / 24)} j`, `${Math.round(h / 24)} d`) : `${h} h`;
    $("defi-chiffres").hidden = false;
    const fin = new Date(d.defi.fin).toLocaleString(T("fr-FR", "en-GB"), { weekday: "long", day: "numeric", month: "long", hour: "2-digit", minute: "2-digit" });
    $("fin").textContent = T(`Le Mans Ultimate · jusqu'au ${fin} (${finDans(d.defi.fin)})`, `Le Mans Ultimate · until ${fin} (${finDans(d.defi.fin)})`);
    const t = d.lignes[0];
    // 28/12 (idée de Laurent) : le meilleur du moment en gros, mis à jour tout seul
    $("tete").hidden = !t;
    if (t) $("tete").textContent = T(`🥇 En tête : ${t.pseudo} en ${chrono(t.temps_ms)} (${t.voiture}), ${ilYa(t.quand)}`, `🥇 Leading: ${t.pseudo} in ${chrono(t.temps_ms)} (${t.voiture}), ${ilYa(t.quand)}`);
    $("maj").textContent = T(
      `Mis à jour tout seul toutes les 30 secondes · dernière mise à jour ${new Date().toLocaleTimeString("fr-FR", { hour: "2-digit", minute: "2-digit", second: "2-digit" })}`,
      `Updates by itself every 30 seconds · last update ${new Date().toLocaleTimeString("en-GB", { hour: "2-digit", minute: "2-digit", second: "2-digit" })}`,
    );
    if (!d.lignes.length) vide(T("Personne n'a encore roulé ce défi : à toi de jouer !", "Nobody has driven this challenge yet: your turn!"));
    else {
      const premier = d.lignes[0].temps_ms;
      $("lignes").replaceChildren(
        ...d.lignes.map((l) =>
          el(
            "tr",
            { class: [l.rang <= 3 ? "podium" : "", l.moi ? "moi" : ""].join(" ").trim() || null },
            el("td", { class: "rang", text: String(l.rang) }),
            el("td", { text: l.moi ? `${l.pseudo} (${T("toi", "you")})` : l.pseudo }),
            el("td", { class: "masquer-mobile", text: l.voiture }),
            el("td", { class: "temps", text: chrono(l.temps_ms), title: l.secteurs ? l.secteurs.map(chrono).join(" · ") : null }),
            el("td", { class: "ecart", text: ecart(l.temps_ms - premier) }),
            el("td", { class: "masquer-mobile", text: l.quand ? ilYa(l.quand) : "" }),
          ),
        ),
      );
      $("vide").hidden = true;
      $("bloc").hidden = false;
    }
  }
  const med = ["🥇", "🥈", "🥉"];
  $("passes-vide").hidden = d.passes.length > 0;
  $("passes").replaceChildren(
    ...d.passes.map((p) =>
      el(
        "div",
        { class: "carte" },
        el("h3", { text: `${p.circuit} · ${p.groupe} — ${T("semaine du", "week of")} ${new Date(p.semaine).toLocaleDateString(T("fr-FR", "en-GB"))}` }),
        p.podium.length
          ? el("p", { text: p.podium.map((x, i) => `${med[i]} ${x.pseudo} ${chrono(x.temps_ms)}`).join("   ") })
          : el("p", { class: "vide", text: T("Personne cette semaine-là.", "Nobody that week.") }),
      ),
    ),
  );
  const moi = await MOI;
  $("admin").hidden = !moi.admin;
}

$("tourner").addEventListener("click", async () => {
  $("admin-msg").textContent = "…";
  try {
    const r = await api("/api/admin/defi/tourner", { method: "POST", body: {} });
    $("admin-msg").textContent = T(`${r.clotures} défi(s) clos · annonce : ${r.annonce} · rôle : ${r.role}`, `${r.clotures} challenge(s) closed · announcement: ${r.annonce} · role: ${r.role}`);
    charger();
  } catch (e) {
    $("admin-msg").textContent = e.message;
  }
});

charger();
// 28/12 : classement en direct, relu toutes les 30 s quand la page est affichée
setInterval(() => {
  if (!document.hidden) charger().catch(() => {});
}, 30000);
