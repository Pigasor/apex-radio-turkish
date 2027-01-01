"""Planning des relais : il se coupe tout seul à la fin de l'endurance, ou quand la date de l'épreuve est passée."""

import datetime as dt
from types import SimpleNamespace as NS

import relais


def test_date_passee():
    today = dt.date(2026, 12, 7)
    assert relais.expired({"on": True, "date": "2026-12-05"}, today)
    assert not relais.expired({"on": True, "date": "2026-12-06"}, today)  # course de nuit : la veille compte encore
    assert not relais.expired({"on": True, "date": ""}, today)
    assert not relais.expired({"on": False, "date": "2026-11-01"}, today)


def test_coupe_au_damier(tmp_path, monkeypatch):
    monkeypatch.setattr(relais, "CFG", tmp_path / "relais.json")
    r = relais.Relay()
    r.cfg = relais.save({**relais.DEFAULT, "on": True, "drivers": ["Paul", "Laurent"]})
    r.stint_start = 10.0  # la course avec relais a bien commencé
    s = NS(session="course", done=True, on_track=True)
    r.update(s, None, lambda *a, **k: None)
    assert r.cfg["on"] is False
    assert relais.load()["on"] is False
    assert relais.load()["drivers"] == ["Paul", "Laurent"]  # les pilotes restent pour la prochaine fois


def test_pas_coupe_avant_le_depart(tmp_path, monkeypatch):
    monkeypatch.setattr(relais, "CFG", tmp_path / "relais.json")
    r = relais.Relay()
    r.cfg = relais.save({**relais.DEFAULT, "on": True, "drivers": ["Paul", "Laurent"]})
    s = NS(session="course", done=True, on_track=True)  # damier d'une autre séance, plan pas commencé
    r.update(s, None, lambda *a, **k: None)
    assert r.cfg["on"] is True
