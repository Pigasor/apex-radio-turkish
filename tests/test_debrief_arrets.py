"""Débrief : les arrêts au stand sont comptés même quand le jeu ne donne pas de temps aux tours
d'entrée et de sortie des stands (retour d'un pilote, 19/12 : 2 arrêts avec plein, débrief « 0 arrêt »,
tours 9-10 et 38-39 absents du fichier)."""

import debrief
from telemetry import Snapshot


def _snap(**kw):
    s = Snapshot()
    s.on_track, s.track, s.car, s.session, s.session_code = True, "Watkins Glen", "Oreca 07", "essais", 1
    for k, v in kw.items():
        setattr(s, k, v)
    return s


def _seance(tmp_path, monkeypatch, arrets=(9, 38), voie=False, compteur=False, tours=45):
    """Une séance : à chaque arrêt, tour d'entrée et de sortie sans temps (last_lap None) et plein."""
    monkeypatch.setattr(debrief, "DIR", tmp_path)
    r = debrief.Recorder()
    fuel, laps, el, stops = 70.0, 0, 100.0, 0
    for lap in range(1, tours + 1):
        au_stand = lap in arrets or lap - 1 in arrets  # tour d'entrée et tour de sortie
        for k in range(20):
            el += 5
            if lap in arrets and k >= 15:  # à l'arrêt : le plein monte petit à petit
                fuel = min(70.0, fuel + 4.0)
                if k == 15:
                    stops += 1 if compteur else 0
            else:
                fuel -= 0.125
            dans_voie = voie and ((lap in arrets and k >= 14) or (lap - 1 in arrets and k <= 2))
            r.update(_snap(laps_done=laps, fuel=fuel, pit_stops=stops, in_pits=dans_voie, elapsed=el), None, None, None)
        laps += 1
        last = None if au_stand else 98.0
        r.update(_snap(laps_done=laps, last_lap=last, fuel=fuel, pit_stops=stops, in_pits=False, elapsed=el), None, None, None)
    return r.data


def test_arrets_comptes_sans_tours_chronometres(tmp_path, monkeypatch):
    d = _seance(tmp_path, monkeypatch)
    assert debrief.stop_count(d) == 2
    assert "2 arrêt" in debrief.summary_text(d) or "2 stop" in debrief.summary_text(d)


def test_voie_des_stands_un_seul_arret_par_visite(tmp_path, monkeypatch):
    d = _seance(tmp_path, monkeypatch, voie=True)
    assert debrief.stop_count(d) == 2


def test_compteur_du_jeu(tmp_path, monkeypatch):
    d = _seance(tmp_path, monkeypatch, compteur=True)
    assert debrief.stop_count(d) == 2


def test_pas_d_arret(tmp_path, monkeypatch):
    d = _seance(tmp_path, monkeypatch, arrets=(), tours=20)
    assert debrief.stop_count(d) == 0


def test_ancien_debrief_sans_compteur():
    d = {"laps": [{"pit": True}, {"pit": False}, {"pit": True}]}
    assert debrief.stop_count(d) == 2


def test_tours_sans_temps_gardes(tmp_path, monkeypatch):
    d = _seance(tmp_path, monkeypatch)
    l9 = next(l for l in d["laps"] if l["n"] == 9)
    assert l9["time"] is None and not l9["valid"] and l9["pit"]
    html = debrief.render(d)
    assert "stand" in html or "pit" in html
    # les moyennes et le meilleur tour ne comptent que les tours chronométrés
    assert "1:38.000" in html
