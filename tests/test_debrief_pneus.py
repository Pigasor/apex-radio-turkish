"""Débrief : usure, températures, pressions et freins gardés tour par tour (demande d'un pilote d'endurance, 18/12)."""

import debrief
from telemetry import Snapshot


def _snap(**kw):
    s = Snapshot()
    s.on_track, s.track, s.car, s.session, s.session_code = True, "Watkins Glen", "Oreca 07", "course", 10
    for k, v in kw.items():
        setattr(s, k, v)
    return s


def _roule(tmp_path, monkeypatch, wear_par_tour=0.02):
    monkeypatch.setattr(debrief, "DIR", tmp_path)
    r = debrief.Recorder()
    wear, laps = 1.0, 0
    for lap in range(1, 6):
        pit = lap == 3
        for k in range(10):  # mesures pendant le tour
            t = 85 + k  # le pneu chauffe pendant le tour
            r.update(
                _snap(
                    laps_done=laps,
                    tyre_temp=[t, t + 2, t - 3, t - 1],
                    tyre_pressure=[180, 181, 175, 176],
                    brake_temp=[400 + k, 410, 300, 310],
                    tyre_wear=[wear] * 4,
                    in_pits=pit and k > 7,
                    tyre_opt=90,
                ),
                None,
                None,
                None,
            )
        wear = 1.0 if pit else wear - wear_par_tour
        laps += 1
        r.update(_snap(laps_done=laps, last_lap=96.0 + lap / 10, tyre_wear=[wear] * 4, tyre_opt=90, in_pits=pit), None, None, None)
    return r.data


def test_pneus_gardes_tour_par_tour(tmp_path, monkeypatch):
    d = _roule(tmp_path, monkeypatch)
    ty = d["laps"][0]["ty"]
    assert ty["wear"] == [98.0] * 4
    assert ty["t"][0] == 90 and ty["tmax"][0] == 94  # moyenne et maximum du tour
    assert ty["p"] == [180.0, 181.0, 175.0, 176.0] and ty["bmax"][0] == 409
    assert d["laps"][2]["ty"]["wear"] == [100.0] * 4  # pneus neufs après le stand


def test_page_debrief(tmp_path, monkeypatch):
    h = debrief.render(_roule(tmp_path, monkeypatch))
    assert "Pneus" in h and "Usure par tour" in h and "2.00" in h  # 2 % par tour sur le 1er relais
    assert "Freins max" in h and "Pression" in h


def test_jeu_sans_usure(tmp_path, monkeypatch):
    h = debrief.render(_roule(tmp_path, monkeypatch, wear_par_tour=0.0))
    assert "ne donne pas l'usure" in h and "Usure (% restant)" not in h


def test_anciens_debriefs_sans_pneus():
    assert debrief.tyres_html({"laps": [{"n": 1, "time": 96.0, "valid": True, "pit": False}]}) == ""


def test_releve_tous_les_10_tours():
    laps = [
        {"n": n, "time": 96.0, "valid": True, "pit": n == 23, "ty": {"wear": [100 - n] * 4, "t": [90] * 4, "tmax": [95] * 4}}
        for n in range(1, 41)
    ]
    laps[23]["ty"]["wear"] = [100.0] * 4  # pneus neufs au tour 24
    h = debrief.tyres_html({"laps": laps})
    import re

    tours = [int(x) for x in re.findall(r"<tr class=''><td>(\d+)", h)]
    assert 10 in tours and 20 in tours and 23 in tours and 40 in tours and 5 not in tours
    assert "Un relevé tous les 10 tours" in h
