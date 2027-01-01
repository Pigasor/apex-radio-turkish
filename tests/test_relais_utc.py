"""Heure de départ lue sur Race Control (UTC) → heure de chez le joueur."""

import datetime as dt

import relais

PARIS_HIVER = dt.timezone(dt.timedelta(hours=1))
PARIS_ETE = dt.timezone(dt.timedelta(hours=2))


def test_from_utc_hiver():
    assert relais.from_utc("2026-12-20", "09:00", PARIS_HIVER) == ("2026-12-20", "10:00")


def test_from_utc_ete():
    assert relais.from_utc("2026-06-13", "14:00", PARIS_ETE) == ("2026-06-13", "16:00")


def test_from_utc_change_de_jour():
    assert relais.from_utc("2026-12-20", "23:30", PARIS_HIVER) == ("2026-12-21", "00:30")


def test_from_utc_heure_invalide():
    assert relais.from_utc("2026-12-20", "", PARIS_HIVER) == ("2026-12-20", "")


def test_clean_convertit_une_seule_fois(monkeypatch):
    monkeypatch.setattr(relais, "from_utc", lambda d, s, tz=None: ("2026-12-20", "10:00"))
    c = relais.clean({"date": "2026-12-20", "start": "09:00", "start_utc": True, "drivers": ["A", "B"]})
    assert c["start"] == "10:00" and "start_utc" not in c
    assert relais.clean(c)["start"] == "10:00"  # déjà à l'heure locale : on ne recompte pas
