"""
Trophées Apex : 21 trophées (bronze / argent / or), choisis par Laurent le 24/12 (doc « Trophées Apex et rôles Discord ») ;
le 21e, « Défi de la semaine », ajouté le 25/12 (résultats lus sur le site).

Ils sont calculés avec ce qu'Apex garde déjà sur ce PC, passé compris :
- débriefs (Documents\\Apex Radio\\debriefs) : séances, courses, tours, heures, circuits, voitures, podiums, victoires,
  places gagnées, durée de course, arrêts au stand, jeux, records perso battus ;
- historique des setups (atelier), tours et courses partagés, tuto (decouverte.json) ;
- compteurs tenus à partir de leur arrivée (trophees.json) : questions à l'ingé, courses propres, relais en équipe,
  setups partagés (Discord, équipe, site).
Rien ne quitte le PC, sauf si le joueur relie son compte au site et coche l'envoi des trophées (siteapex).
"""

from __future__ import annotations

import html
import json
import re
import threading
import time

import i18n
from i18n import L
from paths import DATA

DEBRIEFS = DATA / "debriefs"
SETUPS = DATA / "setups_history.json"
SHARED = (DATA / "tours partagés", DATA / "courses partagées")
TUTO = DATA / "decouverte.json"
COUNTERS = DATA / "trophees.json"
IMAGE = DATA / "Trophees Apex Radio.png"  # image à partager (bouton de la page Trophées)
TUTO_END = 20  # dernière étape du tuto (« Tu as fait le tour de ce que je sais faire »)

# (id, icône, seuils) ; un seul seuil = trophée simple (compte pour 1), trois = bronze / argent / or (comptent pour 3)
TROPHIES = [
    ("contact", "📻", (1,)),
    ("tuto", "🎓", (1,)),
    ("course1", "🏁", (1,)),
    ("rouleur", "🔄", (100, 1000, 5000)),
    ("heures", "⏱️", (10, 50, 100)),
    ("habitue", "📅", (10, 50, 100)),
    ("globe", "🌍", (5, 15, 30)),
    ("collection", "🚗", (3, 10, 20)),
    ("podium", "🏅", (1, 10, 50)),
    ("victoire", "🏆", (1, 10, 25)),
    ("remontada", "📈", (3, 8, 15)),
    ("endurance", "🌙", (1, 3, 6)),
    ("box", "🔧", (10, 50, 200)),
    ("atelier", "🛠️", (1, 10, 50)),
    ("partage", "📤", (1, 10, 50)),
    ("chrono", "⚡", (1, 25, 100)),
    ("propre", "✨", (1, 10, 25)),
    ("relais", "🤝", (1, 5, 20)),
    ("bavard", "💬", (10, 100, 500)),
    ("multijeux", "🎮", (2, 3, 5)),
    ("defi", "🗓️", (1, 2, 3)),  # défi de la semaine (site) : 1 = participé, 2 = podium, 3 = victoire
]
MAX = sum(len(t[2]) for t in TROPHIES)  # 57
ROLES = [(3, "Rookie"), (12, "Pilote"), (25, "Pilote confirmé"), (40, "Pro"), (MAX, "Légende")]
SUFFIXES = (" (AC EVO)", " (AMS2)", " (R3E)", " (ACC)", " (rF2)", " (AC1)", " (iRacing)")

_lock = threading.Lock()
_stats_lock = threading.Lock()
_cache: dict = {"sig": None, "stats": None}
_files: dict = {}  # débrief -> (date de modification, taille, résumé) : seul un débrief qui a changé est relu


def _name(tid: str) -> str:
    return {
        "contact": L("Contact radio", "Radio check"),
        "tuto": L("Tuto bouclé", "Tutorial done"),
        "course1": L("Première course", "First race"),
        "rouleur": L("Rouleur", "Lap runner"),
        "heures": L("Heures de vol", "Flight hours"),
        "habitue": L("Habitué", "Regular"),
        "globe": L("Globe-trotter", "Globetrotter"),
        "collection": L("Collectionneur", "Collector"),
        "podium": L("Podium", "Podium"),
        "victoire": L("Victoire", "Winner"),
        "remontada": L("Remontada", "Comeback"),
        "endurance": L("Endurance", "Endurance"),
        "box": L("Box box", "Box box"),
        "atelier": L("Atelier setup", "Setup workshop"),
        "partage": L("Partageur", "Sharer"),
        "chrono": L("Chrono", "Stopwatch"),
        "propre": L("Course propre", "Clean race"),
        "relais": L("Relayeur", "Stint driver"),
        "bavard": L("Bavard", "Chatterbox"),
        "multijeux": L("Multi-jeux", "Multi-game"),
        "defi": L("Défi de la semaine", "Weekly challenge"),
    }[tid]


def _what(tid: str) -> str:
    return {
        "contact": L("Une première séance avec Apex", "A first session with Apex"),
        "tuto": L("Finir le tuto de 5 minutes", "Finish the 5-minute tutorial"),
        "course1": L("Finir une course avec Apex", "Finish a race with Apex"),
        "rouleur": L("Tours bouclés", "Laps completed"),
        "heures": L("Heures au volant", "Hours at the wheel"),
        "habitue": L("Courses terminées", "Races finished"),
        "globe": L("Circuits différents", "Different tracks"),
        "collection": L("Voitures différentes", "Different cars"),
        "podium": L("Podiums en course", "Race podiums"),
        "victoire": L("Victoires", "Wins"),
        "remontada": L("Places gagnées dans une même course", "Places gained in one race"),
        "endurance": L("Durée d'une course, en heures", "Length of one race, in hours"),
        "box": L("Arrêts au stand", "Pit stops"),
        "atelier": L("Setups faits par l'atelier", "Setups made by the workshop"),
        "partage": L("Tours, courses ou setups partagés", "Laps, races or setups shared"),
        "chrono": L("Records perso battus", "Personal bests beaten"),
        "propre": L("Courses sans contact ni tête-à-queue", "Races without contact or spin"),
        "relais": L("Relais en équipe", "Team stints"),
        "bavard": L("Questions posées à l'ingé", "Questions asked to the engineer"),
        "multijeux": L("Jeux différents avec Apex", "Different games with Apex"),
        "defi": L("Participer, finir sur le podium, gagner", "Take part, finish on the podium, win"),
    }[tid]


# ------------------------------------------------------------------ compteurs (à partir de leur arrivée)
def _counters() -> dict:
    try:
        d = json.loads(COUNTERS.read_text(encoding="utf-8"))
        return d if isinstance(d, dict) else {}
    except Exception:
        return {}


def count(key: str, n: int = 1) -> None:
    """+1 à un compteur gardé dans trophees.json (questions, propres, relais, partages, atelier = fichiers APEX d'AC EVO)."""
    with _lock:
        d = _counters()
        d[key] = int(d.get(key) or 0) + n
        d.setdefault("depuis", time.strftime("%Y-%m-%d"))
        try:
            COUNTERS.parent.mkdir(parents=True, exist_ok=True)
            tmp = COUNTERS.with_name(COUNTERS.name + ".tmp")
            tmp.write_text(json.dumps(d, ensure_ascii=False, indent=1), encoding="utf-8")
            tmp.replace(COUNTERS)
        except OSError:
            pass
        _cache["sig"] = None


def set_best(key: str, v: int) -> None:
    """Garde le meilleur niveau atteint (défi de la semaine : 1 participé, 2 podium, 3 victoire) ; ne redescend jamais."""
    with _lock:
        d = _counters()
        if int(d.get(key) or 0) >= v:
            return
        d[key] = int(v)
        d.setdefault("depuis", time.strftime("%Y-%m-%d"))
        try:
            COUNTERS.parent.mkdir(parents=True, exist_ok=True)
            tmp = COUNTERS.with_name(COUNTERS.name + ".tmp")
            tmp.write_text(json.dumps(d, ensure_ascii=False, indent=1), encoding="utf-8")
            tmp.replace(COUNTERS)
        except OSError:
            pass
        _cache["sig"] = None


# ------------------------------------------------------------------ ce qu'Apex a déjà vu
def _game(track: str) -> str:
    for suf in SUFFIXES:
        if track.endswith(suf):
            return suf.strip(" ()")
    return "LMU"


def _car(name: str) -> str:
    """Voiture sans numéro de livrée ni année : « Proton Competition 2026 #9:LM » -> « Proton Competition »."""
    n = re.sub(r"\s+(?:(?:19|20)\d\d\s+)?#.*$", "", str(name or "")).strip()
    return re.sub(r"\s+", " ", n).lower()


def _signature() -> tuple:
    files = list(DEBRIEFS.glob("*.json")) if DEBRIEFS.is_dir() else []
    mt = []
    for p in [SETUPS, TUTO, COUNTERS, *SHARED]:
        try:
            mt.append(p.stat().st_mtime)
        except OSError:
            mt.append(0)
    return (len(files), max((f.stat().st_mtime for f in files), default=0), *mt)


def _summary(f) -> dict | None:
    """Ce qu'un débrief apporte aux trophées (None : séance vide ou course simulée)."""
    d = json.loads(f.read_text(encoding="utf-8"))
    track = str(d.get("track") or "")
    laps = [x for x in (d.get("laps") or []) if isinstance(x, dict)]
    if not track or "démo" in track.lower() or not laps:
        return None

    def ok(t) -> bool:
        return isinstance(t, (int, float)) and t > 0

    start, end = d.get("start_pos"), d.get("end_pos")
    return {
        "track": track,
        "car": _car(d.get("car")),
        "cls": str(d.get("class") or ""),
        "n": len(laps),
        "timed": [float(x["time"]) for x in laps if ok(x.get("time"))],
        "valid": [float(x["time"]) for x in laps if x.get("valid") and ok(x.get("time"))],  # dans l'ordre des tours
        "stops": int(d.get("stops") or 0),
        "race": d.get("session") == "course" and (bool(d.get("posted")) or len(laps) >= 3),  # une course à peine commencée ne compte pas
        "start": start if isinstance(start, int) else None,
        "end": end if isinstance(end, int) else None,
    }


def _summaries(files: list) -> list:
    out, keep = [], {}
    for f in files:
        try:
            stt = f.stat()
            c = _files.get(str(f))
            if c and c[0] == stt.st_mtime_ns and c[1] == stt.st_size:
                sm = c[2]
            else:
                sm = _summary(f)
            keep[str(f)] = (stt.st_mtime_ns, stt.st_size, sm)
        except Exception:
            continue  # illisible (en cours d'écriture ?) : relu la prochaine fois
        if sm is not None:
            out.append((f.name, sm))
    _files.clear()
    _files.update(keep)
    return out


def stats() -> dict:
    """Les chiffres qui donnent les trophées (mis en cache tant que rien ne change sur le disque)."""
    with _stats_lock:
        return _stats()


def _stats() -> dict:
    try:
        sig = _signature()
    except OSError:
        sig = None
    if sig is not None and _cache["sig"] == sig and _cache["stats"] is not None:
        return dict(_cache["stats"])
    st = {
        "seances": 0,
        "courses": 0,
        "tours": 0,
        "secondes": 0.0,
        "podiums": 0,
        "victoires": 0,
        "remontee": 0,
        "duree": 0.0,
        "arrets": 0,
        "records": 0,
        "premiere": None,
    }
    circuits, cars, games, best = set(), set(), set(), {}
    files = sorted(DEBRIEFS.glob("*.json")) if DEBRIEFS.is_dir() else []  # noms « 2026-11-01_09h40_… » : dans l'ordre
    for name, d in _summaries(files):
        track, car = d["track"], d["car"]
        st["seances"] += 1
        if st["premiere"] is None and re.match(r"\d{4}-\d\d-\d\d", name):
            st["premiere"] = name[:10]
        circuits.add(track)
        games.add(_game(track))
        if car:
            cars.add(car)
        st["tours"] += d["n"]
        st["secondes"] += sum(d["timed"])
        st["arrets"] += d["stops"]
        if d["race"]:
            st["courses"] += 1
            end, start = d["end"], d["start"]
            if end is not None and end >= 1:
                st["podiums"] += end <= 3
                st["victoires"] += end == 1
                if start is not None:
                    st["remontee"] = max(st["remontee"], start - end)
            st["duree"] = max(st["duree"], sum(d["timed"]))
        key = (track, d["cls"], car)
        for t in d["valid"]:
            b = best.get(key)
            if b is not None and t < b - 0.0005:
                st["records"] += 1  # record perso battu (le tout premier tour ne bat rien)
            if b is None or t < b:
                best[key] = t
    st["circuits"], st["voitures"], st["jeux"] = len(circuits), len(cars), len(games)
    c = _counters()
    try:
        hist = json.loads(SETUPS.read_text(encoding="utf-8"))
        st["setups"] = sum(
            1
            for v in hist.values()
            if isinstance(v, dict)
            for x in (v.get("versions") or [])
            if isinstance(x, dict) and not x.get("origin")
        )
    except Exception:
        st["setups"] = 0
    st["setups"] += int(c.get("atelier") or 0)  # + fichiers APEX créés sur AC EVO (compteur)
    shared = 0
    for folder in SHARED:
        try:
            shared += sum(1 for p in folder.iterdir() if p.is_file())
        except OSError:
            pass
    st["partages"] = shared + int(c.get("partages") or 0)  # + setups partagés (Discord, équipe, site)
    try:
        st["tuto"] = int(TUTO_END in (json.loads(TUTO.read_text(encoding="utf-8")).get("shown") or []))
    except Exception:
        st["tuto"] = 0
    st["questions"], st["propres"], st["relais"] = (int(c.get(k) or 0) for k in ("questions", "propres", "relais"))
    st["defi"] = int(c.get("defi") or 0)  # meilleur résultat au défi de la semaine (siteapex.defi_results)
    if sig is not None:
        _cache.update(sig=sig, stats=dict(st))
    return st


def _value(tid: str, st: dict) -> float:
    return {
        "contact": st["seances"],
        "tuto": st["tuto"],
        "course1": st["courses"],
        "rouleur": st["tours"],
        "heures": st["secondes"] / 3600,
        "habitue": st["courses"],
        "globe": st["circuits"],
        "collection": st["voitures"],
        "podium": st["podiums"],
        "victoire": st["victoires"],
        "remontada": st["remontee"],
        "endurance": st["duree"] / 3600,
        "box": st["arrets"],
        "atelier": st["setups"],
        "partage": st["partages"],
        "chrono": st["records"],
        "propre": st["propres"],
        "relais": st["relais"],
        "bavard": st["questions"],
        "multijeux": st["jeux"],
        "defi": st.get("defi", 0),
    }[tid]


def compute(st: dict | None = None) -> dict:
    """Tous les trophées : niveau atteint (0 à 3, ou 0 / 1), valeur, prochain seuil ; total sur 57, rôles Discord."""
    st = stats() if st is None else st
    items, total = [], 0
    for tid, icon, levels in TROPHIES:
        v = _value(tid, st)
        lvl = sum(1 for x in levels if v >= x)
        total += lvl
        nxt = next((x for x in levels if v < x), None)
        items.append({"id": tid, "icon": icon, "levels": list(levels), "level": lvl, "value": v, "next": nxt})
    role = next((name for n, name in reversed(ROLES) if total >= n), None)
    nxt_role = next(((n, name) for n, name in ROLES if total < n), None)
    return {
        "items": items,
        "total": total,
        "max": MAX,
        "role": role,
        "next_role": nxt_role,
        "vainqueur": st["victoires"] >= 1,
        "marathonien": st["secondes"] / 3600 >= 100,
        "chiffres": {  # ce que Discord compare aux seuils des rôles (5 au plus)
            "trophees": total,
            "heures": int(st["secondes"] // 3600),
            "victoires": st["victoires"],
            "relais": st["relais"],
            "depuis": st["premiere"],
        },
    }


# ------------------------------------------------------------------ image à partager
def save_image(data_url: str):
    """Enregistre l'image des trophées faite par la page (PNG en base64). None si ce n'est pas un vrai PNG."""
    import base64

    head = "data:image/png;base64,"
    if not isinstance(data_url, str) or not data_url.startswith(head) or len(data_url) > 12_000_000:
        return None
    try:
        raw = base64.b64decode(data_url[len(head) :], validate=True)
    except Exception:
        return None
    if not raw.startswith(b"\x89PNG\r\n\x1a\n"):
        return None
    IMAGE.parent.mkdir(parents=True, exist_ok=True)
    IMAGE.write_bytes(raw)
    return IMAGE


def _share_data(r: dict) -> dict:
    """Ce que la page dessine sur l'image : total, rôle, médailles, les 21 trophées."""
    import phrases

    name = phrases.DRIVER
    medals = {"or": 0, "argent": 0, "bronze": 0, "seuls": 0}
    for it in r["items"]:
        if len(it["levels"]) == 1:
            medals["seuls"] += it["level"]
        elif it["level"]:
            medals[("bronze", "argent", "or")[it["level"] - 1]] += 1
    nxt = r["next_role"]
    extra = [
        t
        for t, ok in (
            ("🏆 " + L("Vainqueur", "Winner"), r["vainqueur"]),
            ("🌙 " + L("Marathonien (100 h)", "Marathon runner (100 h)"), r["marathonien"]),
        )
        if ok
    ]
    return {
        "total": r["total"],
        "max": r["max"],
        "role": r["role"] or L("pas encore de rôle", "no role yet"),
        "next": L(f"prochain : {nxt[1]} à {nxt[0]} trophées", f"next: {nxt[1]} at {nxt[0]} trophies") if nxt else "",
        "medals": medals,
        "extra": extra,
        "items": [{"icon": it["icon"], "level": it["level"], "n": len(it["levels"])} for it in r["items"]],
        "date": time.strftime("%d/%m/%Y"),
        "t": {
            "title": L(f"Trophées de {name}", f"{name}'s trophies") if name else L("Mes trophées", "My trophies"),
            "busy": L("Je prépare l'image…", "Preparing the image…"),
            "done": L(
                "Image prête et copiée : colle-la dans Discord avec Ctrl+V.", "Image ready and copied: paste it in Discord with Ctrl+V."
            ),
            "file": L("Image prête : l'Explorateur te montre le fichier.", "Image ready: Explorer shows you the file."),
            "fail": L("Impossible de faire l'image.", "Couldn't make the image."),
        },
    }


_SHARE_JS = r"""<script>
(() => {
const D = TRO_DATA;
const btn = document.getElementById("troshare"), msg = document.getElementById("troshmsg"), img = document.getElementById("troimg");
function logo(g, x, y, s) {
  g.save(); g.translate(x, y); g.scale(s / 100, s / 100);
  const gA = g.createLinearGradient(10, 15, 95, 90); gA.addColorStop(0, "#00E5FF"); gA.addColorStop(.5, "#5FB8FF"); gA.addColorStop(1, "#FF2E88");
  const gB = g.createLinearGradient(0, 0, 100, 100); gB.addColorStop(0, "#00E5FF"); gB.addColorStop(1, "#FF2E88");
  g.fillStyle = "#0B1118"; g.beginPath(); g.roundRect(0, 0, 100, 100, 22); g.fill();
  g.strokeStyle = gB; g.lineWidth = 3.5; g.beginPath(); g.roundRect(2.5, 2.5, 95, 95, 19.5); g.stroke();
  g.fillStyle = gA; g.fill(new Path2D("M10 84 L42 22 Q50 8 58 22 L90 84 H71 L50 42 L29 84 Z"));
  g.fillStyle = "#0B1118"; g.fill(new Path2D("M5 83 C 28 63, 58 52, 93 45.5 L93 53.5 C 62 59, 34 70, 11 90 Z"));
  g.fillStyle = gA; g.fill(new Path2D("M7 82 C 30 63, 60 52, 92 47.5 C 64 56, 38 67, 14 86 Z"));
  g.restore();
}
async function draw() {
  try { await Promise.all(["900 34px Orbitron", "700 120px 'JetBrains Mono'", "600 22px Inter"].map(f => document.fonts.load(f))); } catch (e) {}
  const W = 1200, H = 630, c = document.createElement("canvas"); c.width = W; c.height = H;
  const g = c.getContext("2d");
  g.fillStyle = "#06070B"; g.fillRect(0, 0, W, H);
  g.save(); g.globalAlpha = .035; g.strokeStyle = "#ffffff"; g.lineWidth = 7;
  for (let x = -H; x < W; x += 26) { g.beginPath(); g.moveTo(x, H); g.lineTo(x + H, 0); g.stroke(); }
  g.restore();
  const glow = g.createRadialGradient(980, 120, 10, 980, 120, 560); glow.addColorStop(0, "rgba(255,46,136,.20)"); glow.addColorStop(1, "rgba(255,46,136,0)");
  g.fillStyle = glow; g.fillRect(0, 0, W, H);
  logo(g, 64, 50, 80);
  g.textBaseline = "alphabetic"; g.font = "900 34px Orbitron, sans-serif"; g.fillStyle = "#F4F7FB"; g.fillText("APEX", 164, 104);
  g.fillStyle = "#00E5FF"; g.fillText("//RADIO", 164 + g.measureText("APEX").width, 104);
  g.font = "600 22px Inter, sans-serif"; g.fillStyle = "#9AA6B8"; g.fillText(D.t.title.toUpperCase(), 64, 196);
  g.font = "700 120px 'JetBrains Mono', monospace"; g.fillStyle = "#F4F7FB"; g.fillText(String(D.total), 58, 318);
  const w = g.measureText(String(D.total)).width;
  g.font = "700 46px 'JetBrains Mono', monospace"; g.fillStyle = "#9AA6B8"; g.fillText(" / " + D.max, 58 + w, 318);
  const gr = g.createLinearGradient(64, 0, 560, 0); gr.addColorStop(0, "#00E5FF"); gr.addColorStop(.5, "#9D6BFF"); gr.addColorStop(1, "#FF2E88");
  g.font = "900 32px Orbitron, sans-serif"; g.fillStyle = gr; g.fillText(D.role.toUpperCase(), 64, 382);
  if (D.next) { g.font = "600 18px Inter, sans-serif"; g.fillStyle = "#9AA6B8"; g.fillText(D.next, 64, 416); }
  const m = D.medals; g.font = "600 28px Inter, sans-serif"; g.fillStyle = "#F4F7FB";
  g.fillText(`🥇 ${m.or}    🥈 ${m.argent}    🥉 ${m.bronze}    ✅ ${m.seuls}`, 64, 492);
  if (D.extra.length) { g.font = "600 21px Inter, sans-serif"; g.fillStyle = "#FFD23F"; g.fillText(D.extra.join("   ·   "), 64, 544); }
  g.font = "600 16px Inter, sans-serif"; g.fillStyle = "#6F7B8E"; g.fillText("apex-radio.lolotuner.workers.dev  ·  " + D.date, 64, 600);
  // 20 trophées : 5 par ligne ; plus (défi de la semaine, 25/12) : 6 par ligne, un peu plus petits
  const big = D.items.length <= 20, nc = big ? 5 : 6, x0 = 612, y0 = 150, cs = big ? 100 : 88, gap = big ? 12 : 8;
  D.items.forEach((it, i) => {
    const x = x0 + (i % nc) * (cs + gap), y = y0 + Math.floor(i / nc) * (cs + gap), got = it.level > 0;
    g.fillStyle = got ? "rgba(255,210,63,.07)" : "#0B0F16"; g.beginPath(); g.roundRect(x, y, cs, cs, 16); g.fill();
    g.strokeStyle = got ? "rgba(255,210,63,.65)" : "#1A2330"; g.lineWidth = 2; g.beginPath(); g.roundRect(x, y, cs, cs, 16); g.stroke();
    // (une émoji en couleur prend l'opacité du pinceau : pinceau opaque, puis un voile sur les trophées pas encore obtenus)
    g.save(); g.fillStyle = "#ffffff"; g.font = "46px 'Segoe UI Emoji', 'Noto Color Emoji', sans-serif"; g.textAlign = "center"; g.textBaseline = "middle";
    g.fillText(it.icon, x + cs / 2, y + cs / 2 + 4);
    if (got) {
      g.font = "22px 'Segoe UI Emoji', 'Noto Color Emoji', sans-serif";
      g.fillText(it.n === 1 ? "✅" : ["🥉", "🥈", "🥇"][it.level - 1], x + cs - 16, y + 17);
    } else {
      g.fillStyle = "rgba(11,15,22,.78)"; g.beginPath(); g.roundRect(x + 1, y + 1, cs - 2, cs - 2, 15); g.fill();
    }
    g.restore();
  });
  const bar = g.createLinearGradient(0, 0, W, 0); bar.addColorStop(0, "#00E5FF"); bar.addColorStop(.5, "#9D6BFF"); bar.addColorStop(1, "#FF2E88");
  g.fillStyle = bar; g.fillRect(0, H - 8, W, 8); g.fillStyle = "#FFD43B"; g.fillRect(64, H - 8, 72, 8);
  return c.toDataURL("image/png");
}
btn.onclick = async () => {
  btn.disabled = true; msg.textContent = D.t.busy;
  try {
    const url = await draw();
    img.src = url; img.hidden = false;
    const r = await (await fetch("/api/share/trophees", { method: "POST", body: JSON.stringify({ png: url }) })).json();
    msg.textContent = !r.ok ? D.t.fail : r.clip ? D.t.done : D.t.file;
  } catch (e) { msg.textContent = D.t.fail; }
  btn.disabled = false;
};
})();
</script>"""


# ------------------------------------------------------------------ page « Trophées »
def _num(v: float, tid: str) -> str:
    if tid in {"heures", "endurance"}:  # (un ensemble : un tuple de 2 textes passerait pour une traduction)
        if float(v).is_integer():
            return f"{int(v)} h"  # les seuils : « 10 h », « 3 h »
        if tid == "endurance":
            h, m = divmod(int(round(v * 60)), 60)
            return f"{h} h {m:02d}" if h else f"{m} min"
        return i18n.dec(f"{v:.1f}") + " h"
    return f"{int(v):,}".replace(",", "," if i18n.LANG == "en" else "\u202f")


def page() -> str:
    from debrief import _page

    r = compute()
    medal = {1: "🥉", 2: "🥈", 3: "🥇"}
    cards = []
    for it in r["items"]:
        tid, lv, levels = it["id"], it["level"], it["levels"]
        single = len(levels) == 1
        badge = ("✅" if lv else "⬜") if single else (medal.get(lv) or "⬜")
        if single:
            prog = L("Obtenu", "Unlocked") if lv else L("Pas encore", "Not yet")
            pct = 100 if lv else 0
        else:
            goal = it["next"] or levels[-1]
            prog = (
                f"{_num(it['value'], tid)} / {_num(goal, tid)}"
                if it["next"]
                else f"{_num(it['value'], tid)} · " + L("tout débloqué", "all unlocked")
            )
            low = levels[lv - 1] if lv else 0
            pct = 100 if not it["next"] else max(0, min(100, round(100 * (it["value"] - low) / max(1e-9, goal - low))))
        steps = "" if single else " · ".join(f"{medal[i + 1]} {_num(x, tid)}" for i, x in enumerate(levels))
        cards.append(
            f'<div class="tro{" got" if lv else ""}"><div class="ic">{it["icon"]}</div><div class="bd">{badge}</div>'
            f'<div class="nm">{html.escape(_name(tid))}</div><div class="muted">{html.escape(_what(tid))}</div>'
            f'<div class="bar"><span style="width:{pct}%"></span></div><div class="pg mono">{html.escape(prog)}</div>'
            + (f'<div class="muted st">{steps}</div>' if steps else "")
            + "</div>"
        )
    role = r["role"] or L("pas encore de rôle", "no role yet")
    nxt = r["next_role"]
    extra = [
        ("🏆 " + L("Vainqueur", "Winner"), r["vainqueur"]),
        ("🌙 " + L("Marathonien (100 h)", "Marathon runner (100 h)"), r["marathonien"]),
    ]
    head = (
        f'<div class="tiles"><div class="tile"><div class="lab">{L("Trophées", "Trophies")}</div>'
        f'<div class="val">{r["total"]} / {r["max"]}</div></div>'
        f'<div class="tile"><div class="lab">{L("Rôle Discord", "Discord role")}</div><div class="val" style="font-size:20px">{html.escape(role)}</div>'
        + (f'<div class="sub">{L(f"prochain : {nxt[1]} à {nxt[0]} trophées", f"next: {nxt[1]} at {nxt[0]} trophies")}</div>' if nxt else "")
        + "</div>"
        + "".join(
            f'<div class="tile"><div class="lab">{L("Rôle à part", "Extra role")}</div><div class="val" style="font-size:18px">{html.escape(t)}</div>'
            f'<div class="sub">{L("obtenu", "unlocked") if ok else L("pas encore", "not yet")}</div></div>'
            for t, ok in extra
        )
        + "</div>"
    )
    css = """<style>.trogrid{display:grid;grid-template-columns:repeat(auto-fill,minmax(230px,1fr));gap:12px;margin-top:14px}
.tro{position:relative;background:var(--panel);border:1px solid var(--line);border-radius:12px;padding:14px;opacity:.65}
.tro.got{opacity:1;border-color:rgba(255,210,63,.55);box-shadow:0 0 12px rgba(255,210,63,.15)}
.tro .ic{font-size:30px}.tro .bd{position:absolute;top:12px;right:14px;font-size:22px}.tro .nm{font-weight:700;font-size:17px;margin-top:4px}
.bar{height:6px;border-radius:99px;background:var(--line);margin:10px 0 6px;overflow:hidden}.bar span{display:block;height:100%;background:linear-gradient(90deg,#FFD23F,#FF2E88)}
.pg{font-size:13px}.st{font-size:12px;margin-top:4px}</style>"""
    body = (
        css
        + f"<h1>🏆 {L('TROPHÉES', 'TROPHIES')}</h1>"
        + f'<p class="muted">{L("Comptés avec ce qu’Apex garde sur ce PC, passé compris. Chaque niveau (bronze, argent, or) compte pour un trophée.", "Counted from what Apex keeps on this PC, past included. Each level (bronze, silver, gold) counts as one trophy.")}</p>'
        + head
        + f'<div style="margin:14px 0 4px;display:flex;align-items:center;gap:12px;flex-wrap:wrap"><button id="troshare">{L("📤 Image à partager", "📤 Image to share")}</button>'
        + f'<span id="troshmsg" class="muted">{L("Une image de tes trophées, à coller sur Discord.", "An image of your trophies, to paste on Discord.")}</span></div>'
        + '<img id="troimg" hidden alt="" style="max-width:600px;width:100%;border-radius:12px;border:1px solid var(--line);margin-top:8px">'
        + f'<div class="trogrid">{"".join(cards)}</div>'
        + _SHARE_JS.replace("TRO_DATA", json.dumps(_share_data(r), ensure_ascii=False).replace("</", "<\\/"))
    )
    return _page(L("Trophées · Apex Radio", "Trophies · Apex Radio"), body)
