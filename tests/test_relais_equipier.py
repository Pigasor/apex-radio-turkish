"""20/12 (Laurent et Paul, 6 h à Watkins Glen, 1 plein par relais, Paul fait les deux premiers relais) :
l'Apex de chacun ratait les relais roulés par l'autre, comptait deux fois le changement de pilote, et toutes
les annonces de pilote étaient décalées. Maintenant les relais de l'équipier sont comptés, et Apex se recale."""

from types import SimpleNamespace as NS

import relais

DRIVERS = ["PAUL Personne", "lolotuner"]
PLAN = ["PAUL Personne", "PAUL Personne", "", "lolotuner", "", "PAUL Personne", "", "lolotuner"]


def _relay(tmp_path, monkeypatch):
    monkeypatch.setattr(relais, "CFG", tmp_path / "relais.json")
    r = relais.Relay()
    r.cfg = relais.save(
        relais.clean({**relais.DEFAULT, "on": True, "drivers": DRIVERS, "tanks": 1, "mode": "pleins", "stint_drivers": PLAN})
    )
    return r


def _watch(el, stops, driver, pits=False):
    """Instantané quand c'est l'équipier qui roule (mode équipier) : seulement la voiture d'équipe."""
    tm = dict(session="course", track="Watkins Glen", elapsed=el, stops=stops, driver=driver, pits=pits, phase=5, laps=10)
    tm["time_left"] = 6 * 3600 - el
    return NS(session="", on_track=False, done=False, team=tm)


def _drive(el, stops, driver, in_pits=False):
    return NS(
        session="course",
        done=False,
        on_track=True,
        team=None,
        track="Watkins Glen",
        session_code=10,
        game_phase=5,
        laps_done=int(el // 100),
        elapsed=el,
        pit_stops=stops,
        driver=driver,
        time_left=6 * 3600 - el,
        in_pits=in_pits,
        lap_frac=0.5,
        last_lap=100.0,
        best_lap=100.0,
        fuel_capacity=75.0,
        tod=None,
    )


def _plan():
    return NS(avg_lap=100.0, fuel_per_lap=2.6, ready=True, stops_needed=5, laps_until_box=10)


def test_course_vue_par_laurent(tmp_path, monkeypatch):
    r = _relay(tmp_path, monkeypatch)
    said = []
    say = lambda _k, txt, **kw: said.append(txt)  # noqa: E731
    r.update(_watch(0, 0, "PAUL Personne"), _plan(), say)  # feu vert, Paul au volant
    assert r.done == 0 and DRIVERS[r.cur] == "PAUL Personne"
    r.update(_watch(3000, 1, "PAUL Personne"), _plan(), say)  # Paul s'arrête et repart pour un relais
    assert r.done == 1
    # changement de pilote : Laurent monte. Le jeu bascule entre les deux voitures, nom et arrêt arrivent à part
    r.update(_watch(6000, 2, "PAUL Personne", pits=True), _plan(), say)
    assert r.done == 2
    for el in (6003, 6006, 6009):
        r.update(_drive(el, 2, "lolotuner", in_pits=True), _plan(), say)
        r.update(_watch(el + 1, 2, "PAUL Personne", pits=True), _plan(), say)
    r.update(_drive(6100, 2, "lolotuner"), _plan(), say)
    r.update(_drive(6200, 2, "lolotuner"), _plan(), say)
    assert r.done == 2 and DRIVERS[r.cur] == "lolotuner"  # relais 3, pas 4
    assert not [t for t in said if "Relais 4" in t]
    # le relais d'après est encore pour Laurent (planning) : Apex ne doit pas annoncer Paul
    assert r._nxt(relais.names(r.cfg)) == "lolotuner"


def test_recalage_si_un_relais_a_ete_rate(tmp_path, monkeypatch):
    r = _relay(tmp_path, monkeypatch)
    said = []
    say = lambda _k, txt, **kw: said.append(txt)  # noqa: E731
    r.update(_drive(0, 0, "PAUL Personne"), _plan(), say)  # feu vert
    r.seen.add(1)  # les deux pilotes ont déjà roulé
    r.done, r.cur = 4, 1  # compteur décalé (relais raté) : Apex croit que Laurent roule le relais 5
    r.update(_drive(100, 4, "PAUL Personne"), _plan(), say)
    assert r.done == 4  # on attend un peu avant de corriger
    r.update(_drive(130, 4, "PAUL Personne"), _plan(), say)
    assert DRIVERS[r.cur] == "PAUL Personne" and r.done == 4  # 4 arrêts faits : relais 5, prévu pour Paul
    assert any("Je recale le planning" in t for t in said)


def test_apex_lance_en_pleine_course(tmp_path, monkeypatch):
    r = _relay(tmp_path, monkeypatch)
    said = []
    say = lambda _k, txt, **kw: said.append(txt)  # noqa: E731
    # Laurent ouvre Apex en montant dans la voiture, après les deux relais de Paul
    r.update(_drive(6100, 2, "lolotuner"), _plan(), say)
    assert r.done == 2 and DRIVERS[r.cur] == "lolotuner"


def test_nom_du_jeu_jamais_change(tmp_path, monkeypatch):
    """Hors ligne, le nom dans le jeu reste le même : Apex suit le planning, il ne se « recale » pas dessus."""
    r = _relay(tmp_path, monkeypatch)
    say = lambda *a, **k: None  # noqa: E731
    r.update(_drive(0, 0, "lolotuner"), _plan(), say)
    r.done, r.cur = 1, 0
    for el in (100, 200, 300):
        r.update(_drive(el, 1, "lolotuner"), _plan(), say)
    assert r.done == 1 and r.cur == 0
