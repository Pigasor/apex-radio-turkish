"""
Site Apex Radio : classement des chronos et partage de setups (https://apex-radio.lolotuner.workers.dev).

- Relier : Apex tire au sort un secret (« etat »), ouvre la page /relier-apex du site dans le navigateur, le joueur
  dit oui (connecté avec Discord), puis Apex vient chercher son jeton avec le même secret (POST /api/apex/attente,
  toutes les 2,5 s, 10 minutes au plus). Le jeton reste sur ce PC, dans %LOCALAPPDATA%\\Apex Radio\\site.json
  (pas dans Documents, souvent synchronisé avec OneDrive). On le retire d'ici (Délier) ou depuis le site (Mon compte).
- Chronos : seulement si le joueur coche « Envoyer mes records perso » (⚙️ Réglages). Ses records valides sur le sec
  (records.json, voir laptimes.py) ; le site ne garde que le meilleur par circuit et catégorie.
- Setups : le fichier de l'atelier, seulement quand le joueur clique sur le bouton.
- Trophées : seulement si le joueur coche « Envoyer mes trophées » : le niveau de chaque trophée et 4 chiffres (heures,
  victoires, relais, première séance), pour son compte, le classement et ses rôles Discord liés. Décoché : retirés du site.
- Défi de la semaine : voir defi.py (même case que les chronos pour envoyer ses tours).
- Tout passe par des fils à part : jamais d'attente pendant la course, et rien n'est dit à la radio.
"""

from __future__ import annotations

import json
import re
import secrets
import threading
import time
import urllib.error
import urllib.request

import net
from datetime import datetime
from pathlib import Path
from urllib.parse import quote

from paths import DATA, LOCAL

SITE = "https://apex-radio.lolotuner.workers.dev"
FILE = LOCAL / "site.json"
RECORDS = DATA / "records.json"
CFG: dict = {}  # config de l'appli (radio.cfg), branchée par app.py ; CFG["site_tours"] / ["site_trophees"] : ce qui part
LINK_MINUTES = 10
POLL = 2.5
PAUSE = 0.3  # entre deux chronos envoyés : on ne bombarde pas le site
MAX_PAR_ENVOI = 300

# jeu d'Apex (fin du nom du circuit, voir debrief.game_of) -> jeu du site
SUFFIXES = {
    " (AC EVO)": "acevo",
    " (AMS2)": "ams2",
    " (R3E)": "r3e",
    " (ACC)": "acc",
    " (rF2)": "rf2",
    " (AC1)": "ac",
    " (iRacing)": "iracing",
}
NO_CLASS = {"", "inconnue", "ac evo", "ac1", "ams2", "iracing"}  # catégories mises par défaut quand le jeu n'en donne pas
DEMO = "Circuit de démo"  # course simulée (just demo) : jamais envoyée
JETON_RX = re.compile(r"^[A-Za-z0-9_-]{20,100}$")

_lock = threading.RLock()
_wake = threading.Event()
_worker: threading.Thread | None = None
_state = {"waiting": False, "error": "", "sent": 0}
_link = {"gen": 0, "url": ""}  # liaison en cours : numéro (une attente annulée s'arrête d'elle-même) et page ouverte
_ver: str | None = None
_cache: dict | None = None  # contenu de site.json (lu une fois : le tableau de bord demande l'état plusieurs fois par seconde)


# ------------------------------------------------------------------ fichier local
def _load() -> dict:
    global _cache
    with _lock:
        if _cache is None:
            try:
                d = json.loads(FILE.read_text(encoding="utf-8"))
                _cache = d if isinstance(d, dict) else {}
            except Exception:
                _cache = {}
        return dict(_cache)


def _save(d: dict) -> None:
    global _cache
    with _lock:
        _cache = dict(d)
        try:
            FILE.parent.mkdir(parents=True, exist_ok=True)
            tmp = FILE.with_name(FILE.name + ".tmp")
            tmp.write_text(json.dumps(d, ensure_ascii=False, indent=1), encoding="utf-8")
            tmp.replace(FILE)
        except OSError:
            _state["error"] = "fichier"  # gardé pour cette séance seulement


def _forget(why: str = "") -> None:
    """Le site ne reconnaît plus le jeton (délié depuis Mon compte) : on l'oublie ici aussi."""
    with _lock:
        _save({})
    _state["error"] = why


def linked() -> bool:
    return bool(JETON_RX.match(str(_load().get("jeton") or "")))


def ui() -> dict:
    d = _load()
    return {
        "linked": bool(JETON_RX.match(str(d.get("jeton") or ""))),
        "pseudo": str(d.get("pseudo") or ""),
        "laps": bool(CFG.get("site_tours")),
        "trophies": bool(CFG.get("site_trophees")),
        "tro": d.get("trophees") if isinstance(d.get("trophees"), dict) else None,  # dernier envoi : total, rôle, Discord
        "waiting": _state["waiting"],
        "error": _state["error"],
        "sent": _state["sent"],
        "url": SITE,
        "defi": _defi_ui(),
        "soutiens": _state.get("soutiens") or [],
    }


def _max() -> int:
    import trophees

    return trophees.MAX


def _defi_ui():
    try:
        import defi

        return defi.ui()
    except Exception:
        return None


# ------------------------------------------------------------------ réseau
def _version() -> str:
    global _ver
    if _ver is None:
        try:
            from updates import current

            _ver = current()
        except Exception:
            _ver = ""
    return _ver


def _call(method: str, path: str, body: dict | None = None, token: str | None = None, timeout: float = 10) -> tuple[int, dict]:
    """Appel au site : (code HTTP, réponse JSON). Code 0 si le site ne répond pas (pas de réseau, délai dépassé)."""
    data = json.dumps(body, ensure_ascii=False).encode("utf-8") if body is not None else None
    headers = {"User-Agent": "ApexRadio/" + (_version() or "?"), "Accept": "application/json"}
    if data is not None:
        headers["Content-Type"] = "application/json"
    if token:
        headers["Authorization"] = "Bearer " + token
    req = urllib.request.Request(SITE + path, data=data, method=method, headers=headers)
    try:
        with net.urlopen(req, timeout=timeout) as r:
            return r.status, _json(r.read())
    except urllib.error.HTTPError as e:
        try:
            return e.code, _json(e.read())
        except Exception:
            return e.code, {}
    except Exception:
        return 0, {}


def _json(raw: bytes) -> dict:
    try:
        d = json.loads(raw.decode("utf-8"))
        return d if isinstance(d, dict) else {}
    except Exception:
        return {}


# ------------------------------------------------------------------ relier / délier
def _open(url: str) -> None:
    import webbrowser

    webbrowser.open(url)


def start_link(open_page=None) -> bool:
    """Ouvre la page du site qui relie ce PC au compte du joueur, puis attend sa réponse en arrière-plan.
    Déjà en attente : la même page est rouverte (le joueur l'a peut-être fermée)."""
    with _lock:
        again = _state["waiting"] and _link["url"]
        if not again:
            _link["gen"] += 1
            _link["url"] = f"{SITE}/relier-apex?etat={secrets.token_urlsafe(24)}"
            _state.update(waiting=True, error="")
        gen, url = _link["gen"], _link["url"]
    try:
        (open_page or _open)(url)
    except Exception:
        _stop(gen, "navigateur")
        return False
    if not again:
        threading.Thread(target=_wait_link, args=(url.split("etat=", 1)[1], gen), daemon=True, name="site-relier").start()
    return True


def _stop(gen: int, error: str = "") -> None:
    """Fin de l'attente `gen` (si c'est toujours la liaison en cours)."""
    with _lock:
        if _link["gen"] == gen:
            _link["gen"] += 1
            _link["url"] = ""
            _state.update(waiting=False, error=error)


def cancel_link() -> None:
    _stop(_link["gen"])


def _wait_link(etat: str, gen: int) -> None:
    end = time.monotonic() + LINK_MINUTES * 60
    while time.monotonic() < end and _link["gen"] == gen:
        code, res = _call("POST", "/api/apex/attente", {"etat": etat})
        jeton = str(res.get("jeton") or "")
        if code == 200 and res.get("pret") and JETON_RX.match(jeton):
            with _lock:
                _save({"jeton": jeton, "pseudo": str(res.get("pseudo") or "")[:40], "relie_le": int(time.time()), "envoyes": {}})
                _state["sent"] = 0
            _stop(gen)
            print(f"  Site Apex : relié au compte {res.get('pseudo') or '?'}.")
            kick()
            return
        if code == 400:
            _stop(gen, "lien")
            return
        time.sleep(POLL)
    _stop(gen, "delai")


def unlink() -> None:
    """Délier : le jeton est oublié tout de suite ici, et retiré du site en arrière-plan."""
    with _lock:
        tok = str(_load().get("jeton") or "")
        _save({})
        _state["sent"] = 0
    cancel_link()
    _state["error"] = ""
    if JETON_RX.match(tok):
        threading.Thread(target=_call, args=("POST", "/api/apex/delier", {}, tok), daemon=True, name="site-delier").start()


def set_laps(on: bool) -> None:
    """Case « Envoyer mes records perso » : cochée, Apex (r)envoie tous les records (le site garde les meilleurs)."""
    from radio import save_config

    on = bool(on)
    if on and not CFG.get("site_tours"):
        with _lock:
            d = _load()
            if d:
                d["envoyes"] = {}
                _save(d)
    CFG["site_tours"] = on
    save_config(CFG)
    if on:
        kick()


def set_trophies(on: bool) -> None:
    """Case « Envoyer mes trophées » : cochée, Apex les envoie ; décochée, il demande au site de les retirer."""
    from radio import save_config

    on, was = bool(on), bool(CFG.get("site_trophees"))
    CFG["site_trophees"] = on
    save_config(CFG)
    with _lock:
        d = _load()
        tok = str(d.get("jeton") or "")
        if "trophees_sig" in d or "trophees" in d:
            d.pop("trophees_sig", None)
            d.pop("trophees", None)
            _save(d)
    if on:
        kick()
    elif was and JETON_RX.match(tok):
        threading.Thread(target=_call, args=("POST", "/api/apex/trophees/effacer", {}, tok), daemon=True, name="site-trophees").start()


# ------------------------------------------------------------------ trophées
def trophies_body() -> dict:
    """Ce qui part au site : le niveau de chaque trophée et les chiffres des rôles Discord (trophees.py)."""
    import trophees

    r = trophees.compute()
    c = r["chiffres"]
    body = {
        "niveaux": {it["id"]: int(it["level"]) for it in r["items"]},
        "chiffres": {
            "heures": int(c["heures"]),
            "victoires": int(c["victoires"]),
            "relais": int(c["relais"]),
            "depuis": c.get("depuis") or None,
        },
    }
    v = _version()
    if v:
        body["version"] = v[:20]
    return body


def send_trophies() -> str:
    """Envoie les trophées s'ils ont changé depuis le dernier envoi : « off », « pareil », « ok », « refuse », « delie », « erreur »."""
    with _lock:
        d = _load()
    tok = str(d.get("jeton") or "")
    if not JETON_RX.match(tok) or not CFG.get("site_trophees"):
        return "off"
    body = trophies_body()
    sig = json.dumps({"niveaux": body["niveaux"], "chiffres": body["chiffres"]}, sort_keys=True)  # sans la version
    if d.get("trophees_sig") == sig:
        return "pareil"
    code, res = _call("POST", "/api/apex/trophees", body, tok)
    if code == 401:
        _forget("delie")
        return "delie"
    if code not in (200, 400):
        _state["error"] = "reseau" if code == 0 else f"site {code}"
        return "erreur"  # on réessaiera plus tard
    with _lock:
        cur = _load()
        if cur.get("jeton") == tok and CFG.get("site_trophees"):  # pas délié ni décoché entre-temps
            cur["trophees_sig"] = sig  # 400 : refusés par le site, inutile de renvoyer les mêmes
            if code == 200:
                cur["trophees"] = {
                    "total": int(res.get("total") or 0),
                    "role": str(res.get("role") or "")[:40],
                    "discord": str(res.get("discord") or "")[:20],
                }
            _save(cur)
    if code == 200:
        print(f"  Site Apex : trophées envoyés ({res.get('total')} / {_max()}, rôles Discord : {res.get('discord')}).")
        return "ok"
    return "refuse"


# ------------------------------------------------------------------ chronos
def _game(track: str) -> tuple[str, str]:
    """(jeu du site, nom du circuit sans le jeu) : « Monza (AC EVO) » -> ("acevo", "Monza")."""
    for suf, game in SUFFIXES.items():
        if track.endswith(suf):
            return game, track[: -len(suf)].strip()
    return "lmu", track.strip()


def clean_car(name: str) -> str:
    """Nom de voiture sans numéro de livrée : « Proton Competition 2026 #9:LM » -> « Proton Competition »."""
    n = re.sub(r"^#\S*\s+", "", str(name or ""))  # « #7 Toyota » -> « Toyota »
    n = re.sub(r"\s+(?:(?:19|20)\d\d\s+)?#.*$", "", n).replace(" | ", " ")
    return re.sub(r"\s+", " ", n).strip()[:80]


def _sectors(sec, lap: float) -> list[int] | None:
    """Secteurs en millisecondes, seulement s'ils tiennent debout (AMS2 donne parfois un 1er secteur de 0,1 s)."""
    if not isinstance(sec, list) or not 2 <= len(sec) <= 3:
        return None
    try:
        vals = [float(x) for x in sec]
    except (TypeError, ValueError):
        return None
    if any(v < 1.0 for v in vals) or abs(sum(vals) - lap) > 0.5:
        return None
    return [round(v * 1000) for v in vals]


def _when(date: str) -> int | None:
    try:
        return int(datetime.strptime(str(date), "%d/%m/%Y").replace(hour=12).timestamp() * 1000)
    except (TypeError, ValueError, OverflowError, OSError):
        return None


def entry(key: str, rec: dict) -> dict | None:
    """Un record de records.json -> le chrono envoyé au site (None : pas envoyé, comme un tour sous la pluie)."""
    parts = [p.strip() for p in str(key).split(" | ")]
    if len(parts) < 2 or parts[-1] == "pluie" or not isinstance(rec, dict):
        return None
    track, cls, model = parts[0], parts[1], (parts[2] if len(parts) > 2 else "")
    if not track or track.startswith(DEMO):
        return None
    try:
        lap = float(rec.get("lap"))
    except (TypeError, ValueError):
        return None
    ms = round(lap * 1000)
    if not 20000 <= ms <= 3600000:
        return None
    jeu, circuit = _game(track)
    car = str(rec.get("car") or "")
    voiture = clean_car(model or car or cls)
    if not model and jeu == "lmu" and cls.upper().startswith("LMP2"):
        voiture = "Oreca 07"  # la seule LMP2 de LMU (les anciens records ne gardaient que le nom de l'équipe)
    classe = "" if cls.lower() in NO_CLASS or cls in (model, car) else cls[:40]
    if not circuit or not voiture:
        return None
    body = {"jeu": jeu, "circuit": circuit[:80], "voiture": voiture, "classe": classe, "temps_ms": ms}
    sec = _sectors(rec.get("sectors"), lap)
    if sec:
        body["secteurs"] = sec
    quand = _when(rec.get("date"))
    if quand:
        body["quand"] = quand
    v = _version()
    if v:
        body["version"] = v[:20]
    return body


def sync(records: dict | None = None) -> int:
    """Envoie les records pas encore envoyés (ou battus depuis). Renvoie le nombre de chronos acceptés."""
    with _lock:
        d = _load()
    tok = str(d.get("jeton") or "")
    if not JETON_RX.match(tok) or not CFG.get("site_tours"):
        return 0
    if records is None:
        try:
            records = json.loads(RECORDS.read_text(encoding="utf-8"))
        except Exception:
            return 0  # pas de records, ou fichier en cours d'écriture : ce sera pour la prochaine fois
    sent = dict(d.get("envoyes") or {})
    todo = []
    for k, r in (records or {}).items():
        body = entry(k, r)
        if body and body["temps_ms"] < int(sent.get(k) or 10**9):
            todo.append((k, body))
    n = 0
    for i, (k, body) in enumerate(todo[:MAX_PAR_ENVOI]):
        if i:
            time.sleep(PAUSE)
        code, res = _call("POST", "/api/tours", body, tok)
        if code == 401:
            _forget("delie")
            return n
        if code == 200 and res.get("ok"):
            sent[k] = body["temps_ms"]
            n += 1
        elif code == 400:
            sent[k] = body["temps_ms"]  # refusé par le site (données incomplètes) : inutile de réessayer
        else:
            _state["error"] = "reseau" if code == 0 else f"site {code}"
            break  # site injoignable ou limite atteinte : on réessaiera plus tard
    with _lock:
        cur = _load()
        if cur.get("jeton") == tok:  # pas délié entre-temps
            cur["envoyes"] = {**(cur.get("envoyes") or {}), **sent}
            _save(cur)
    if n:
        _state["sent"] += n
        if _state["error"] == "reseau" or _state["error"].startswith("site "):
            _state["error"] = ""  # le site répond de nouveau
        print(f"  Site Apex : {n} chrono(s) envoyé(s) au classement.")
    return n


def _check() -> None:
    """Une fois par jour : le jeton marche-t-il encore, et le pseudo a-t-il changé sur le site ?"""
    d = _load()
    tok = str(d.get("jeton") or "")
    if not JETON_RX.match(tok) or time.time() - float(d.get("verifie") or 0) < 86400:
        return
    code, res = _call("GET", "/api/apex/moi", token=tok)
    if code == 401:
        _forget("delie")
    elif code == 200 and res.get("ok"):
        with _lock:
            cur = _load()
            if cur.get("jeton") == tok:
                cur.update(pseudo=str(res.get("pseudo") or cur.get("pseudo") or "")[:40], verifie=int(time.time()))
                _save(cur)


# ------------------------------------------------------------------ fil d'envoi
def kick(*_args) -> None:
    """Réveille le fil d'envoi (nouveau record, fin de course, case cochée, compte relié)."""
    _wake.set()


def _run(first_delay: float) -> None:
    time.sleep(first_delay)  # on laisse Apex démarrer tranquillement
    while True:
        _wake.clear()
        try:
            _check()
            sync()
            send_trophies()
            _defi()
            _soutiens()
        except Exception as e:
            _state["error"] = e.__class__.__name__
        _wake.wait(1800)  # sinon toutes les 30 minutes (réseau revenu)


def _soutiens() -> None:
    """Mur des soutiens (25/12) : les noms affichés sur le site, montrés aussi dans ⚙️ Réglages → Soutenir Apex Radio."""
    code, res = _call("GET", "/api/soutiens")
    if code == 200 and isinstance(res.get("soutiens"), list):
        _state["soutiens"] = [str(x.get("nom") or "")[:40] for x in res["soutiens"] if isinstance(x, dict) and x.get("nom")][:200]


def _defi() -> None:
    """Défi de la semaine (defi.py) : relire le défi, envoyer le meilleur tour de la semaine (case des records cochée)."""
    import defi

    tok = str(_load().get("jeton") or "")
    defi.tick(tok if JETON_RX.match(tok) else "", bool(CFG.get("site_tours")))


def start(first_delay: float = 30) -> None:
    global _worker
    if _worker is None or not _worker.is_alive():
        _worker = threading.Thread(target=_run, args=(first_delay,), daemon=True, name="site-apex")
        _worker.start()


# ------------------------------------------------------------------ setups
def share_setup(path: Path, track: str, car: str, title: str = "", note: str = "", classe: str = "") -> dict:
    """Envoie un fichier setup sur le site. {"ok": True, "url": page des setups de ce circuit} ou {"ok": False, "why"}."""
    tok = str(_load().get("jeton") or "")
    if not JETON_RX.match(tok):
        return {"ok": False, "why": "not-linked"}
    p = Path(path)
    try:
        raw = p.read_bytes()
    except OSError:
        return {"ok": False, "why": "no-file"}
    if len(raw) > 64 * 1024:
        return {"ok": False, "why": "too-big"}
    binary = p.suffix.lower() == ".carsetup"  # AC EVO : fichier binaire, envoyé en base64
    if binary:
        text = ""
    else:
        try:
            text = raw.decode("utf-8")
        except UnicodeDecodeError:
            text = raw.decode("cp1252", errors="replace")
    jeu, circuit = _game(track)
    titre = re.sub(r"\s+", " ", str(title or "")).strip()[:60]
    if len(titre) < 2:
        titre = p.stem[:60]
    body = {
        "jeu": jeu,
        "circuit": circuit[:80],
        "voiture": clean_car(car) or "?",
        "classe": classe[:40] or None,
        "titre": titre,
        "note": re.sub(r"\s+", " ", str(note or "")).strip()[:300] or None,
        "nom_fichier": p.name,
    }
    if binary:
        import base64

        body["contenu_b64"] = base64.b64encode(raw).decode("ascii")
    else:
        body["contenu"] = text
    code, res = _call("POST", "/api/setups", body, tok, timeout=20)
    if code == 200 and res.get("ok"):
        try:
            import trophees

            trophees.count("partages")  # trophée « Partageur »
        except Exception:
            pass
        return {"ok": True, "id": res.get("id"), "url": f"{SITE}/setups?jeu={jeu}&circuit={quote(circuit)}"}
    if code == 401:
        _forget("delie")
        return {"ok": False, "why": "not-linked"}
    return {"ok": False, "why": str(res.get("message") or (f"HTTP {code}" if code else "réseau"))[:120]}
