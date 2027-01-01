"""24/12 (Laurent : « je veux qu'elle soit au top ») : garde au sol par essieu, 3e élément des prototypes, assiette
pour l'équilibre aéro des virages rapides. Avant : la hauteur de caisse n'était jamais proposée (« ride_up » n'avait
pas de source)."""

import i18n
import setups
from suspension import SuspLog


def _tour(log, lap, ride, speed=60.0):
    for i in range(400):
        log.feed(
            {
                "lap": lap,
                "f": i / 400,
                "pits": False,
                "speed": speed,
                "ride": list(ride(i)),
                "curb": 0,
                "defl": [0.02] * 4,
                "vacc": 0.0,
                "dfa": [4000.0, 6000.0],
                "load": [4000.0] * 4,
            }
        )


def _log(ride, laps=3, speed=60.0):
    log = SuspLog(out=lambda *_: None)
    for lap in range(1, laps + 1):
        _tour(log, lap, ride, speed)
    _tour(log, laps + 1, lambda i: (0.02, 0.02), speed)  # le tour suivant commence : le dernier est compté
    return log.findings


def test_fond_qui_touche_a_l_avant_en_ligne_droite_rapide():
    f = _log(lambda i: (0.0 if i == 200 else 0.015, 0.02), speed=70.0)  # 252 km/h
    assert ("ride_up_fast", "F") in f and not any(k == "ride_up_fast" and a == "R" for k, a in f)


def test_fond_qui_touche_a_l_arriere_a_basse_vitesse():
    assert ("ride_up", "R") in _log(lambda i: (0.015, 0.0 if i == 120 else 0.02), speed=30.0)  # 108 km/h


def test_pas_de_conseil_sur_un_seul_tour_qui_touche():
    log = SuspLog(out=lambda *_: None)
    _tour(log, 1, lambda i: (0.0 if i == 10 else 0.015, 0.02))
    for lap in (2, 3, 4):
        _tour(log, lap, lambda i: (0.015, 0.02))
    assert not any(k.startswith("ride_up") for k, _ in log.findings)


def test_voiture_trop_haute_partout_seulement_si_les_deux_essieux():
    assert set(_log(lambda i: (0.03, 0.04))) >= {("ride_down", "F"), ("ride_down", "R")}
    assert not any(k == "ride_down" for k, _ in _log(lambda i: (0.015, 0.04)))  # l'avant est déjà bas : rien


def _atelier(tmp_path, monkeypatch, lines, limits, findings, issues=()):
    i18n.set_lang("fr")
    svm = "\n".join(['VehicleClassSetting="Oreca_07 LMP2"', "[GENERAL]", "Symmetric=1//Oui"] + lines)
    (tmp_path / "Spa").mkdir()
    (tmp_path / "Spa" / "mon.svm").write_text(svm, encoding="utf-8")
    monkeypatch.setattr(setups, "HISTORY", tmp_path / "h.json")
    monkeypatch.setattr(setups, "game_limits", lambda v: limits)
    ws = setups.Workshop({"setups_dir": str(tmp_path)})
    monkeypatch.setattr(ws, "state_full", lambda track: {"folder": "Spa", "current": "mon.svm", "versions": []})
    monkeypatch.setattr(ws, "class_mismatch", lambda track: None)
    monkeypatch.setattr(ws, "_bad_moves", lambda st: set())
    monkeypatch.setattr(ws, "_learn_limits", lambda st, s: {})
    p = ws.propose("Spa", list(issues), list(findings))
    return {(c["section"], c["key"]): c for c in p["changes"]}


WHEELS = [f"[{w}]\nRideHeightSetting=9//4.4 cm" for w in setups.WHEEL_SECTIONS]
RIDE_LIM = {f"{w}/RideHeightSetting": [0, 30] for w in setups.WHEEL_SECTIONS}


def test_atelier_3e_element_d_abord_a_haute_vitesse(tmp_path, monkeypatch):
    lines = ["[SUSPENSION]", "Front3rdSpringSetting=3//60 N/mm", "Front3rdPackerSetting=2//0.2 cm"] + WHEELS
    lim = {**RIDE_LIM, "SUSPENSION/Front3rdSpringSetting": [0, 10], "SUSPENSION/Front3rdPackerSetting": [0, 20]}
    got = _atelier(tmp_path, monkeypatch, lines, lim, [("ride_up_fast", "F")])
    assert got[("SUSPENSION", "Front3rdSpringSetting")]["to"] == 4  # 3e ressort avant un cran plus ferme
    assert ("FRONTLEFT", "RideHeightSetting") not in got  # la hauteur ne bouge pas : le 3e élément suffit
    assert "haute vitesse" in got[("SUSPENSION", "Front3rdSpringSetting")]["why"]


def test_atelier_3e_ressort_debranche_on_passe_a_la_hauteur(tmp_path, monkeypatch):
    lines = ["[SUSPENSION]", "Front3rdSpringSetting=0//Détaché"] + WHEELS
    lim = {**RIDE_LIM, "SUSPENSION/Front3rdSpringSetting": [0, 10]}
    got = _atelier(tmp_path, monkeypatch, lines, lim, [("ride_up_fast", "F")])
    assert ("SUSPENSION", "Front3rdSpringSetting") not in got  # jamais « brancher » un élément débranché
    assert got[("FRONTLEFT", "RideHeightSetting")]["to"] == 10 and got[("FRONTRIGHT", "RideHeightSetting")]["to"] == 10
    assert ("REARLEFT", "RideHeightSetting") not in got  # seulement l'essieu qui touche


def test_atelier_trop_haute_descend_les_deux_essieux(tmp_path, monkeypatch):
    got = _atelier(tmp_path, monkeypatch, WHEELS, RIDE_LIM, [("ride_down", "F"), ("ride_down", "R")])
    assert all(got[(w, "RideHeightSetting")]["to"] == 8 for w in setups.WHEEL_SECTIONS)
    assert "à essayer" in got[("REARLEFT", "RideHeightSetting")]["why"]
    autre = tmp_path / "autre"
    autre.mkdir()
    assert _atelier(autre, monkeypatch, WHEELS, RIDE_LIM, [("ride_down", "F")]) == {}  # un seul essieu : on garde l'assiette


def test_atelier_assiette_pour_le_sous_virage_rapide(tmp_path, monkeypatch):
    issues = [{"kind": "sous-virage", "where": "milieu", "corner": 3, "text": "sous-virage au milieu du virage 3", "fast": True}]
    got = _atelier(tmp_path, monkeypatch, WHEELS, RIDE_LIM, [], issues)  # pas d'aileron avant réglable
    assert got[("REARLEFT", "RideHeightSetting")]["to"] == 10 and got[("REARRIGHT", "RideHeightSetting")]["to"] == 10
    assert ("FRONTLEFT", "RideHeightSetting") not in got
