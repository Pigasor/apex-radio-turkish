"""Assetto Corsa 1 telemetry conversion helpers."""

from ac1 import _lcr, _lvl, _pct, _session, _tyre_opt, _wear


def test_ac1_percent_and_level_normalization():
    assert _pct(50) == 0.5
    assert _pct(0.5) == 0.5
    assert _pct(-2) == 0
    assert _pct(120) == 1
    assert _lvl(0) == 0
    assert _lvl(40) == 1
    assert _lvl(80) == 2


def test_ac1_session_mapping():
    assert _session(2) == ("course", 10)
    assert _session(1) == ("qualif", 5)
    assert _session(-1)[0] == "essais"


def test_ac1_tyre_temperature_targets():
    assert _tyre_opt("Street", False) == 75
    assert _tyre_opt("Slick", False) == 85
    assert _tyre_opt("Slick", True) == 60


def test_ac1_tyre_wear_is_bounded_and_monotonic():
    fresh = _wear(100)
    worn = _wear(80)
    assert fresh == 1
    assert 0 <= worn < fresh
    assert _wear(-10) >= 0
    assert _wear(150) <= 1


def test_ac1_pneus_ranges_de_gauche_a_droite_comme_lmu():
    """AC1 donne intérieur / milieu / extérieur ; l'analyse des pneus les lit de gauche à droite (comme LMU) :
    roue gauche = extérieur à gauche, roue droite = intérieur à gauche (avant le 24/12 : inversé sur les roues gauches)."""
    inner, mid, outer = [100, 101, 102, 103], [90, 91, 92, 93], [80, 81, 82, 83]
    t = _lcr(inner, mid, outer)
    assert t[0] == [80, 90, 100] and t[1] == [101, 91, 81]
    for i in range(4):  # relu comme behavior._tyres : on retrouve bien l'intérieur et l'extérieur de chaque roue
        out, mi, inn = (t[i][0], t[i][1], t[i][2]) if i % 2 == 0 else (t[i][2], t[i][1], t[i][0])
        assert (inn, mi, out) == (inner[i], mid[i], outer[i])
