"""« Où je ressors si je rentre maintenant ? » : temps perdu au stand appris sur les arrêts vus (tactics.PitLoss),
puis place à la sortie, voitures devant / derrière et trafic (questions.rejoin)."""

import json

import i18n
import questions
import tactics
from strategy import Plan
from telemetry import Snapshot


def _snap():
    s = Snapshot()
    s.on_track, s.session, s.track, s.session_code, s.game_phase = True, "course", "Spa", 10, 5
    return s


def _rouler(pl, s, car, tours):
    """tours : liste de (temps du tour, aux stands pendant le tour, aux stands en passant la ligne)."""
    s.cars = [car]
    pl.update(s)
    for i, (t, stand, ligne) in enumerate(tours):
        car.update(laps=i + 0.5, pits=stand)
        pl.update(s)
        car.update(laps=i + 1.0, last=t, pits=ligne)
        pl.update(s)


def test_apprend_le_temps_perdu_sur_un_arret(tmp_path, monkeypatch):
    monkeypatch.setattr(tactics.PitLoss, "FILE", tmp_path / "stands.json")
    pl, s = tactics.PitLoss(), _snap()
    car = {"id": 7, "name": "A Pilote", "cls": "Hypercar", "laps": 0.0}
    # départ, 4 tours à 100 s, tour d'entrée 110 s (stand avant la ligne), tour de sortie 125 s, puis 100 s
    _rouler(pl, s, car, [(110, False, False)] + [(100, False, False)] * 4 + [(110, True, True), (125, True, False), (100, False, False)])
    assert [round(x["loss"]) for x in pl.samples] == [35]
    assert pl.estimate(s, "Hypercar") == 35
    # gardé pour la prochaine course ici
    assert json.loads((tmp_path / "stands.json").read_text(encoding="utf-8"))["Spa|Hypercar"]["loss"] == 35


def test_arret_sous_neutralisation_ignore(tmp_path, monkeypatch):
    monkeypatch.setattr(tactics.PitLoss, "FILE", tmp_path / "stands.json")
    pl, s = tactics.PitLoss(), _snap()
    car = {"id": 7, "name": "A Pilote", "cls": "Hypercar", "laps": 0.0}
    _rouler(pl, s, car, [(110, False, False)] + [(100, False, False)] * 4)
    s.game_phase = 6  # safety car pendant l'arrêt : il coûte moins, on ne le compte pas
    _rouler(pl, s, car, [])
    for i, (t, stand, ligne) in enumerate([(110, True, True), (125, True, False)]):
        car.update(laps=5 + i + 0.5, pits=stand)
        pl.update(s)
        car.update(laps=5 + i + 1.0, last=t, pits=ligne)
        pl.update(s)
    s.game_phase = 5
    car.update(laps=7.5, pits=False)
    pl.update(s)
    car.update(laps=8.0, last=100)
    pl.update(s)
    assert pl.samples == []


def test_derniere_course_ici_si_rien_vu(tmp_path, monkeypatch):
    f = tmp_path / "stands.json"
    f.write_text(json.dumps({"Spa|Hypercar": {"loss": 28.0, "n": 3}}), encoding="utf-8")
    monkeypatch.setattr(tactics.PitLoss, "FILE", f)
    assert tactics.PitLoss().estimate(_snap(), "Hypercar") == 28.0
    assert tactics.PitLoss().estimate(_snap(), "GT3") is None


def _course():
    s = _snap()
    s.class_position, s.position, s.last_lap = 4, 4, 120.0
    s.cars = [
        {"name": "Moi Toi", "me": True, "laps": 20.50, "cls": "Hypercar", "id": 1},
        {"name": "Max Verstappen", "laps": 20.52, "cls": "Hypercar", "id": 2},
        {"name": "Lando Norris", "laps": 20.40, "cls": "Hypercar", "id": 3},
        {"name": "Charles Leclerc", "laps": 20.30, "cls": "Hypercar", "id": 4},
        {"name": "Lewis Hamilton", "laps": 20.20, "cls": "Hypercar", "id": 5},
        {"name": "Une Gt3", "laps": 19.26, "cls": "GT3", "id": 6},
    ]
    return s


def test_place_voitures_et_trafic(monkeypatch):
    i18n.set_lang("fr")
    pl = tactics.PitLoss()
    pl.samples = [{"cls": "Hypercar", "me": False, "loss": 30.0}]
    monkeypatch.setattr(tactics, "PITS", pl)
    p = Plan(ready=True, stops_needed=1, laps_until_box=3, avg_lap=120.0, box_lap=23)
    r = questions.answer("où je ressors si je rentre maintenant", _course(), p)
    # 30 s = un quart de tour : Norris et Leclerc passent devant, Hamilton reste derrière
    assert "environ 30 secondes" in r and "Tu ressors P6." in r
    assert "Devant toi à la sortie : Leclerc, à 6 secondes." in r and "Derrière toi : Hamilton, à 6 secondes." in r
    assert "une voiture à moins de 2 secondes" in r  # la GT3, juste à la sortie


def test_question_au_conditionnel_ne_regle_pas_le_stand(monkeypatch):
    i18n.set_lang("fr")
    pl = tactics.PitLoss()
    pl.samples = [{"cls": "Hypercar", "me": True, "loss": 30.0}]
    monkeypatch.setattr(tactics, "PITS", pl)
    p = Plan(ready=True, stops_needed=1, laps_until_box=3, avg_lap=120.0, box_lap=23)
    for q in ("si je rentre maintenant je ressors où", "si je rentre ce tour je ressors dans le trafic"):
        r = questions.answer(q, _course(), p)
        assert "Tu ressors P6." in r and "stand" not in r.replace("au stand", "")
    assert "Tu ressors" not in questions.answer("je rentre ce tour", _course(), p)  # un vrai ordre : inchangé


def test_sans_arret_vu_ni_course_ici(tmp_path, monkeypatch):
    i18n.set_lang("fr")
    monkeypatch.setattr(tactics.PitLoss, "FILE", tmp_path / "stands.json")  # pas encore de fichier
    monkeypatch.setattr(tactics, "PITS", tactics.PitLoss())
    s = _course()
    for c in s.cars:
        c["last"] = 120.0  # le jeu donne les temps au tour : Apex apprendra au premier arrêt
    r = questions.rejoin(s, Plan(avg_lap=120.0))
    assert "Je ne sais pas encore combien de temps on perd au stand ici." in r


def test_les_autres_langues(monkeypatch):
    pl = tactics.PitLoss()
    pl.samples = [{"cls": "Hypercar", "me": True, "loss": 30.0}]
    monkeypatch.setattr(tactics, "PITS", pl)
    try:
        i18n.set_lang("de")
        r = questions.answer("wo komme ich nach dem stopp raus", _course(), Plan(avg_lap=120.0))
        assert "Du kommst als P6 raus." in r
    finally:
        i18n.set_lang("fr")


def test_jeu_sans_temps_au_tour_des_autres(tmp_path, monkeypatch):
    """ACC : pas de temps au tour des autres voitures, Apex ne promet pas de l'apprendre."""
    i18n.set_lang("fr")
    monkeypatch.setattr(tactics.PitLoss, "FILE", tmp_path / "stands.json")
    monkeypatch.setattr(tactics, "PITS", tactics.PitLoss())
    assert "ne vois pas assez bien les autres voitures" in questions.rejoin(_course(), Plan(avg_lap=120.0))
