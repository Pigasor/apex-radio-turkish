"""Overlays en jeu (étape 1) : réglages, phrase radio affichée, données des petites pages."""

from types import SimpleNamespace as NS

import overlays


def test_reglages_bornes():
    c = overlays.clean({"radio": 1, "scale": 9, "alpha": 0.1, "hold": -3, "pos": {"delta": [10, "20"], "x": [1, 2]}})
    assert c["radio"] is True and c["delta"] is False
    assert c["scale"] == 1.0 and c["alpha"] == 0.4 and c["hold"] == 10
    assert c["sizes"]["delta"] == 1.6  # l'ancienne taille générale (bornée à 1.6) passe sur chaque bloc
    assert c["pos"] == {"delta": [10, 20]}


def test_derniere_phrase():
    radio = [
        {"text": "Toi : essence ?", "me": True, "w": 100.0},
        {"text": "Arrêt dans 3 tours.", "urgent": False, "w": 98.0},
    ]
    r = overlays.last_radio(radio, 100.0, 10)
    assert r == {"text": "Arrêt dans 3 tours.", "urgent": False, "age": 2}
    assert overlays.last_radio(radio, 200.0, 10) is None  # trop vieille
    assert overlays.last_radio(radio, 200.0, 0)["text"] == "Arrêt dans 3 tours."  # « toujours »
    assert overlays.last_radio([], 1.0, 10) is None


def test_donnees():
    snap = NS(on_track=True, lap_time=61.2, best_lap=92.6, last_lap=93.1)
    d = overlays.data(snap, {"delta": -0.21, "delta_ref": "best"}, [], overlays.DEFAULT, now=5.0)
    assert d["delta"] == -0.21 and d["cur"] == 61.2 and d["best"] == 92.6 and d["radio"] is None


def test_relatif():
    cars = [
        {"me": True, "f": 0.50, "laps": 10.50, "p": 8, "name": "Moi", "cls": "GT3"},
        {"f": 0.52, "laps": 10.52, "p": 7, "name": "Devant", "cls": "GT3"},
        {"f": 0.60, "laps": 10.60, "p": 6, "name": "Loin devant", "cls": "GT3"},
        {"f": 0.45, "laps": 11.45, "p": 2, "name": "Hyper", "cls": "Hypercar"},  # juste derrière, un tour d'avance
        {"f": 0.49, "laps": 10.49, "p": 9, "name": "Derrière", "cls": "GT3"},
        {"f": 0.51, "laps": 10.51, "p": 5, "name": "Au stand", "cls": "GT3", "pits": True},
    ]
    rows = overlays.relative(NS(cars=cars, best_lap=100.0, last_lap=None))
    assert [r["name"] for r in rows] == ["Loin devant", "Devant", "Moi", "Derrière", "Hyper"]
    assert rows[1]["gap"] == -2.0 and rows[3]["gap"] == 1.0
    assert rows[4]["lap"] == 1  # il va te prendre un tour


def test_essence():
    snap = NS(fuel=38.44, fuel_capacity=75.0, energy=None)
    f = overlays.fuel(snap, {"fuel_per_lap": 3.1, "range_laps": 12.4, "box_lap": 24, "stops_needed": 1})
    assert f["fuel"] == 38.4 and f["pct"] == 51 and f["box"] == 24 and f["energy"] is None


def test_taille_par_bloc():
    c = overlays.clean({"scale": 1.2, "sizes": {"delta": 1.5, "radio": 9, "x": 2}})
    assert c["sizes"]["delta"] == 1.8 and c["sizes"]["radio"] == 2.5 and c["sizes"]["essence"] == 1.2
    assert overlays.block_scale(c, "delta") == 1.8 and overlays.block_scale(c, "essence") == 1.2
    m = overlays.Overlays("http://x", c, lambda cfg: None, lambda: (None, []))
    m.zoom("delta", 1)  # hors « mode déplacer » : rien
    assert m.cfg["sizes"]["delta"] == 1.8
    m.moving = True
    m.zoom("delta", 1)
    m.zoom("essence", -1)
    assert m.cfg["sizes"]["delta"] == 1.9 and m.cfg["sizes"]["essence"] == 1.1


def test_classement_multiclasse():
    cars = [{"p": i, "cls": "Hypercar", "name": f"H{i}"} for i in range(1, 6)]
    cars += [{"p": 5 + i, "cls": "GT3", "name": f"G{i}", "me": i == 6} for i in range(1, 10)]
    snap = NS(cars=cars, rivals=[{"name": "G5", "gap": 1.2}, {"name": "G7", "gap": -0.8}])
    st = overlays.standings(snap)
    assert [g["cls"] for g in st] == ["Hypercar", "GT3"]
    assert [r["cp"] for r in st[0]["rows"]] == [1, 2, 3]
    gt3 = st[1]["rows"]
    assert [r.get("cp") for r in gt3] == [1, 2, 3, None, 5, 6, 7]  # ··· entre P3 et P5
    assert gt3[4]["gap"] == 1.2 and gt3[5]["me"] and gt3[6]["gap"] == -0.8


def test_compteur_et_pneus():
    snap = NS(
        gear=4,
        speed=50.0,
        limiter=False,
        car_state={"rpm": 7000, "rpm_max": 9000, "thr": 1.0, "brk": 0.0, "tc": 3},
        tyre_temp=[80.4, 85, 90, 95],
        tyre_wear=[0.9, 0.9, 0.85, 0.8],
        tyre_opt=88,
    )
    d = overlays.dash(snap)
    assert d["gear"] == 4 and d["kmh"] == 180 and d["rpm_max"] == 9000 and d["abs"] is None
    t = overlays.tyres(snap)
    assert t["temp"][0] == 80 and t["wear"][3] == 80 and t["opt"] == 88


def test_compteur_rapide():
    d = overlays.dash_fast({"kmh": 100, "thr": 0.0, "tc": 3}, {"speed": 50.0, "thr": 0.734, "brk": 0.0, "gear": 5, "rpm": 7123.4})
    assert d == {"kmh": 180, "thr": 0.73, "brk": 0.0, "gear": 5, "rpm": 7123, "tc": 3}


def test_tyres_zones_and_pressure():
    from types import SimpleNamespace

    import overlays

    snap = SimpleNamespace(
        tyre_temp=[88, 96, 79, 104],
        tyre_zones=[[85, 88, 91], [99, 96, 92], [74, 79, 82], [101, 104, 110]],
        tyre_wear=[0.94, 0.91, 0.63, 0.27],
        tyre_pressure=[176.2, 178, 170, 0],
        tyre_opt=90,
    )
    t = overlays.tyres(snap)
    assert t["zones"][3] == [101, 104, 110]
    assert t["press"] == [176, 178, 170, None]
    assert t["wear"][3] == 27
    # jeu sans zones (AC EVO, AMS2) : la même température sur les 3 zones
    t = overlays.tyres(SimpleNamespace(tyre_temp=[80, 80, 80, 80]))
    assert t["zones"][0] == [80, 80, 80]


def test_old_global_size_moves_to_each_block():
    c = overlays.clean({"scale": 1.4, "sizes": {"compteur": 1.1}})
    assert c["scale"] == 1.0
    assert c["sizes"]["compteur"] == 1.54 and c["sizes"]["pneus"] == 1.4
    assert overlays.clean(c)["sizes"] == c["sizes"]  # une fois enregistré, plus rien ne bouge


def test_inputs_et_usure_absente():
    from types import SimpleNamespace

    snap = SimpleNamespace(car_state={"thr": 0.5, "brk": 0.0}, gear=3)
    d = overlays.inputs(snap)
    assert d["thr"] == 0.5 and d["steer"] == 0.0
    f = overlays.inputs_fast(d, {"thr": 1.0, "brk": 0.2, "steer": -2.0, "gear": 4})
    assert f["thr"] == 1.0 and f["brk"] == 0.2 and f["steer"] == -1.0 and f["gear"] == 4
    acc = SimpleNamespace(game="acc", tyre_temp=[80] * 4, tyre_wear=[1.0] * 4, tyre_pressure=[180] * 4, brake_temp=[400, 410, 300, None])
    t = overlays.tyres(acc)
    assert t["wear"] == [None] * 4 and t["brake"] == [400, 410, 300, None]
    assert overlays.tyres(SimpleNamespace(game="lmu", tyre_wear=[0.9] * 4))["wear"] == [90] * 4


def test_relatif_suit_les_temps_de_passage():
    """20/12 (Laurent) : écarts différents de son dashboard. Avec le tour de référence, l'écart suit la vraie
    vitesse : ici la 1re moitié du tour (lente) prend 70 s, la 2de (rapide) 30 s."""
    ref = [round(i / 100 * 70, 3) for i in range(100)] + [
        round(70 + i / 100 * 30, 3) for i in range(100)
    ]  # temps à l'entrée de chaque case
    me = {"me": True, "f": 0.10, "laps": 3}
    devant = {"f": 0.20, "laps": 3, "name": "lent"}  # 10 % du tour dans la partie lente : 14 s
    derriere = {"f": 0.85, "laps": 2, "name": "rapide"}  # de 0,85 à 0,10 : 0,15 tour rapide + 0,10 lent = 9 + 14 = 23 s
    snap = NS(cars=[me, devant, derriere], best_lap=100.0, last_lap=None)
    rows = {r["name"]: r["gap"] for r in overlays.relative(snap, ref=ref) if not r.get("me")}
    assert rows["lent"] == -14.0 and rows["rapide"] == 23.0
    # sans référence : à vitesse constante, comme avant
    rows = {r["name"]: r["gap"] for r in overlays.relative(snap) if not r.get("me")}
    assert rows["lent"] == -10.0 and rows["rapide"] == 25.0


def test_temps_restant_de_la_seance():
    """20/12 (Laurent) : sans le HUD du jeu, plus de temps restant. Le bloc delta l'affiche."""
    assert overlays.session_left(NS(time_left=3725.4, max_laps=None)) == {"t": 3725, "lap": 1}
    r = overlays.session_left(NS(time_left=1000.0, laps_done=86, session="course", last_lap=100.0))
    assert r == {"t": 1000, "lap": 87, "est": 97}
    assert overlays.session_left(NS(time_left=None, max_laps=30, laps_done=11)) == {"lap": 12, "of": 30}
    assert overlays.session_left(NS(time_left=None, max_laps=None)) is None
    d = overlays.data(NS(time_left=600.0, cars=[], on_track=True), {}, [], {"delta": True})
    assert d["left"]["t"] == 600


def test_pneus_avec_degats():
    """20/12 (Laurent) : voir où la voiture est touchée dans le bloc pneus."""
    t = overlays.tyres(NS(tyre_temp=[80] * 4, dents=[2, 1, 0, 0, 0, 0, 0, 1], flat=[False, False, True, False], wheel_off=[False] * 4))
    # ordre LMU (avant, avant gauche, …, avant droit) -> ordre de l'overlay (avant gauche, avant, avant droit, …)
    assert t["dmg"] == [1, 2, 1, 0, 0, 0, 0, 0] and t["flat"][2] and not any(t["off"])
    t = overlays.tyres(NS(tyre_temp=[80] * 4, dents=[0, 0, 0, 0, 1, 0, 2, 0], part_off=True))
    assert t["dmg"] == [0, 0, 0, 0, 2, 0, 3, 0]  # droite touchée, aileron arrière arraché
    t = overlays.tyres(NS(tyre_temp=[80] * 4))  # jeu sans dégâts : rien de cassé
    assert t["dmg"] == [0] * 8 and t["flat"] == [False] * 4


def test_pneus_suspensions():
    """20/12 (Laurent) : un ressort par coin, coloré selon les dégâts de suspension (LMU)."""
    t = overlays.tyres(NS(tyre_temp=[80] * 4, susp_dmg=[0.0, 0.223, None, 1.4]))
    assert t["susp"] == [0.0, 0.22, None, 1.0]
    assert overlays.tyres(NS(tyre_temp=[80] * 4))["susp"] is None  # jeu sans l'info : pas de ressorts


def test_suspensions_passent_par_le_bloc_degats():
    """21/12 (Laurent) : pas de ressorts en jeu, les suspensions ne sont pas dans « snap » (asdict)."""
    import inspect

    import app

    assert "susp_dmg=(d.get(\"damage\") or {}).get(\"susp\")" in inspect.getsource(app)
