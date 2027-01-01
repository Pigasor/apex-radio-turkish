"""12/12 (Laurent) : en rentrant au stand avant le tour prévu, le menu restait réglé pour l'arrêt prévu (trop peu
d'essence). À l'entrée de la voie des stands, Apex recalcule pour un arrêt maintenant et réajuste le menu."""

from types import SimpleNamespace as NS

import pitmenu
import strategy


def test_essence_pour_un_arret_maintenant():
    eng = NS(_per_lap=lambda attr, safe=False: 2.5 if attr == "fuel" else None, relay_tyres=False)
    s = NS(fuel=20.0, fuel_capacity=75.0, energy=None)
    p = strategy.Plan()
    p.laps_to_finish = 20.0
    strategy.Engineer._pit_now(eng, s, p, 2.5, None)
    # 20 tours à 2,5 l + une demi-tour de marge = 51,25 l dans le réservoir après l'arrêt
    assert abs(p.fuel_total - 51.25) < 0.01 and abs(p.fuel_to_add - 31.25) < 0.01 and p.pit_now
    # assez d'essence : on ne retire rien, on n'ajoute rien
    s.fuel = 60.0
    strategy.Engineer._pit_now(eng, s, p, 2.5, None)
    assert p.fuel_total == 60.0 and p.fuel_to_add == 0


def test_menu_reajuste_a_l_entree_des_stands(monkeypatch):
    crew = pitmenu.PitCrew({"pit_auto": "demande"})
    crew.dumped = True
    calls = []
    monkeypatch.setattr(crew, "prepare", lambda s, p, asked=False, mark_done=True: calls.append(crew.quiet_same))
    s = NS(game="lmu", on_track=True, in_pits=True, session="course", pit_stops=0, game_phase=5)
    p = strategy.Plan()
    p.pit_now = True
    crew.update(s, p)
    crew.update(s, p)  # une seule fois par arrêt
    assert calls == [True]
    crew.mode = "off"
    s.pit_stops = 1
    crew.update(s, p)
    assert calls == [True]  # mode « off » : on ne touche à rien


def test_question_si_je_rentre_maintenant():
    import questions
    from telemetry import Snapshot

    s = Snapshot()
    s.on_track, s.session, s.fuel, s.fuel_capacity = True, "course", 37.0, 75.0
    p = strategy.Plan()
    p.ready, p.fuel_per_lap, p.laps_to_finish, p.stops_needed, p.laps_until_box = True, 2.5, 20.0, 1, 14
    r = questions.answer("Si je vais au stand maintenant, est-ce que je peux finir la course avec l'essence ?", s, p)
    assert r.count("Si tu rentres maintenant") == 1, r
    assert "on met 14 litres" in r and "sans autre arrêt" in r
