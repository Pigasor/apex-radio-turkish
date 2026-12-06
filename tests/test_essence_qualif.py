"""Atelier setup : essence de départ du fichier Qualif (durée ou tours lancés), sans toucher à celle de la course."""

import i18n
import tactics


def _t():
    i18n.set_lang("fr")
    t = tactics.FuelBook.__new__(tactics.FuelBook)
    t.data = {"Fuji": {"fpl": 1.4, "avg": 92.0, "cap": 75}}
    t._save = lambda: None
    return t


def test_tours_lances():
    t = _t()
    t.set_race("Fuji", None, 6, mode="Qualif")
    f = t.suggest("Fuji", "Qualif")
    assert f["laps"] == 8 and f["litres"] == 12  # (6 + 2 + 0,5) × 1,4 = 11,9 -> 12
    assert "lancés" in f["why"]


def test_duree_qualif_sans_ecraser_la_course():
    t = _t()
    t.set_race("Fuji", 60, None)  # course : 60 min
    t.set_race("Fuji", 15, None, mode="Qualif")
    q, c = t.suggest("Fuji", "Qualif"), t.suggest("Fuji", "Course")
    assert q["race_min"] == 15 and c["race_min"] == 60
    assert q["laps"] == 10  # 15 min à 1:32 -> 10 tours, sortie et rentrée comprises
    assert q["litres"] == 15  # (10 + 0,5) × 1,4 = 14,7 -> 15
    assert c["litres"] > q["litres"]


def test_conso_pas_mesuree():
    t = _t()
    t.data["Fuji"].pop("fpl")
    assert t.suggest("Fuji", "Qualif")["litres"] is None
