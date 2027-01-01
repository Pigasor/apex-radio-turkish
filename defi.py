"""
Défi de la semaine (25/12, idée de Laurent) : chaque lundi, le site tire un circuit + une catégorie de LMU.

- Apex lit le défi en cours sur le site (GET /api/defi, ou /api/apex/defi/moi si le compte est relié) : au démarrage,
  puis toutes les 30 minutes avec le fil du site (siteapex._run).
- Chaque tour valide sur le sec (laptimes.LAP_HOOKS) sur ce circuit et dans cette catégorie : Apex garde le meilleur
  de la semaine (Documents\\Apex Radio\\defi.json) et l'envoie au site, seulement si le compte est relié et que la case
  « Envoyer mes records perso au classement » est cochée (même accord que le classement).
- Les résultats des défis finis donnent le trophée « Défi de la semaine » (1 participé, 2 podium, 3 victoire).
- Rien n'est dit à la radio : tout se voit sur le tableau de bord (accueil et ⚙️ Réglages → Site Apex Radio).
"""

from __future__ import annotations

import json
import threading
import time

from paths import DATA

FILE = DATA / "defi.json"
REFRESH = 1800  # s : relecture du défi sur le site

_lock = threading.RLock()
_state: dict = {"defi": None, "lu": 0.0, "rang": None, "pilotes": None, "erreur": ""}


def _load() -> dict:
    try:
        d = json.loads(FILE.read_text(encoding="utf-8"))
        return d if isinstance(d, dict) else {}
    except Exception:
        return {}


def _save(d: dict) -> None:
    try:
        FILE.parent.mkdir(parents=True, exist_ok=True)
        tmp = FILE.with_name(FILE.name + ".tmp")
        tmp.write_text(json.dumps(d, ensure_ascii=False, indent=1), encoding="utf-8")
        tmp.replace(FILE)
    except OSError:
        pass


def current() -> dict | None:
    """Le défi en cours (tel que lu sur le site), s'il n'est pas fini."""
    d = _state["defi"]
    if d and d.get("fin") and time.time() * 1000 < d["fin"]:
        return d
    return None


def matches(d: dict | None, track: str, car_class: str) -> bool:
    """Ce circuit et cette catégorie sont-ils ceux du défi ? (mêmes noms que ceux qu'Apex envoie au classement)"""
    if not d:
        return False
    import siteapex

    jeu, circuit = siteapex._game(str(track or ""))
    return jeu == d.get("jeu") and circuit == d.get("circuit") and str(car_class or "").strip() == d.get("groupe")


def on_lap(s, lap: float, sectors) -> bool:
    """Tour valide sur le sec (laptimes.LAP_HOOKS). True si c'est un nouveau meilleur tour du défi de la semaine."""
    d = current()
    if not lap or not matches(d, getattr(s, "track", ""), getattr(s, "car_class", "")):
        return False
    import siteapex

    ms = round(float(lap) * 1000)
    if not 20000 <= ms <= 3600000:
        return False
    with _lock:
        f = _load()
        if f.get("semaine") != d["semaine"]:
            f = {"semaine": d["semaine"]}
        if f.get("meilleur") and f["meilleur"] <= ms:
            return False
        car = siteapex.clean_car(getattr(s, "car_model", "") or getattr(s, "car", "") or "") or d["groupe"]
        f.update(meilleur=ms, voiture=car, secteurs=siteapex._sectors(sectors, float(lap)), quand=int(time.time() * 1000))
        _save(f)
    siteapex.kick()
    return True


def tick(token: str, send_ok: bool) -> None:
    """Fil du site : relit le défi (toutes les 30 min), envoie le meilleur tour de la semaine s'il n'est pas parti."""
    import siteapex

    if time.time() - _state["lu"] >= REFRESH or not current():
        if token:
            code, res = siteapex._call("GET", "/api/apex/defi/moi", token=token)
        else:
            code, res = siteapex._call("GET", "/api/defi")  # pas relié : on montre quand même le défi
        if code == 200 and res.get("ok"):
            _state.update(defi=res.get("defi"), lu=time.time(), erreur="")
            if token:
                _state.update(rang=(res.get("defi") or {}).get("rang"), pilotes=(res.get("defi") or {}).get("pilotes"))
                lvl = 3 if res.get("victoires") else 2 if res.get("podiums") else 1 if res.get("participations") else 0
                if lvl:
                    try:
                        import trophees

                        trophees.set_best("defi", lvl)
                    except Exception:
                        pass
        elif code:
            _state["erreur"] = f"site {code}"
    d = current()
    if not (d and token and send_ok):
        return
    with _lock:
        f = _load()
    if f.get("semaine") != d["semaine"] or not f.get("meilleur") or f.get("envoye") == f["meilleur"]:
        return
    body = {
        "semaine": d["semaine"],
        "jeu": d["jeu"],
        "circuit": d["circuit"],
        "classe": d["groupe"],
        "voiture": f.get("voiture") or d["groupe"],
        "temps_ms": f["meilleur"],
        "quand": f.get("quand"),
    }
    if f.get("secteurs"):
        body["secteurs"] = f["secteurs"]
    code, res = siteapex._call("POST", "/api/apex/defi", body, token)
    if code == 200 and res.get("ok"):
        _state.update(rang=res.get("rang"), pilotes=res.get("pilotes"))
        with _lock:
            cur = _load()
            if cur.get("semaine") == d["semaine"] and cur.get("meilleur") == f["meilleur"]:
                cur["envoye"] = f["meilleur"]
                _save(cur)
    elif code in (400, 409):
        with _lock:  # plus le défi en cours (lundi passé) ou refusé : inutile de réessayer
            cur = _load()
            cur["envoye"] = cur.get("meilleur")
            _save(cur)
        _state["lu"] = 0.0


def ui() -> dict | None:
    """Pour le tableau de bord : le défi en cours, ton meilleur tour de la semaine, ton rang."""
    d = current()
    if not d:
        return None
    f = _load()
    mine = f.get("meilleur") if f.get("semaine") == d["semaine"] else None
    return {
        "circuit": d["circuit"],
        "groupe": d["groupe"],
        "fin": d["fin"],
        "meilleur": mine,
        "envoye": bool(mine and f.get("envoye") == mine),
        "rang": _state["rang"],
        "pilotes": _state["pilotes"],
    }
