"""15/12 : le tour importé d'un autre pilote (autre livrée) doit se ranger avec MES tours du même circuit."""

import json

import compare


def test_import_autre_livree(tmp_path, monkeypatch):
    monkeypatch.setattr(compare, "LAPS", tmp_path)
    mine = {
        "key": "lmu | Watkins | Oreca 397",
        "game": "lmu",
        "track": "Watkins",
        "car": "Oreca 397",
        "best": {"lap": 100.6},
        "recent": [],
        "wet": False,
    }
    (tmp_path / "lmu_Watkins_Oreca_397.json").write_text(json.dumps(mine), encoding="utf-8")
    lap = {"apexlap": 1, "game": "lmu", "track": "Watkins", "car": "DKR Engineering #3", "lap": 96.694, "driver": "MIKA",
           "v": [200.0] * 500, "b": [0.0] * 500, "t": [100.0] * 500}  # fmt: skip
    r = compare.import_lap(lap)
    assert r["ok"] and r["id"] == "lmu_Watkins_Oreca_397"
    d = json.loads((tmp_path / "lmu_Watkins_Oreca_397.json").read_text(encoding="utf-8"))
    assert d["shared"][0]["driver"] == "MIKA" and d["shared"][0]["car"] == "DKR Engineering #3"
    assert len(list(tmp_path.glob("*.json"))) == 1


def test_import_sans_tour_perso(tmp_path, monkeypatch):
    monkeypatch.setattr(compare, "LAPS", tmp_path)
    lap = {"apexlap": 1, "track": "Spa", "car": "GT3", "lap": 140.0, "v": [150.0] * 500, "b": [0.0] * 500, "t": [100.0] * 500}
    assert compare.import_lap(lap)["ok"] and len(list(tmp_path.glob("*.json"))) == 1
