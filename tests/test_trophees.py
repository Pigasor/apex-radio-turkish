"""24/12 : trophées Apex (20 trophées bronze / argent / or, choisis par Laurent), calculés avec les données du PC."""

import json
import time

import pytest

import trophees


@pytest.fixture
def data(tmp_path, monkeypatch):
    deb = tmp_path / "debriefs"
    deb.mkdir()
    shared = (tmp_path / "tours partagés", tmp_path / "courses partagées")
    for d in shared:
        d.mkdir()
    monkeypatch.setattr(trophees, "DEBRIEFS", deb)
    monkeypatch.setattr(trophees, "SETUPS", tmp_path / "setups_history.json")
    monkeypatch.setattr(trophees, "SHARED", shared)
    monkeypatch.setattr(trophees, "TUTO", tmp_path / "decouverte.json")
    monkeypatch.setattr(trophees, "COUNTERS", tmp_path / "trophees.json")
    monkeypatch.setattr(trophees, "_cache", {"sig": None, "stats": None})
    return tmp_path


def _lap(t, valid=True, pit=False):
    return {"n": 1, "time": t, "valid": valid, "pit": pit}


def _debrief(folder, name, track, session, laps, car="Oreca 07 Custom Team 2026 #397", cls="LMP2", start=None, end=None, stops=0):
    d = {
        "file": name,
        "track": track,
        "car": car,
        "class": cls,
        "session": session,
        "laps": laps,
        "start_pos": start,
        "end_pos": end,
        "stops": stops,
    }
    (folder / "debriefs" / f"{name}.json").write_text(json.dumps(d), encoding="utf-8")


def test_trophees_comptes_avec_les_debriefs(data):
    _debrief(
        data, "2026-11-01_09h40_Fuji_essais", "Fuji Speedway", "essais", [_lap(None, False, True), _lap(100.0), _lap(99.0), _lap(98.5)]
    )
    _debrief(
        data, "2026-11-02_10h00_Fuji_course", "Fuji Speedway", "course", [_lap(101.0), _lap(98.0), _lap(99.0)], start=10, end=1, stops=2
    )
    _debrief(
        data,
        "2026-11-03_10h00_Monza_course",
        "Monza (AC EVO)",
        "course",
        [_lap(110.0)],
        car="BMW M4 GT3 Evo",
        cls="BMW M4 GT3 Evo",
        start=3,
        end=2,
    )
    _debrief(data, "2026-11-04_10h00_demo_course", "Circuit de démo", "course", [_lap(97.0)] * 5, start=5, end=1)  # course simulée : jamais
    (data / "setups_history.json").write_text(
        json.dumps({"Fuji · Course": {"versions": [{"version": 1, "origin": True}, {"version": 2}, {"version": 3}]}}), encoding="utf-8"
    )
    (data / "tours partagés" / "1'31.374 - Laurent - Fuji.apexlap").write_text("{}", encoding="utf-8")
    (data / "decouverte.json").write_text(json.dumps({"shown": list(range(1, 35))}), encoding="utf-8")
    st = trophees.stats()
    assert (st["seances"], st["courses"], st["tours"], st["victoires"], st["podiums"]) == (
        3,
        1,
        8,
        1,
        1,
    )  # la course d'un tour ne compte pas
    assert st["remontee"] == 9 and st["arrets"] == 2 and st["jeux"] == 2 and st["circuits"] == 2 and st["voitures"] == 2
    assert st["records"] == 3  # 99,0 puis 98,5 en essais, 98,0 en course ; le tout premier tour ne bat rien
    assert st["setups"] == 2 and st["partages"] == 1 and st["tuto"] == 1 and st["premiere"] == "2026-11-01"
    trophees.count("atelier")  # un fichier APEX créé sur AC EVO compte aussi pour le trophée « Atelier »
    assert trophees.stats()["setups"] == 3
    r = trophees.compute(st)
    lv = {x["id"]: x["level"] for x in r["items"]}
    assert lv["contact"] == lv["tuto"] == lv["course1"] == 1
    assert lv["victoire"] == 1 and lv["remontada"] == 2 and lv["multijeux"] == 1 and lv["chrono"] == 1 and lv["rouleur"] == 0
    assert r["max"] == 57 and r["total"] == sum(lv.values()) and r["vainqueur"] and not r["marathonien"]
    assert r["chiffres"] == {"trophees": r["total"], "heures": 0, "victoires": 1, "relais": 0, "depuis": "2026-11-01"}


def test_roles_selon_le_nombre_de_trophees():
    assert [n for n, _ in trophees.ROLES] == [3, 12, 25, 40, 57]
    st = dict.fromkeys(
        ["seances", "courses", "tours", "podiums", "victoires", "remontee", "arrets", "records", "circuits", "voitures", "jeux"], 0
    )
    st.update(secondes=0.0, duree=0.0, setups=0, partages=0, tuto=0, questions=0, propres=0, relais=0, premiere=None)
    assert trophees.compute(st)["role"] is None
    st.update(seances=1, tuto=1, courses=1)
    r = trophees.compute(st)
    assert r["total"] == 3 and r["role"] == "Rookie" and r["next_role"] == (12, "Pilote")


def test_compteurs(data):
    trophees.count("questions")
    trophees.count("questions", 9)
    assert trophees.stats()["questions"] == 10
    d = json.loads((data / "trophees.json").read_text(encoding="utf-8"))
    assert d["questions"] == 10 and d["depuis"] == time.strftime("%Y-%m-%d")
    lv = {x["id"]: x["level"] for x in trophees.compute()["items"]}
    assert lv["bavard"] == 1


def test_course_propre_comptee_une_fois(data, monkeypatch):
    import alerts
    import evenements

    monkeypatch.setattr(evenements, "_recents", [])
    monkeypatch.setattr(alerts, "RACE", {"start": 5, "t0": time.monotonic() - 600})
    alerts.finish_line(3)
    alerts.finish_line(3)  # appelée plusieurs fois au damier : comptée une fois
    assert trophees.stats()["propres"] == 1
    monkeypatch.setattr(alerts, "RACE", {"start": 5, "t0": time.monotonic() - 10})
    evenements.noter("sortie_piste")  # une sortie de piste n'est ni un contact ni un tête-à-queue
    alerts.finish_line(4)
    assert trophees.stats()["propres"] == 2
    monkeypatch.setattr(alerts, "RACE", {"start": 5, "t0": time.monotonic() - 10})
    evenements.noter("contact")
    alerts.finish_line(4)
    assert trophees.stats()["propres"] == 2


def test_page(data):
    _debrief(data, "2026-11-02_10h00_Fuji_course", "Fuji Speedway", "course", [_lap(101.0), _lap(98.0), _lap(99.0)], start=10, end=1)
    html = trophees.page()
    assert "TROPHÉES" in html and "Remontada" in html and "/ 57" in html and "Rookie" in html


def test_meme_liste_que_le_site():
    """site/public/trophees-liste.js (vérification sur le site, rôles Discord) doit garder les mêmes trophées et paliers."""
    import re
    from pathlib import Path

    js = (Path(__file__).resolve().parents[1] / "site" / "public" / "trophees-liste.js").read_text(encoding="utf-8")
    site = [
        (m[0], m[1], tuple(int(x) for x in m[2].split(",")))
        for m in re.findall(r'id: "(\w+)", icone: "([^"]+)", seuils: \[([\d, ]+)\]', js)
    ]
    assert site == [(t, i, lv) for t, i, lv in trophees.TROPHIES]
    paliers = [(int(n), nom) for n, nom in re.findall(r'\{ n: (\d+), nom: "([^"]+)" \}', js)]
    assert paliers == trophees.ROLES


def test_debrief_relu_seulement_s_il_change(data, monkeypatch):
    _debrief(data, "2026-11-02_10h00_Fuji_course", "Fuji Speedway", "course", [_lap(101.0), _lap(98.0), _lap(99.0)], start=10, end=1)
    _debrief(data, "2026-11-03_10h00_Monza_essais", "Monza", "essais", [_lap(110.0)])
    lus = []
    vrai = trophees._summary
    monkeypatch.setattr(trophees, "_summary", lambda f: lus.append(f.name) or vrai(f))
    assert trophees.stats()["victoires"] == 1
    assert sorted(lus) == ["2026-11-02_10h00_Fuji_course.json", "2026-11-03_10h00_Monza_essais.json"]
    lus.clear()
    _debrief(data, "2026-11-04_10h00_Spa_course", "Spa", "course", [_lap(140.0)] * 3, start=2, end=1)
    assert trophees.stats()["victoires"] == 2
    assert lus == ["2026-11-04_10h00_Spa_course.json"]  # les deux autres ne sont pas relus


def test_damier_previent_une_fois(tmp_path, monkeypatch):
    """Au damier d'une course, debrief.END_HOOKS est appelé une fois (app.py : les trophées repartent au site)."""
    import debrief
    from telemetry import Snapshot

    monkeypatch.setattr(debrief, "DIR", tmp_path)
    monkeypatch.setattr("share.webhook", lambda: None)
    appels = []
    monkeypatch.setattr(debrief, "END_HOOKS", [lambda: appels.append(1)])

    def snap(**kw):
        s = Snapshot()
        s.on_track, s.track, s.car, s.session, s.session_code = True, "Fuji Speedway", "Oreca 07", "course", 10
        for k, v in kw.items():
            setattr(s, k, v)
        return s

    r = debrief.Recorder()
    for lap in range(4):
        r.update(snap(laps_done=lap, last_lap=98.0 if lap else None, fuel=50.0), None, None, None)
    assert appels == []
    r.update(snap(laps_done=4, last_lap=98.5, fuel=48.0, finish_status=1), None, None, None)
    r.update(snap(laps_done=4, last_lap=98.5, fuel=48.0, finish_status=1), None, None, None)
    assert appels == [1]


def test_defi_de_la_semaine_garde_le_meilleur(data):
    """25/12 : trophée « Défi de la semaine » (1 participé, 2 podium, 3 victoire), lu sur le site ; ne redescend jamais."""
    trophees.set_best("defi", 2)
    trophees.set_best("defi", 1)
    assert trophees.stats()["defi"] == 2
    d = {t["id"]: t for t in trophees.compute()["items"]}
    assert d["defi"]["level"] == 2
