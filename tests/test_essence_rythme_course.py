"""Essence de départ : le rythme et la conso d'une vraie course passent avant ceux des essais."""

import tactics


def _book(tmp_path, monkeypatch, data):
    monkeypatch.setattr(tactics, "FUELBOOK", tmp_path / "fuelbook.json")
    b = tactics.FuelBook()
    b.data = data
    return b


def test_essais_seuls(tmp_path, monkeypatch):
    b = _book(tmp_path, monkeypatch, {"T": {"fpl": 2.0, "avg": 90.0, "cap": 75, "race_min": 30}})
    r = b.suggest("T")
    assert r["laps"] == 20 and r["litres"] == 42  # 30 min / 90 s = 20 tours, (20 + 1) x 2 L


def test_course_prioritaire(tmp_path, monkeypatch):
    # en course : 95 s au tour et 1,9 L -> 19 tours, (19 + 1) x 1,9 = 38 L (au lieu de 42 avec les essais)
    b = _book(tmp_path, monkeypatch, {"T": {"fpl": 2.0, "avg": 90.0, "race_fpl": 1.9, "race_avg": 95.0, "cap": 75, "race_min": 30}})
    r = b.suggest("T")
    assert r["laps"] == 19 and r["litres"] == 38
    assert r["fpl"] == 1.9


def test_qualif_garde_les_essais(tmp_path, monkeypatch):
    b = _book(
        tmp_path,
        monkeypatch,
        {"T": {"fpl": 2.0, "avg": 90.0, "race_fpl": 1.9, "race_avg": 95.0, "cap": 75, "qual_laps": 3}},
    )
    r = b.suggest("T", "Qualif")
    assert r["litres"] == 11  # (3 + 2 + 0,5) x 2 L
