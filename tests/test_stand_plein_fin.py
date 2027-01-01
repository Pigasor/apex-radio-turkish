"""20/12 (Laurent, 6 h) : à l'entrée des stands, 28,6 tours à faire pour un plein de 28,8 tours.
Apex avait annoncé 74 litres, puis réglé le menu sur 41 litres (deux relais de 14 tours)."""

from types import SimpleNamespace

from strategy import Engineer, Plan


def _pit(laps, fuel=3.0):
    e = Engineer()
    s = SimpleNamespace(fuel_capacity=75.0, fuel=fuel, energy=None)
    p = Plan()
    p.laps_to_finish = laps
    e._pit_now(s, p, 2.6, None)
    return p


def test_un_plein_suffit_on_fait_le_plein():
    p = _pit(28.6)
    assert p.fuel_total == 75.0


def test_deux_relais_on_partage():
    p = _pit(40.0)
    assert 50 < p.fuel_total < 60  # 2 relais de 20 tours : pas le plein complet
