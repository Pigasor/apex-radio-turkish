"""17/12 (Laurent) : enregistrer les changements dans un autre fichier, et garder les conseils pas appliqués."""

import i18n
import setups


def _ws(tmp_path, monkeypatch):
    i18n.set_lang("fr")
    svm = "\n".join(
        ['VehicleClassSetting="Oreca_07 LMP2"', 'Notes=""', "[REARWING]", "RWSetting=3//P4", "[FRONTLEFT]", "PackerSetting=4//4 mm"]
    )
    (tmp_path / "Watkins").mkdir()
    (tmp_path / "Watkins" / "mon.svm").write_text(svm, encoding="utf-8")
    monkeypatch.setattr(setups, "HISTORY", tmp_path / "h.json")
    monkeypatch.setattr(setups, "BACKUPS", tmp_path / "bk")
    monkeypatch.setattr(setups, "game_limits", lambda v: {"REARWING/RWSetting": [0, 8], "FRONTLEFT/PackerSetting": [0, 10]})
    ws = setups.Workshop({"setups_dir": str(tmp_path)})
    st = {"ok": True, "folder": "Watkins", "current": "mon.svm", "label": None, "versions": [], "results": {}}
    monkeypatch.setattr(ws, "state", lambda track: dict(st))
    return ws


def _chg(ws, section, key, delta, why):
    c = ws._step(setups.Setup(ws.dir / "Watkins" / "mon.svm"), section, key, delta)
    return {**c, "why": why}


def test_variante_et_conseils_mis_de_cote(tmp_path, monkeypatch):
    ws = _ws(tmp_path, monkeypatch)
    wing = _chg(ws, "REARWING", "RWSetting", 2, "sous-virage au virage 1")
    pack = _chg(ws, "FRONTLEFT", "PackerSetting", -1, "talonne")
    r = ws.create("Watkins", [wing], as_name="Oreca essai pluie")
    assert not r["error"] and r["file"] == "APEX Oreca essai pluie.svm" and r["variant"]
    assert "RWSetting=5//" in (tmp_path / "Watkins" / "APEX Oreca essai pluie.svm").read_text(encoding="utf-8")
    assert "RWSetting=3//P4" in (tmp_path / "Watkins" / "mon.svm").read_text(encoding="utf-8")  # le tien : intact
    ws.park("Watkins", [pack])
    p = ws.parked("Watkins")
    assert [c["key"] for c in p] == ["PackerSetting"] and p[0]["to"] == 3 and p[0]["why"] == "talonne"
    r = ws.apply_parked("Watkins", [p[0]["pkey"]], as_name="APEX Oreca essai 2")
    assert r["file"] == "APEX Oreca essai 2.svm" and ws.parked("Watkins") == []


def test_nom_propose_et_nom_nettoye(tmp_path, monkeypatch):
    ws = _ws(tmp_path, monkeypatch)
    assert ws.variant_name("Watkins").endswith("Essai 1")
    assert setups.Workshop._clean_variant('  a/b:c*"  ') == "APEX a b c.svm"
    assert setups.Workshop._clean_variant("   ") is None
    (tmp_path / "Watkins" / "APEX perso.svm").write_text('Notes="pas Apex"\n', encoding="utf-8")
    assert ws.create("Watkins", [_chg(ws, "REARWING", "RWSetting", 1, "x")], as_name="perso")["error"]  # pas un fichier Apex
