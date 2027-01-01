"""Records et tour de référence par voiture : une Ferrari jamais conduite ici n'est pas comparée au record en Toyota."""

import laptimes
from telemetry import Snapshot


def _lt(tmp_path, monkeypatch, records):
    monkeypatch.setattr(laptimes, "RECORDS", tmp_path / "records.json")
    monkeypatch.setattr(laptimes, "TRACES", tmp_path / "traces")
    lt = laptimes.LapTimes.__new__(laptimes.LapTimes)
    lt.records, lt._wet_lap = records, False
    return lt


def _snap(car, model, cls="Hypercar"):
    s = Snapshot()
    s.track, s.car, s.car_model, s.car_class = "Le Mans", car, model, cls
    return s


def test_autre_voiture_pas_de_record(tmp_path, monkeypatch):
    old = {"Le Mans | Hypercar": {"lap": 205.0, "car": "Toyota Gazoo Racing #8"}}
    lt = _lt(tmp_path, monkeypatch, old)
    s = _snap("Ferrari AF Corse #51", "Ferrari 499P")
    assert lt.key(s) == "Le Mans | Hypercar | Ferrari 499P"
    assert lt.record(s) is None  # pas de comparaison avec le record fait en Toyota
    assert "Le Mans | Hypercar" in lt.records  # l'ancien record reste (page Records)


def test_ancien_record_repris_pour_la_meme_voiture(tmp_path, monkeypatch):
    old = {"Le Mans | Hypercar": {"lap": 205.0, "car": "Toyota Gazoo Racing #8"}}
    lt = _lt(tmp_path, monkeypatch, old)
    (tmp_path / "traces").mkdir()
    lt._trace_file("Le Mans | Hypercar").write_text('{"t": []}', encoding="utf-8")
    s = _snap("Toyota Gazoo Racing #8", "Toyota GR010")
    assert lt.record(s)["lap"] == 205.0
    assert "Le Mans | Hypercar" not in lt.records
    assert lt._trace_file("Le Mans | Hypercar | Toyota GR010").exists()


def test_meme_nom_que_la_categorie_ac_evo():
    lt = laptimes.LapTimes.__new__(laptimes.LapTimes)
    lt._wet_lap = False
    s = _snap("Ferrari 296 GT3", "", cls="Ferrari 296 GT3")
    assert lt.key(s) == "Le Mans | Ferrari 296 GT3"  # AC EVO : la catégorie est déjà la voiture
