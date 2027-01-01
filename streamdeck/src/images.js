// Images des touches (SVG 144 x 144), style Apex Radio : fond noir, coin bleu en haut à gauche,
// coin rose en bas à droite, grosse icône blanche (ou de la couleur de l'état), texte en gras.
// Pas de filtres SVG (le Stream Deck ne les affiche pas toujours) : la lueur est faite avec des traits superposés.

const CYAN = "#22e3ff";
const RED = "#ff3b5c";
const GREEN = "#2ee59d";
const AMBER = "#ffb02e";
const GREY = "#5b6573";
const PINK = "#ff2e88";
const WHITE = "#ffffff";
const FONT = "Arial, Helvetica, sans-serif";

const T = {
    fr: {
        offline: "APEX ?", offline2: "pas lancé", talk: "PARLER", listen: "J'ÉCOUTE", think: "…",
        spotter: "SPOTTER", quiet: "SILENCE", voice: "RADIO", repeat: "RÉPÈTE", launch: "LANCER LMU",
        on: "OUI", off: "NON", ask: "QUESTION", pos: "PLACE", fuel: "ESSENCE", gap_ahead: "DEVANT",
        gap_behind: "DERRIÈRE", box: "BOX", last: "DERNIER", best: "MEILLEUR", laps: "tours", lapsIn: "dans",
        now: "CE TOUR", none: "pas d'arrêt", wait: "en attente",
    },
    en: {
        offline: "APEX ?", offline2: "not running", talk: "TALK", listen: "LISTENING", think: "…",
        spotter: "SPOTTER", quiet: "QUIET", voice: "RADIO", repeat: "REPEAT", launch: "START LMU",
        on: "ON", off: "OFF", ask: "QUESTION", pos: "POSITION", fuel: "FUEL", gap_ahead: "AHEAD",
        gap_behind: "BEHIND", box: "BOX", last: "LAST", best: "BEST", laps: "laps", lapsIn: "in",
        now: "THIS LAP", none: "no stop", wait: "waiting",
    },
    // version turque
    tr: {
        offline: "APEX ?", offline2: "açık değil", talk: "KONUŞ", listen: "DİNLİYOR", think: "…",
        spotter: "SPOTTER", quiet: "SESSİZ", voice: "TELSİZ", repeat: "TEKRAR", launch: "LMU'YU AÇ",
        on: "AÇIK", off: "KAPALI", ask: "SORU", pos: "SIRA", fuel: "YAKIT", gap_ahead: "ÖNDEKİ",
        gap_behind: "ARKADAKİ", box: "PİT", last: "SON", best: "EN İYİ", laps: "tur", lapsIn: "",
        now: "BU TUR", none: "pit yok", wait: "bekleniyor",
    },
};

const esc = (s) => String(s).replace(/&/g, "&amp;").replace(/</g, "&lt;").replace(/>/g, "&gt;");

// kind "cmd" : bandes de course (touches qui agissent) ; "info" : cadre néon bleu → rose (infos en direct)
function frame(color, inner, dim = false, kind = "cmd") {
    const c1 = dim ? GREY : CYAN, c2 = dim ? GREY : PINK;
    const deco = kind === "info"
        ? `<defs><clipPath id="br"><path d="M144 0 L144 144 L0 144 Z"/></clipPath></defs>
<rect x="5.5" y="5.5" width="133" height="133" rx="19" fill="none" stroke="${c1}" stroke-width="7"/>
<rect x="5.5" y="5.5" width="133" height="133" rx="19" fill="none" stroke="${c2}" stroke-width="7" clip-path="url(#br)"/>`
        : `<path d="M0 0 H40 L0 40 Z" fill="${c1}"/><path d="M0 50 L50 0 H58 L0 58 Z" fill="${c1}"/>
<path d="M144 144 H104 L144 104 Z" fill="${c2}"/><path d="M144 94 L94 144 H86 L144 86 Z" fill="${c2}"/>`;
    return `<svg xmlns="http://www.w3.org/2000/svg" width="144" height="144" viewBox="0 0 144 144">
<rect width="144" height="144" fill="#08080a"/>
${deco}
${inner}
</svg>`;
}

// couleur de l'icône et du gros texte : blanc par défaut, couleur seulement si elle signale un état
const ink = (color) => (color === CYAN ? WHITE : color);

function text(x, y, s, size, color, weight = "bold", opacity = 1) {
    return `<text x="${x}" y="${y}" font-family="${FONT}" font-size="${size}" font-weight="${weight}" fill="${color}" fill-opacity="${opacity}" text-anchor="middle">${esc(s)}</text>`;
}

// texte qui rétrécit pour tenir dans la touche
function fit(s, max, width = 118) {
    const n = String(s).length || 1;
    return Math.max(14, Math.min(max, Math.floor(width / (n * 0.62))));
}

function glow(path, color, w = 10) {
    return `<g fill="none" stroke-linecap="round" stroke-linejoin="round"><path d="${path}" stroke="${color}" stroke-width="${w}"/></g>`;
}

const ICONS = {
    mic: "M72 28 a12 12 0 0 1 12 12 v18 a12 12 0 0 1 -24 0 v-18 a12 12 0 0 1 12 -12 z M48 56 a24 24 0 0 0 48 0 M72 80 v12 M60 92 h24",
    spotter: "M40 58 l-14 0 M34 50 l-8 8 l8 8 M104 58 l14 0 M110 50 l8 8 l-8 8 M72 38 a20 20 0 1 1 -0.1 0 z M72 52 a6 6 0 1 1 -0.1 0 z",
    quiet: "M46 48 h12 l16 -14 v48 l-16 -14 h-12 z M88 46 l20 24 M108 46 l-20 24",
    voice: "M42 48 h12 l16 -14 v48 l-16 -14 h-12 z M84 46 a16 16 0 0 1 0 24 M94 38 a28 28 0 0 1 0 40",
    repeat: "M44 58 a28 28 0 0 1 50 -14 M96 36 v12 h-12 M100 62 a28 28 0 0 1 -50 14 M48 84 v-12 h12",
    launch: "M44 30 v62 M44 32 h46 l-10 14 l10 14 h-46",
    ask: "M58 44 a14 14 0 1 1 20 12 c-5 3 -6 6 -6 12 M72 82 v1",
};

function iconKey(icon, label, color, sub, subColor) {
    return frame(color, `<g transform="translate(72 ${sub ? 46 : 52}) scale(1.15) translate(-72 -60)">${glow(ICONS[icon], ink(color))}</g>
${text(72, sub ? 100 : 112, label, fit(label, 28, 100), WHITE)}
${sub ? text(72, 124, sub, 20, subColor || ink(color)) : ""}`, color === GREY);
}

function fmtGap(g, sign) {
    if (g == null || !isFinite(g)) return "—";
    return (sign > 0 ? "+" : "−") + Math.abs(g).toFixed(1);
}

function fmtLap(t) {
    if (!t || !isFinite(t) || t <= 0) return "—";
    const m = Math.floor(t / 60);
    const s = t - m * 60;
    return `${m}:${s.toFixed(3).padStart(6, "0")}`;
}

function infoKey(what, sd, t) {
    const label = t[what] || t.pos;
    if (!sd) return frame(GREY, `${text(72, 40, label, 16, GREY)}${text(72, 86, t.offline, 26, GREY)}${text(72, 116, t.offline2, 14, GREY)}`, true);
    if (!sd.on_track) return frame(CYAN, `${text(72, 40, label, 16, CYAN, "bold", 0.8)}${text(72, 92, "—", 40, CYAN)}${text(72, 122, t.wait, 13, CYAN, "normal", 0.6)}`, true);
    let big = "—", sub = "", color = CYAN;
    if (what === "pos") {
        big = sd.pos ? `P${sd.pos}` : "—";
        sub = sd.cars ? `/ ${sd.cars}` : "";
    } else if (what === "fuel") {
        big = sd.fuel != null ? `${sd.fuel.toFixed(sd.fuel < 10 ? 1 : 0)} L` : "—";
        if (sd.range_laps == null && sd.energy != null) sub = `⚡ ${Math.round(sd.energy * 100)} %`;
        if (sd.range_laps != null) {
            sub = `≈ ${Math.floor(sd.range_laps)} ${t.laps}`;
            if (sd.range_laps < 2) color = RED;
            else if (sd.range_laps < 4) color = AMBER;
        }
    } else if (what === "gap_ahead") {
        big = fmtGap(sd.gap_ahead, 1);
        if (sd.gap_ahead != null && sd.gap_ahead < 1.0) color = GREEN;   // à portée d'attaque
    } else if (what === "gap_behind") {
        big = fmtGap(sd.gap_behind, -1);
        if (sd.gap_behind != null && sd.gap_behind < 1.0) color = AMBER; // il revient
    } else if (what === "box") {
        if (sd.box_in == null) { big = "—"; sub = t.none; }
        else if (sd.box_in <= 0) { big = t.now; color = RED; }
        else { big = String(sd.box_in); sub = t.laps; color = sd.box_in <= 1 ? AMBER : CYAN; }
    } else if (what === "last" || what === "best") {
        big = fmtLap(what === "last" ? sd.last : sd.best);
    }
    return frame(color, `${text(72, 38, label, 22, WHITE, "bold", 0.85)}
${text(72, 92, big, fit(big, 54, 118), ink(color))}
${sub ? text(72, 122, sub, 20, WHITE, "bold", 0.8) : ""}`, false, "info");
}

// ---- commandes de la voiture : l'icône change de couleur selon l'état réel dans LMU
const CAR_ICONS = {
    lights: "M58 40 a22 22 0 0 0 0 40 h10 v-40 z M80 44 h24 M80 60 h24 M80 76 h24",
    flash: "M58 40 a22 22 0 0 0 0 40 h10 v-40 z M80 46 l24 -8 M80 60 h24 M80 74 l24 8",
    ignition: "M48 60 a14 14 0 1 1 0.1 0 z M62 60 h42 M92 60 v12 M102 60 v9",
    starter: "M72 32 v28 M54 42 a26 26 0 1 0 36 0",
    limiter: "M38 80 a34 34 0 1 1 68 0 M72 80 l18 -20 M72 80 a4 4 0 1 1 0.1 0",
    wipers: "M36 86 a40 40 0 0 1 72 0 M72 86 l-22 -38",
    pit_request: "M50 90 l30 -30 M82 40 a14 14 0 1 0 18 18 l-10 -2 l-2 -10 z",
    chat: "M40 38 h64 a8 8 0 0 1 8 8 v30 a8 8 0 0 1 -8 8 h-34 l-18 14 v-14 h-12 a8 8 0 0 1 -8 -8 v-30 a8 8 0 0 1 8 -8 z",
};
const CAR_T = {
    fr: { lights: "PHARES", flash: "APPEL", ignition: "CONTACT", starter: "DÉMARRER", limiter: "LIMITEUR", wipers: "ESSUIE",
          neutral: "NEUTRE", pit_request: "STAND", on: "ALLUMÉS", off: "ÉTEINTS", cut: "COUPÉ", ignOn: "CONTACT", run: "MOTEUR",
          start: "…", active: "ACTIF", wip: ["ARRÊT", "AUTO", "LENT", "RAPIDE"], nokey: "pas réglé", tc: "TC", tccut: "TC CUT",
          tcslip: "TC SLIP", abs: "ABS", map: "CARTO", regen: "RÉGÉN", bias: "FREIN", dec: (v) => v.replace(".", ",").replace("%", " %") },
    en: { lights: "LIGHTS", flash: "FLASH", ignition: "IGNITION", starter: "START", limiter: "LIMITER", wipers: "WIPERS",
          neutral: "NEUTRAL", pit_request: "PIT", on: "ON", off: "OFF", cut: "OFF", ignOn: "ON", run: "RUNNING",
          start: "…", active: "ACTIVE", wip: ["OFF", "AUTO", "SLOW", "FAST"], nokey: "not set", tc: "TC", tccut: "TC CUT",
          tcslip: "TC SLIP", abs: "ABS", map: "MAP", regen: "REGEN", bias: "BIAS", dec: (v) => v },
    tr: { lights: "FARLAR", flash: "SELEK", ignition: "KONTAK", starter: "MARŞ", limiter: "LİMİTÖR", wipers: "SİLECEK",
          neutral: "BOŞ", pit_request: "PİT", on: "AÇIK", off: "KAPALI", cut: "KAPALI", ignOn: "AÇIK", run: "ÇALIŞIYOR",
          start: "…", active: "AKTİF", wip: ["KAPALI", "OTO", "YAVAŞ", "HIZLI"], nokey: "ayarsız", tc: "TC", tccut: "TC CUT",
          tcslip: "TC SLIP", abs: "ABS", map: "HARİTA", regen: "REJEN", bias: "FREN", dec: (v) => v.replace(".", ",").replace("%", " %") },
};

// langue des touches : celle d'Apex (en, tr), le français sinon (comme avant) ; Apex fermé : la dernière connue
let lastLang = "fr";
const keyLang = (sd) => {
    if (sd) lastLang = sd.lang === "en" || sd.lang === "tr" ? sd.lang : "fr";
    return lastLang;
};

function carKey(cmd, sd, ct) {
    const c = (sd && sd.car) || {};
    const live = !!(sd && sd.on_track && sd.car);
    const missing = sd && Array.isArray(sd.keys) && !sd.keys.includes(cmd);
    // réglages + / − : on affiche la valeur actuelle en gros
    const m = /^(tc|tccut|tcslip|abs|map|regen)_(up|down)$|^bias_(fwd|rear)$/.exec(cmd);
    if (m) {
        const what = m[1] || "bias", up = m[2] === "up" || m[3] === "fwd";
        let val = "—";
        if (live && what === "bias" && c.bias != null) val = ct.dec(`${c.bias.toFixed(1)}%`);
        else if (live && c[what] != null) val = String(c[what]);
        const col = up ? GREEN : PINK;
        const arrow = up ? "M72 22 l14 14 h-28 z" : "M72 50 l14 -14 h-28 z";
        return frame(missing ? GREY : col, `<path d="${arrow}" fill="${missing ? GREY : col}"/>
${text(72, 92, val, fit(val, 46, 112), WHITE)}
${text(72, 124, missing ? ct.nokey : ct[what], 20, missing ? GREY : WHITE, "bold", 0.85)}`, missing);
    }
    let col = CYAN, sub = "";
    if (cmd === "lights" && live) { col = c.lights ? AMBER : GREY; sub = c.lights ? ct.on : ct.off; }
    else if (cmd === "ignition" && live) {
        const run = (c.rpm || 0) > 300;
        col = run ? GREEN : c.ign ? AMBER : GREY; sub = run ? ct.run : c.ign ? ct.ignOn : ct.cut;
    } else if (cmd === "starter" && live) {
        const run = (c.rpm || 0) > 300;
        col = run ? GREEN : c.ign === 2 ? AMBER : CYAN; sub = run ? ct.run : c.ign === 2 ? ct.start : "";
    } else if (cmd === "limiter" && live) { col = c.limiter ? AMBER : GREY; sub = c.limiter ? ct.active : ct.off; }
    else if (cmd === "wipers" && live) { const w = c.wipers || 0; col = w ? GREEN : GREY; sub = ct.wip[w] || ""; }
    if (missing) { col = GREY; sub = ct.nokey; }
    const label = ct[cmd] || cmd.toUpperCase();
    if (cmd === "neutral") return frame(col, `${text(72, 80, "N", 64, ink(col))}${text(72, 120, label, 22, WHITE)}`, col === GREY);
    return frame(col, `<g transform="translate(72 ${sub ? 46 : 52}) scale(1.1) translate(-72 -60)">${glow(CAR_ICONS[cmd] || CAR_ICONS.pit_request, ink(col))}</g>
${text(72, sub ? 100 : 112, label, fit(label, 26, 108), WHITE)}
${sub ? text(72, 124, sub, 18, ink(col)) : ""}`, col === GREY);
}

function chatKey(st, sd, ct) {
    const label = (st.label || st.text || "TCHAT").toUpperCase().slice(0, 12);
    const col = sd ? CYAN : GREY;
    return frame(col, `<g transform="translate(72 48) scale(1.0) translate(-72 -60)">${glow(CAR_ICONS.chat, ink(col), 8)}</g>
${text(72, 112, label, fit(label, 26, 112), WHITE)}`, !sd);
}

export function keyImage(kind, sd, settings) {
    const t = T[keyLang(sd)];
    if (kind === "info") return infoKey(settings.what || "pos", sd, t);
    if (kind === "car") return carKey(settings.cmd || "lights", sd, CAR_T[keyLang(sd)]);
    if (kind === "chat") return chatKey(settings, sd, CAR_T[keyLang(sd)]);
    if (!sd) {
        const icon = { radio: "mic" }[kind] || kind;
        return frame(GREY, `${glow(ICONS[icon] || ICONS.ask, GREY)}${text(72, 112, t.offline, 18, GREY)}${text(72, 131, t.offline2, 12, GREY)}`, true);
    }
    switch (kind) {
        case "radio":
            if (sd.radio === "écoute") return iconKey("mic", t.listen, RED);
            if (sd.radio === "réflexion") return iconKey("mic", t.think, AMBER);
            return iconKey("mic", t.talk, CYAN);
        case "spotter":
            return iconKey("spotter", t.spotter, sd.spotter ? GREEN : GREY, sd.spotter ? t.on : t.off);
        case "quiet":
            return iconKey("quiet", t.quiet, sd.quiet ? AMBER : GREY, sd.quiet ? t.on : t.off);
        case "voice":
            return iconKey("voice", t.voice, sd.voice_on ? GREEN : RED, sd.voice_on ? t.on : t.off);
        case "repeat":
            return iconKey("repeat", t.repeat, CYAN);
        case "launch":
            return iconKey("launch", t.launch, sd.connected ? GREEN : CYAN);
        case "ask": {
            const label = (settings.label || "").trim() || t.ask;
            return iconKey("ask", label.toUpperCase(), CYAN);
        }
    }
    return frame(CYAN, "");
}

// ---- « Écran Apex » : une grande image sur tout le Stream Deck, découpée en touches.
// Chaque touche montre sa part de l'image (viewBox), quelle que soit la taille du Stream Deck (Mini, 15, XL, Neo…).
const FLAG_COL = { yellow: "#ffd400", sc: "#ffd400", blue: "#1e6bff" };

function screenArt(sd, W, H, blinkOn) {
    if (!sd || !sd.on_track) {
        const sz = Math.min(H * 0.22, W / 7);
        return `<rect width="${W}" height="${H}" fill="#08080a"/>`
            + text(W / 2, H / 2 + sz * 0.35, "APEX//RADIO", sz, sd ? CYAN : GREY);
    }
    const f = sd.flag;
    if (f === "chequered") {
        const c = 72;  // 2 × 2 cases par touche : le damier tombe juste sur les touches
        let sq = `<rect width="${W}" height="${H}" fill="#ffffff"/>`;
        for (let i = 0; i < Math.ceil(W / c); i++)
            for (let j = 0; j < Math.ceil(H / c); j++)
                if ((i + j) % 2) sq += `<rect x="${i * c}" y="${j * c}" width="${c}" height="${c}" fill="#000"/>`;
        return sq;
    }
    if (f && FLAG_COL[f]) {
        const bg = blinkOn ? FLAG_COL[f] : "#08080a";
        const label = f === "sc" ? "SC" : "";
        return `<rect width="${W}" height="${H}" fill="${bg}"/>`
            + (label ? text(W / 2, H / 2 + H * 0.25, label, H * 0.7, blinkOn ? "#08080a" : FLAG_COL[f]) : "");
    }
    // le rapport engagé, en très grand
    const g = sd.gear == null ? "" : sd.gear < 0 ? "R" : sd.gear === 0 ? "N" : String(sd.gear);
    // chiffre aussi haut que le Stream Deck (hauteur des capitales ≈ 0,72 × la taille), étiré pour couvrir ~60 % de la largeur
    const size = (H * 0.86) / 0.72;
    const wide = Math.max(1, (W * 0.6) / ((g.length || 1) * 0.6 * size));
    const col = g === "R" ? RED : g === "N" ? AMBER : CYAN;
    return `<rect width="${W}" height="${H}" fill="#08080a"/>`
        + `<text transform="translate(${W / 2} ${H / 2 + (size * 0.72) / 2}) scale(${wide.toFixed(3)} 1)" font-family="${FONT}" font-size="${size.toFixed(1)}" font-weight="bold" fill="${col}" stroke="${WHITE}" stroke-opacity=".25" stroke-width="${(size / 60).toFixed(1)}" text-anchor="middle">${esc(g)}</text>`;
}

export function screenTile(sd, col, row, cols, rows, blinkOn) {
    const W = cols * 144, H = rows * 144;
    return `<svg xmlns="http://www.w3.org/2000/svg" width="144" height="144" viewBox="${col * 144} ${row * 144} 144 144">${screenArt(sd, W, H, blinkOn)}</svg>`;
}
