"""24/12 : Apex relié au site (classement des chronos, partage de setups). Le réseau est simulé."""

import json
import threading
import time

import pytest

import laptimes
import siteapex
from telemetry import Snapshot

JETON = "J" * 43


@pytest.fixture
def site(tmp_path, monkeypatch):
    """Site simulé : chaque appel est noté ; `rep` choisit la réponse (code, json) selon le chemin."""
    monkeypatch.setattr(siteapex, "FILE", tmp_path / "site.json")
    monkeypatch.setattr(siteapex, "RECORDS", tmp_path / "records.json")
    monkeypatch.setattr(siteapex, "_cache", None)
    monkeypatch.setattr(siteapex, "PAUSE", 0)
    monkeypatch.setattr(siteapex, "POLL", 0.01)
    monkeypatch.setattr(siteapex, "CFG", {})
    monkeypatch.setattr(siteapex, "_state", {"waiting": False, "error": "", "sent": 0})
    monkeypatch.setattr(siteapex, "_link", {"gen": 0, "url": ""})
    monkeypatch.setattr(siteapex, "_version", lambda: "1.5.8")
    calls = []
    rep = {"/api/tours": (200, {"ok": True, "ameliore": True})}

    def call(method, path, body=None, token=None, timeout=10):
        calls.append((method, path, body, token))
        r = rep.get(path, (200, {"ok": True}))
        return r(body) if callable(r) else r

    monkeypatch.setattr(siteapex, "_call", call)
    return calls, rep


def _relie(pseudo="lolotuner"):
    siteapex._save({"jeton": JETON, "pseudo": pseudo, "envoyes": {}})


# ------------------------------------------------------------------ records -> chronos du site
def test_ancien_record_lmu_lmp2():
    e = siteapex.entry(
        "Circuit de Barcelona | LMP2_ELMS",
        {
            "lap": 92.78863525390625,
            "sectors": [27.70947265625, 37.04046630859375, 28.0386962890625],
            "car": "TDS Racing #14:ELMS26",
            "date": "13/11/2026",
        },
    )
    assert e["jeu"] == "lmu" and e["circuit"] == "Circuit de Barcelona"
    assert e["voiture"] == "Oreca 07"  # seule LMP2 de LMU (l'ancien record ne gardait que l'équipe)
    assert e["classe"] == "LMP2_ELMS" and e["temps_ms"] == 92789
    assert e["secteurs"] == [27709, 37040, 28039]
    assert e["version"] == siteapex._version()  # version d'Apex, pour le site
    assert time.strftime("%d/%m/%Y", time.localtime(e["quand"] / 1000)) == "13/11/2026"


def test_record_lmu_avec_modele_et_sans_numero_de_livree():
    e = siteapex.entry(
        "Watkins Glen International | Hyper | Peugeot 9x8", {"lap": 98.7459716796875, "car": "Peugeot TotalEnergies 2026 #93:LM"}
    )
    assert (e["voiture"], e["classe"]) == ("Peugeot 9x8", "Hyper")
    e = siteapex.entry("Paul Ricard - ELMS | GT3", {"lap": 132.96, "car": "Proton Competition 2026 #77:ELMS"})
    assert e["voiture"] == "Proton Competition" and "#" not in e["voiture"]
    assert siteapex.clean_car("#7 Toyota GR010") == "Toyota GR010"


def test_autres_jeux():
    e = siteapex.entry("Monza (AC EVO) | BMW M4 GT3 Evo", {"lap": 115.866, "sectors": None, "car": "BMW M4 GT3 Evo"})
    assert (e["jeu"], e["circuit"], e["voiture"], e["classe"]) == ("acevo", "Monza", "BMW M4 GT3 Evo", "")
    assert "secteurs" not in e
    e = siteapex.entry(
        "Brands Hatch (AMS2) | Carrera Cup", {"lap": 97.299, "sectors": [0.112, 30.0118, 29.381], "car": "Porsche 911 GT3 Cup 3.8"}
    )
    assert (e["jeu"], e["classe"], e["voiture"]) == ("ams2", "Carrera Cup", "Porsche 911 GT3 Cup 3.8")
    assert "secteurs" not in e  # 1er secteur de 0,1 s : AMS2 se trompe, on n'envoie pas de secteurs
    e = siteapex.entry(
        "Indianapolis Grand Prix 2007 (rF2) | GT-R GT500 2013 | Nissan GT500 GT-R #01", {"lap": 90.858, "car": "Nissan GT500 GT-R #01"}
    )
    assert (e["jeu"], e["circuit"], e["voiture"]) == ("rf2", "Indianapolis Grand Prix 2007", "Nissan GT500 GT-R")
    assert siteapex.entry("Spa (AC1) | ks_ferrari_488_gt3", {"lap": 140.2, "car": "ks_ferrari_488_gt3"})["jeu"] == "ac"
    assert siteapex.entry("Watkins Glen International Boot (iRacing) | GT3 | Ferrari 296 GT3", {"lap": 110.0})["jeu"] == "iracing"


def test_pas_envoyes():
    assert siteapex.entry("Le Mans | Hypercar | Ferrari 499P | pluie", {"lap": 230.0}) is None  # tour sous la pluie
    assert siteapex.entry("Circuit de démo | Hypercar", {"lap": 97.5, "car": "Hypercar démo"}) is None  # just demo
    assert siteapex.entry("Karting | Kart", {"lap": 18.0}) is None  # moins de 20 s : refusé par le site
    assert siteapex.entry("Le Mans | Hypercar", {"lap": None}) is None
    assert siteapex.entry("sans catégorie", {"lap": 100.0}) is None


# ------------------------------------------------------------------ envoi des records
def test_envoi_une_seule_fois_puis_le_record_battu(site):
    calls, _ = site
    _relie()
    siteapex.CFG["site_tours"] = True
    recs = {
        "Fuji Speedway | Hyper": {"lap": 97.12, "car": "Peugeot TotalEnergies 2026 #93:LM"},
        "Le Mans | Hypercar | pluie": {"lap": 230.0},
    }
    assert siteapex.sync(recs) == 1
    assert [(c[1], c[3]) for c in calls] == [("/api/tours", JETON)]
    assert calls[0][2]["temps_ms"] == 97120
    assert siteapex.sync(recs) == 0 and len(calls) == 1  # déjà envoyé
    recs["Fuji Speedway | Hyper"]["lap"] = 96.5
    assert siteapex.sync(recs) == 1 and calls[-1][2]["temps_ms"] == 96500  # record battu : renvoyé
    assert siteapex.ui()["sent"] == 2


def test_rien_sans_la_case_ou_sans_compte(site):
    calls, _ = site
    recs = {"Fuji Speedway | Hyper": {"lap": 97.12}}
    siteapex.CFG["site_tours"] = True
    assert siteapex.sync(recs) == 0  # pas relié
    _relie()
    siteapex.CFG["site_tours"] = False
    assert siteapex.sync(recs) == 0  # pas coché
    assert calls == []


def test_site_injoignable_on_reessaie_plus_tard(site):
    calls, rep = site
    _relie()
    siteapex.CFG["site_tours"] = True
    recs = {"Fuji Speedway | Hyper": {"lap": 97.12}, "Le Mans | Hyper": {"lap": 205.3}}
    rep["/api/tours"] = (0, {})
    assert siteapex.sync(recs) == 0 and len(calls) == 1  # on s'arrête au premier échec
    assert siteapex.ui()["error"] == "reseau"
    rep["/api/tours"] = (200, {"ok": True})
    assert siteapex.sync(recs) == 2  # réseau revenu : tout part
    assert siteapex.ui()["error"] == ""


def test_jeton_retire_depuis_le_site(site):
    calls, rep = site
    _relie()
    siteapex.CFG["site_tours"] = True
    rep["/api/tours"] = (401, {"ok": False})
    assert siteapex.sync({"Fuji Speedway | Hyper": {"lap": 97.12}}) == 0
    assert not siteapex.linked() and siteapex.ui()["error"] == "delie"
    assert json.loads(siteapex.FILE.read_text(encoding="utf-8")) == {}


def test_cocher_renvoie_tout(site, monkeypatch):
    import radio

    monkeypatch.setattr(radio, "save_config", lambda cfg: None)
    siteapex._save({"jeton": JETON, "pseudo": "x", "envoyes": {"Fuji Speedway | Hyper": 97120}})
    siteapex.set_laps(True)
    assert siteapex.CFG["site_tours"] is True
    assert siteapex._load()["envoyes"] == {}  # effacés sur le site entre-temps ? ils repartent
    siteapex.set_laps(False)
    assert siteapex.CFG["site_tours"] is False


# ------------------------------------------------------------------ relier / délier
def test_relier(site):
    calls, rep = site
    n = {"i": 0}

    def attente(body):
        n["i"] += 1
        return (
            (200, {"ok": True, "pret": False}) if n["i"] < 3 else (200, {"ok": True, "pret": True, "jeton": JETON, "pseudo": "lolotuner"})
        )

    rep["/api/apex/attente"] = attente
    opened = []
    assert siteapex.start_link(opened.append)
    assert opened[0].startswith(siteapex.SITE + "/relier-apex?etat=")
    etat = opened[0].split("etat=", 1)[1]
    assert len(etat) >= 24
    for _ in range(300):
        if not siteapex.ui()["waiting"]:
            break
        time.sleep(0.01)
    u = siteapex.ui()
    assert u["linked"] and u["pseudo"] == "lolotuner" and not u["waiting"]
    assert all(c[2] == {"etat": etat} for c in calls if c[1] == "/api/apex/attente")
    assert json.loads(siteapex.FILE.read_text(encoding="utf-8"))["jeton"] == JETON  # gardé sur ce PC


def test_relier_annule(site):
    _calls, rep = site
    rep["/api/apex/attente"] = (200, {"ok": True, "pret": False})
    opened = []
    assert siteapex.start_link(opened.append)
    assert siteapex.start_link(opened.append)  # encore en attente : la même page est rouverte
    assert len(opened) == 2 and opened[0] == opened[1]
    siteapex.cancel_link()
    assert not siteapex.ui()["waiting"]  # tout de suite, sans attendre le fil
    assert siteapex.start_link(opened.append) and opened[2] != opened[0]  # nouvelle liaison : nouveau secret
    siteapex.cancel_link()
    for _ in range(300):
        if not siteapex.ui()["waiting"]:
            break
        time.sleep(0.01)
    assert not siteapex.ui()["waiting"] and not siteapex.linked() and siteapex.ui()["error"] == ""


def test_delier(site):
    calls, _ = site
    _relie()
    siteapex.unlink()
    assert not siteapex.linked()
    for _ in range(300):
        if any(c[1] == "/api/apex/delier" for c in calls):
            break
        time.sleep(0.01)
    assert ("POST", "/api/apex/delier", {}, JETON) in calls  # retiré du site aussi


def test_verification_du_pseudo(site):
    calls, rep = site
    _relie("ancien")
    rep["/api/apex/moi"] = (200, {"ok": True, "pseudo": "nouveau"})
    siteapex._check()
    assert siteapex.ui()["pseudo"] == "nouveau"
    siteapex._check()
    assert len([c for c in calls if c[1] == "/api/apex/moi"]) == 1  # une fois par jour


# ------------------------------------------------------------------ setups
def test_partager_un_setup(site, tmp_path):
    calls, rep = site
    f = tmp_path / "APEX Fuji Speedway Course.svm"
    f.write_text("[GENERAL]\nNotes=\"\"\n", encoding="utf-8")
    assert siteapex.share_setup(f, "Fuji Speedway", "Peugeot 9x8")["why"] == "not-linked"
    _relie()
    rep["/api/setups"] = (200, {"ok": True, "id": "abc123def"})
    r = siteapex.share_setup(f, "Fuji Speedway", "Peugeot 9x8", title="  Course   stable ", classe="Hyper")
    assert r["ok"] and r["url"] == siteapex.SITE + "/setups?jeu=lmu&circuit=Fuji%20Speedway"
    body = calls[-1][2]
    assert (body["jeu"], body["circuit"], body["voiture"], body["classe"], body["titre"]) == (
        "lmu",
        "Fuji Speedway",
        "Peugeot 9x8",
        "Hyper",
        "Course stable",
    )
    assert body["nom_fichier"] == f.name and body["contenu"].startswith("[GENERAL]")
    siteapex.share_setup(f, "Fuji Speedway", "Peugeot 9x8")
    assert calls[-1][2]["titre"] == "APEX Fuji Speedway Course"  # sans titre : le nom du fichier
    big = tmp_path / "gros.svm"
    big.write_text("x" * 70000, encoding="utf-8")
    assert siteapex.share_setup(big, "Fuji Speedway", "Peugeot 9x8")["why"] == "too-big"


# ------------------------------------------------------------------ nouveau record en piste
def test_nouveau_record_previent_le_site(tmp_path, monkeypatch):
    monkeypatch.setattr(laptimes, "RECORDS", tmp_path / "records.json")
    monkeypatch.setattr(laptimes, "TRACES", tmp_path / "traces")
    woke = threading.Event()
    monkeypatch.setattr(laptimes, "RECORD_HOOKS", [woke.set])
    lt = laptimes.LapTimes()
    s = Snapshot()
    s.track, s.car, s.car_model, s.car_class, s.session = (
        "Fuji Speedway",
        "Peugeot TotalEnergies 2026 #93:LM",
        "Peugeot 9x8",
        "Hyper",
        "essais",
    )
    s.laps_done, s.last_lap, s.sectors = 3, 97.12, [35.2, 26.5, 35.42]
    lt._mixed = False
    lt._lap_done(s, lambda *a, **k: None)
    assert woke.is_set()
    assert "Fuji Speedway | Hyper | Peugeot 9x8" in json.loads((tmp_path / "records.json").read_text(encoding="utf-8"))
    woke.clear()
    s.laps_done, s.last_lap = 4, 98.0  # plus lent : pas de nouveau record, rien à envoyer
    lt._lap_done(s, lambda *a, **k: None)
    assert not woke.is_set()


# ------------------------------------------------------------------ trophées (case « Envoyer mes trophées »)
def _trophees_essai(monkeypatch, victoires=13):
    import trophees

    st = dict.fromkeys(["seances", "courses", "tours", "podiums", "remontee", "arrets", "records", "circuits", "voitures", "jeux"], 0)
    st.update(seances=5, courses=3, tours=120, victoires=victoires, secondes=47 * 3600.0, duree=0.0)
    st.update(setups=0, partages=0, tuto=1, questions=0, propres=0, relais=2, premiere="2026-11-01")
    monkeypatch.setattr(trophees, "stats", lambda: dict(st))


def test_trophees_envoyes_seulement_avec_la_case_et_quand_ils_changent(site, monkeypatch):
    calls, rep = site
    monkeypatch.setattr("radio.save_config", lambda cfg: None)
    _trophees_essai(monkeypatch)
    _relie()
    assert siteapex.send_trophies() == "off"  # case pas cochée : rien ne part
    rep["/api/apex/trophees"] = (200, {"ok": True, "total": 9, "role": "Rookie", "discord": "ok"})
    siteapex.set_trophies(True)
    assert siteapex.send_trophies() == "ok"
    ((m, path, body, tok),) = [c for c in calls if c[1] == "/api/apex/trophees"]
    assert (m, tok) == ("POST", JETON)
    assert body["chiffres"] == {"heures": 47, "victoires": 13, "relais": 2, "depuis": "2026-11-01"}
    assert body["niveaux"]["victoire"] == 2 and body["niveaux"]["heures"] == 1 and len(body["niveaux"]) == 21
    assert siteapex.ui()["tro"] == {"total": 9, "role": "Rookie", "discord": "ok"}
    assert siteapex.send_trophies() == "pareil"  # rien de neuf : pas renvoyés
    _trophees_essai(monkeypatch, victoires=14)
    assert siteapex.send_trophies() == "ok"
    assert len([c for c in calls if c[1] == "/api/apex/trophees"]) == 2


def test_trophees_decoches_retires_du_site(site, monkeypatch):
    calls, _rep = site
    monkeypatch.setattr("radio.save_config", lambda cfg: None)
    _trophees_essai(monkeypatch)
    _relie()
    siteapex.set_trophies(True)
    siteapex.send_trophies()
    siteapex.set_trophies(False)
    for _ in range(100):  # retrait fait dans un fil à part
        if any(c[1] == "/api/apex/trophees/effacer" for c in calls):
            break
        time.sleep(0.01)
    assert any(c[1] == "/api/apex/trophees/effacer" and c[3] == JETON for c in calls)
    assert "trophees_sig" not in siteapex._load()  # recochée plus tard : ils repartent


def test_trophees_site_injoignable_ou_delie(site, monkeypatch):
    calls, rep = site
    monkeypatch.setattr("radio.save_config", lambda cfg: None)
    _trophees_essai(monkeypatch)
    _relie()
    siteapex.set_trophies(True)
    rep["/api/apex/trophees"] = (0, {})
    assert siteapex.send_trophies() == "erreur"
    assert siteapex.ui()["error"] == "reseau"
    rep["/api/apex/trophees"] = (401, {})
    assert siteapex.send_trophies() == "delie"
    assert not siteapex.linked()
