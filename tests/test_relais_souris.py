"""Relais de longueurs différentes, réglés à la souris dans la frise : le plan et la radio en course s'y tiennent."""

from types import SimpleNamespace as NS

import relais


def _cfg(**kw):
    return relais.clean({**relais.DEFAULT, "on": True, "drivers": ["Paul", "Laurent"], **kw})


def test_pleins_differents():
    c = _cfg(race_min=360, tanks=2, stint_tanks=[2, 3, 1])
    p = relais.plan(c, 50)  # un plein = 50 min
    assert [(x["start"], x["end"], x["tanks"]) for x in p] == [(0, 100, 2), (100, 250, 3), (250, 300, 1), (300, 360, 2)]
    assert relais.count(c, 50) == 4


def test_pleins_tous_pareils_oublies():
    c = _cfg(tanks=2, stint_tanks=[2, 2, 2])
    assert c["stint_tanks"] == []
    p = relais.plan(c, 50)
    assert [x["end"] for x in p] == [100, 200, 300, 360]  # comme avant


def test_duree_differente_mise_a_echelle():
    c = _cfg(mode="temps", race_min=240, stint_mins=[60, 90, 90])  # total 240
    p = relais.plan(c)
    assert [(x["start"], x["end"]) for x in p] == [(0, 60), (60, 150), (150, 240)]
    # la course passe à 480 min : les proportions restent
    c2 = relais.clean({**c, "race_min": 480})
    assert [x["end"] for x in relais.plan(c2)] == [120, 300, 480]


def _snap(**kw):
    base = dict(
        session="course",
        done=False,
        on_track=True,
        track="Spa",
        session_code=10,
        game_phase=5,
        laps_done=1,
        elapsed=0.0,
        pit_stops=0,
        driver="Paul",
        time_left=240 * 60.0,
        in_pits=False,
        lap_frac=0.5,
        last_lap=120.0,
        best_lap=118.0,
        fuel_capacity=100.0,
        tod=None,
    )
    base.update(kw)
    return NS(**base)


def _plan(**kw):
    base = dict(avg_lap=120.0, fuel_per_lap=4.0, ready=True, stops_needed=3, laps_until_box=10)
    base.update(kw)
    return NS(**base)


def test_temps_cible_selon_la_frise(tmp_path, monkeypatch):
    monkeypatch.setattr(relais, "CFG", tmp_path / "relais.json")
    r = relais.Relay()
    r.cfg = relais.save(_cfg(mode="temps", race_min=240, stint_mins=[60, 90, 90]))
    said = []
    say = lambda _k, txt, **kw: said.append(txt)  # noqa: E731
    r.update(_snap(elapsed=0.0, time_left=240 * 60.0), _plan(), say)  # feu vert
    assert r.n == 3
    assert "le premier d'environ 1 heure" in said[0]
    r.update(_snap(elapsed=600.0, time_left=230 * 60.0), _plan(), say)
    assert abs(r.target - 3600) < 1  # 60 min pour le premier relais, pas 80
    # changement de pilote : le relais suivant prend la moitié du temps qui reste (90 sur 180)
    r.update(_snap(elapsed=3600.0, time_left=180 * 60.0, driver="Laurent"), _plan(), say)
    assert abs(r.target - 90 * 60) < 1


def test_pleins_changement_au_bon_arret(tmp_path, monkeypatch):
    monkeypatch.setattr(relais, "CFG", tmp_path / "relais.json")
    r = relais.Relay()
    r.cfg = relais.save(_cfg(tanks=2, stint_tanks=[1, 3]))
    say = lambda *a, **k: None  # noqa: E731
    r.update(_snap(), _plan(), say)
    r.update(_snap(elapsed=60.0), _plan(), say)
    assert r.pending  # premier relais d'un seul plein : on change au premier arrêt
    r.update(_snap(elapsed=3000.0, pit_stops=1), _plan(), say)  # arrêt fait : relais 2, 3 pleins
    assert r.done == 1 and r._tk() == 3
    r.update(_snap(elapsed=3100.0, pit_stops=1), _plan(), say)
    assert not r.pending
    r.update(_snap(elapsed=6000.0, pit_stops=3), _plan(), say)  # 2 arrêts plus tard : le 3e est le bon
    assert r.pending


def test_heure_en_jeu_dans_le_plan():
    c = _cfg(mode="temps", race_min=240, stint_mins=[60, 90, 90], game_start="14:00", time_scale=4)
    p = relais.plan(c)
    assert (p[0]["game_start"], p[0]["game_end"]) == ("14:00", "18:00")
    assert p[1]["game_end"] == "00:00"  # 150 min x4 = 10 h après 14h


def test_vitesse_du_temps_mesuree_en_course(tmp_path, monkeypatch):
    monkeypatch.setattr(relais, "CFG", tmp_path / "relais.json")
    r = relais.Relay()
    r.cfg = relais.save(_cfg(mode="temps", race_min=240))
    say = lambda *a, **k: None  # noqa: E731
    r.update(_snap(elapsed=100.0, tod=10 * 3600.0), _plan(), say)  # feu vert à 10h00 en jeu
    r.update(_snap(elapsed=160.0, tod=10 * 3600.0 + 120), _plan(), say)
    r.update(_snap(elapsed=760.0, tod=10 * 3600.0 + 120 + 1200), _plan(), say)  # 600 s réelles = 1200 s en jeu
    assert r.cfg["time_scale_real"] == 2
    assert r.cfg["game_start_real"] == "10:00"
    assert relais.plan(r.cfg)[0]["game_start"] == "10:00"


def test_pilote_choisi_par_relais_doubles_relais():
    c = _cfg(mode="temps", race_min=240, stint_min=60, drivers=["Paul", "Laurent"], stint_drivers=["Paul", "Paul", "Laurent", ""])
    p = relais.plan(c)
    assert [x["driver"] for x in p] == ["Paul", "Paul", "Laurent", "Paul"]
    assert p[0].get("chosen") and not p[3].get("chosen")
    assert relais.clean({**c, "stint_drivers": ["Inconnu"]})["stint_drivers"] == []


def test_double_relais_en_course(tmp_path, monkeypatch):
    monkeypatch.setattr(relais, "CFG", tmp_path / "relais.json")
    r = relais.Relay()
    r.cfg = relais.save(_cfg(mode="temps", race_min=240, stint_min=60, stint_drivers=["Paul", "Paul", "Laurent", "Laurent"]))
    said = []
    say = lambda _k, txt, **kw: said.append(txt)  # noqa: E731
    r.update(_snap(elapsed=0.0, time_left=240 * 60.0), _plan(stops_needed=0), say)
    r.update(_snap(elapsed=3300.0, time_left=185 * 60.0), _plan(stops_needed=0), say)  # 5 min avant la fin du relais 1
    assert any("tu enchaînes un autre relais" in x for x in said)
    assert r._nxt(relais.names(r.cfg)) == "Paul"


def test_trains_de_pneus_auto_et_qualif():
    c = _cfg(
        mode="temps", race_min=360, stint_min=45, drivers=["Cédric", "Brice"], tyre_max=3, stint_drivers=["Cédric"] * 4 + ["Brice"] * 2
    )
    p = relais.plan(c)
    tr = [x["train"] for x in p[:6]]
    assert tr == ["T1", "T1", "T1", "T2", "T3", "T3"]  # 3 relais max par train, nouveau train au changement de pilote
    assert (p[3]["train_k"], p[3]["train_n"]) == (1, 1)
    assert relais.new_tyres(p, 1) is None and relais.new_tyres(p, 3) == "new"
    # train des qualifs choisi à la main pour le relais 5 : pneus déjà utilisés
    c2 = relais.clean({**c, "stint_tyres": ["", "", "", "", "Q"]})
    p2 = relais.plan(c2)
    assert p2[4]["train"] == "Q" and relais.new_tyres(p2, 4) == "Q"
    assert p2[5]["train"] == "Q"  # même pilote ensuite : il garde le train des qualifs (2 relais, comme sur la photo)


def test_pas_de_trains_sans_plan_pneus():
    p = relais.plan(_cfg(mode="temps", race_min=120, stint_min=60, tyres=False))
    assert "train" not in p[0]


def test_24h_en_relais_de_45_min():
    """Le planning des 24 h du Mans (Cédric, Brice, Steeve) : 32 relais de 45 min, pas 30 de 48."""
    p = relais.plan(_cfg(mode="temps", race_min=1440, stint_min=45))
    assert len(p) == 32 and p[0]["end"] == 45
