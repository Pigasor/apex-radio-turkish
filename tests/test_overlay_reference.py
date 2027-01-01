"""Overlay « inputs » : courbes du tour avec qui on se compare (17/12, demande de Laurent)."""

import json

import overlays
import reflap


def _file(tmp_path, monkeypatch, d):
    monkeypatch.setattr(reflap, "LAPS", tmp_path)
    key = "lmu | Watkins Glen | Oreca 07"
    (tmp_path / reflap.RefLap._file(key).name).write_text(json.dumps(d), encoding="utf-8")
    overlays._REF.clear()
    return key


def test_prend_le_pilote_importe_le_plus_rapide(tmp_path, monkeypatch):
    best = {"lap": 100.6, "b": [0] * 500, "t": [100] * 500}
    shared = [
        {"lap": 97.0, "driver": "Paul", "b": [1] * 500, "t": [2] * 500},
        {"lap": 96.7, "driver": "Mika", "b": [3] * 500, "t": [4] * 500, "s": [5] * 500},
    ]
    key = _file(tmp_path, monkeypatch, {"best": best, "shared": shared})
    r = overlays.ref_inputs(key)
    assert r["who"] == "Mika" and r["lap"] == 96.7 and r["b"][0] == 3 and r["s"][0] == 5


def test_sinon_mon_record(tmp_path, monkeypatch):
    key = _file(tmp_path, monkeypatch, {"best": {"lap": 100.6, "b": [0] * 500, "t": [100] * 500}})
    r = overlays.ref_inputs(key)
    assert r["who"] == "" and r["lap"] == 100.6


def test_rien_sans_tour(tmp_path, monkeypatch):
    monkeypatch.setattr(reflap, "LAPS", tmp_path)
    assert overlays.ref_inputs("lmu | Inconnu | X") == {}
    assert overlays.ref_inputs(None) == {}


def test_position_sur_le_tour_transmise():
    assert overlays.inputs_fast({}, {"thr": 0.5, "f": 0.123456})["f"] == 0.1235
