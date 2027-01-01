// Réglages d'une touche (fenêtre sous la touche dans le logiciel Stream Deck).
let ws = null, ctx = "", settings = {};
const fr = () => (navigator.language || "fr").startsWith("fr") ? true : false;
// version turque : le logiciel Stream Deck n'existe pas en turc, on suit la langue de Windows
const TR = {
    "Key label": "Tuş yazısı",
    "Question": "Soru",
    "Write the question as you would say it on the radio.": "Soruyu telsizde söyleyeceğin gibi yaz.",
    "e.g. Tyres": "ör. Lastikler",
    "e.g. how are my tyres": "ör. lastiklerim nasıl",
    "ABS +": "ABS +",
    "ABS −": "ABS −",
    "Apex presses the key you set in LMU (Controls → keyboard). The key shows the car's real state.": "Apex, LMU'da ayarladığın tuşa basar (Kontroller → klavye). Tuş aracın gerçek durumunu gösterir.",
    "Brake bias forward": "Fren dengesi öne",
    "Brake bias rearward": "Fren dengesi arkaya",
    "Command": "Komut",
    "Engine map +": "Motor haritası +",
    "Engine map −": "Motor haritası −",
    "Flash lights": "Selektör",
    "Headlights": "Farlar",
    "Ignition": "Kontak",
    "Neutral": "Boş vites",
    "Pit limiter": "Pit limitörü",
    "Pit request": "Pit isteği",
    "Regen +": "Rejen +",
    "Regen −": "Rejen −",
    "Starter": "Marş",
    "TC +": "TC +",
    "TC Cut +": "TC Cut +",
    "TC Cut −": "TC Cut −",
    "TC Slip +": "TC Slip +",
    "TC Slip −": "TC Slip −",
    "TC −": "TC −",
    "Wipers": "Silecekler",
    "Apex opens the LMU chat, types the message and sends it.": "Apex LMU sohbetini açar, mesajı yazar ve gönderir.",
    "Message": "Mesaj",
    "e.g. SORRY": "ör. PARDON",
    "e.g. Sorry!": "ör. Pardon!",
    "Best lap": "En iyi tur",
    "Fuel (and laps left)": "Yakıt (ve kalan tur)",
    "Gap to car ahead": "Öndeki araçla fark",
    "Gap to car behind": "Arkadaki araçla fark",
    "Laps until box": "Pite kalan tur",
    "Last lap": "Son tur",
    "Position": "Sıra",
    "Press the key: the engineer tells you on the radio.": "Tuşa bas: mühendis telsizden söyler.",
    "Show": "Göster"
};
const pick = (f, e) => (window.LANG_FR ? f : window.LANG_TR ? TR[e] || e : e);
function tr(el) {
    // textes en français, en anglais (ou en turc) selon la langue du logiciel Stream Deck
    document.querySelectorAll("[data-fr]").forEach((e) => { e.textContent = pick(e.dataset.fr, e.dataset.en); });
    document.querySelectorAll("[data-ph-fr]").forEach((e) => { e.placeholder = pick(e.dataset.phFr, e.dataset.phEn); });
}
function save() {
    if (ws && ws.readyState === 1) ws.send(JSON.stringify({ event: "setSettings", context: ctx, payload: settings }));
}
// appelée par le logiciel Stream Deck à l'ouverture des réglages
window.connectElgatoStreamDeckSocket = function (port, uuid, registerEvent, info, actionInfo) {
    ctx = uuid;
    try { window.LANG_FR = (JSON.parse(info).application.language || "fr").startsWith("fr"); } catch { window.LANG_FR = true; }
    window.LANG_TR = !window.LANG_FR && (navigator.language || "").toLowerCase().startsWith("tr");
    try { settings = JSON.parse(actionInfo).payload.settings || {}; } catch { settings = {}; }
    ws = new WebSocket("ws://127.0.0.1:" + port);
    ws.onopen = () => ws.send(JSON.stringify({ event: registerEvent, uuid }));
    tr();
    document.querySelectorAll("[data-key]").forEach((el) => {
        const k = el.dataset.key;
        if (settings[k] != null) el.value = settings[k];
        el.addEventListener(el.tagName === "SELECT" ? "change" : "input", () => { settings[k] = el.value; save(); });
    });
};
