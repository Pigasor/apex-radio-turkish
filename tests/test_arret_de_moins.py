"""13/12, Watkins 2 h 24 en LMP2 : 2 arrêts possibles en économisant ~0,1 L par tour (un coéquipier l'a fait).
Apex visait 3 arrêts à 55 L ; maintenant il vise l'arrêt de moins et fait le plein."""

import i18n
from strategy import Engineer
from telemetry import Snapshot


def _run(fuel=75.0, laps_done=1, time_left=143 * 60, fpl=2.72, no_save=False):
    i18n.set_lang("fr")
    e = Engineer()
    said = []
    e.on_say = lambda t, u: said.append(t)
    e._per_lap = lambda attr, safe=False: fpl if attr == "fuel" else None
    e._avg_lap = lambda: 101.7
    e.no_save_strategy = no_save
    s = Snapshot()
    s.on_track, s.session, s.game_phase = True, "course", 5
    s.fuel, s.fuel_capacity, s.laps_done, s.lap_frac, s.time_left = fuel, 75.0, laps_done, 0.1, time_left
    s.last_lap = s.best_lap = 101.7
    s.elapsed = 500.0
    p = e.update(s)
    return p, said


def test_vise_2_arrets_avec_le_plein():
    p, said = _run()
    assert p.fewer_stops and p.stops_needed == 2
    assert p.fuel_total >= 74  # plein au 1er arrêt
    assert any("On vise 2 arrêts au lieu de 3" in t for t in said)


def test_trop_d_economie_on_garde_3_arrets():
    p, said = _run(fpl=2.9)
    assert not p.fewer_stops and p.stops_needed == 3


def test_option_pour_ne_pas_viser():
    p, said = _run(no_save=True)
    assert not p.fewer_stops and p.stops_needed == 3


def test_briefing_annonce_l_arret_de_moins():
    import tactics

    i18n.set_lang("fr")
    t = tactics.FuelBook.__new__(tactics.FuelBook)
    s = Snapshot()
    s.session, s.time_left, s.max_laps, s.game_phase = "course", 120.0, None, 3
    t.need = lambda s: {"laps": 85, "stop": True, "litres": 234, "cap": 75.0, "energy": None}
    t._mine = lambda s: {"race_min": 144, "fpl": 2.72, "avg": 101.7}
    t.weather = None
    out = t.briefing(s)
    assert "On vise 2 arrêts" in out and "3 arrêts prévus" not in out


def _cmd(text, **kw):
    import questions as q

    p, _ = _run(**kw)
    e = Engineer()
    q.ENG = e
    out = q.strategy_command(q._norm(text), None, p)
    return out, e, p


def test_voix_on_pousse():
    out, e, p = _cmd("on pousse, pas d'économie")
    assert e.save_mode is False and "3 arrêts" in out


def test_voix_on_economise_quand_apex_ne_l_a_pas_choisi():
    out, e, p = _cmd("on économise", fpl=2.85)  # économie > 6 % : Apex ne la choisit pas seul
    assert e.save_mode is True and "on vise 2 arrêts" in out


def test_voix_on_fait_n_arrets_et_auto():
    out, e, _ = _cmd("on fait 3 arrêts")
    assert e.save_mode is False
    out, e, _ = _cmd("on fait deux arrêts")
    assert "déjà le plan" in out
    out, e, _ = _cmd("stratégie automatique")
    assert e.save_mode is None
    out, e, _ = _cmd("un arrêt de moins", fpl=2.85)
    assert e.save_mode is True


def test_mode_economie_applique_au_plan():
    i18n.set_lang("fr")
    e = Engineer()
    e.save_mode = True
    e.on_say = lambda t, u: None
    e._per_lap = lambda attr, safe=False: 2.85 if attr == "fuel" else None
    e._avg_lap = lambda: 101.7
    s = Snapshot()
    s.on_track, s.session, s.game_phase = True, "course", 5
    s.fuel, s.fuel_capacity, s.laps_done, s.lap_frac, s.time_left = 75.0, 75.0, 1, 0.1, 143 * 60
    s.last_lap = s.best_lap = 101.7
    s.elapsed = 500.0
    p = e.update(s)
    assert p.fewer_stops and p.stops_needed == 2
