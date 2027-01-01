"""RaceRoom : structures générées depuis r3e.h et conversion vers le Snapshot d'Apex (sans le jeu)."""

import ctypes as C

import raceroom
from raceroom import R


def test_structures_et_noms():
    assert R.R3E_VERSION_MAJOR == 3
    assert C.sizeof(R.r3e_driver_data) > 200 and C.sizeof(R.r3e_shared) > 40000
    assert raceroom.class_name(-1) == "RaceRoom" and raceroom.car_name(-1) == ""
    assert raceroom.sectors_from([30.0, 65.0, 100.0]) == [30.0, 35.0, 35.0]
    assert raceroom.sectors_from([-1, -1, -1]) is None


def _fake():
    sm = R.r3e_shared()
    sm.version_major, sm.num_cars, sm.session_type, sm.session_phase = 3, 2, 2, 5
    sm.track_name[: len(b"Spa")] = list(b"Spa")
    sm.layout_name[: len(b"Grand Prix")] = list(b"Grand Prix")
    sm.layout_length, sm.lap_distance_fraction, sm.completed_laps = 7000.0, 0.5, 3
    sm.lap_time_previous_self, sm.lap_time_best_self, sm.lap_time_current_self = 140.0, 139.0, 70.0
    sm.position = sm.position_class = 2
    sm.fuel_left, sm.fuel_capacity = 50.0, 100.0
    sm.virtual_energy_capacity, sm.virtual_energy_left = -1.0, -1.0
    sm.session_length_format, sm.session_time_remaining, sm.session_time_duration = 0, 1200.0, 1800.0
    sm.car_damage.aerodynamics, sm.car_damage.suspension = 1.0, 1.0
    sm.tire_wear[:] = [0.9, 0.9, 0.8, 0.8]
    sm.vehicle_info.slot_id = 7
    sm.player.game_simulation_time, sm.player.game_simulation_ticks = 500.0, 1
    for i, (slot, place, frac) in enumerate([(7, 2, 0.5), (8, 1, 0.55)]):
        d = sm.all_drivers_data_1[i]
        d.driver_info.slot_id, d.place, d.place_class, d.lap_distance_fraction, d.completed_laps = slot, place, place, frac, 3
        d.position.x, d.position.z = float(i * 10), 0.0
    sm.time_delta_front = 7.0
    return sm


def test_lecture_d_une_course(monkeypatch):
    src = raceroom.R3ESource()
    sm = _fake()
    monkeypatch.setattr(src, "_get", lambda: sm)
    monkeypatch.setattr(src, "alive", lambda: True)
    s = src.read()
    assert s.game == "r3e" and s.on_track and s.track == "Spa Grand Prix (R3E)"
    assert s.session == "course" and s.time_left == 1200.0 and s.race_min_known == 30
    assert s.laps_done == 3 and s.lap_frac == 0.5 and s.last_lap == 140.0 and s.best_lap == 139.0
    assert s.fuel == 50.0 and s.energy is None and abs(s.tyre_wear[2] - 0.8) < 1e-6
    assert s.dents == [0] * 8 and s.gap_ahead == 7.0
    assert len(s.cars) == 2 and s.ahead and s.ahead["place"] == 1
    assert s.gap_class_ahead and abs(s.gap_class_ahead - 0.05 * 139.0) < 0.01
    sp = src.spot_sample()
    assert sp["me"] == (0.0, 0.0) and sp["others"] == [(10.0, 0.0)] and "me_yaw" in sp
    fs = src.fast_sample()
    assert fs["lap"] == 3 and fs["f"] == 0.5


def test_premier_tour_ecart_estime_et_formation(monkeypatch):
    src = raceroom.R3ESource()
    sm = _fake()
    sm.lap_time_previous_self = sm.lap_time_best_self = -1.0
    sm.lap_time_current_self, sm.lap_distance_fraction = 70.0, 0.5
    sm.session_phase, sm.current_lap_valid = 4, 0  # tour de formation
    monkeypatch.setattr(src, "_get", lambda: sm)
    monkeypatch.setattr(src, "alive", lambda: True)
    s = src.read()
    assert not s.lap_invalid
    assert s.gap_class_ahead and abs(s.gap_class_ahead - 0.05 * 140.0) < 0.1


def test_categorie_p1_pas_une_position():
    from alerts import car_sentence

    t = car_sentence("P1", "DMD P20")
    assert "catégorie P1" in t and "DMD P20" in t
