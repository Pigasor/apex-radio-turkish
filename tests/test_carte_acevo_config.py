"""27/12 (Laurent, AC EVO, Brands Hatch Indy puis GP) : carte du GP pleine de traits en étoile."""

import json
from pathlib import Path

import trackmap

DATA = Path(__file__).parent / "data"


def test_carte_fausse_refusee():
    pts = json.loads((DATA / "carte_fausse_brands_acevo.json").read_text(encoding="utf-8"))["points"]
    assert not trackmap.plausible(pts)


def test_bonne_carte_acceptee():
    pts = json.loads((DATA / "carte_brands_indy_acevo.json").read_text(encoding="utf-8"))["points"]
    assert trackmap.plausible(pts)


def test_carte_fausse_pas_rechargee(tmp_path, monkeypatch):
    monkeypatch.setattr(trackmap, "MAPS", tmp_path)
    src = DATA / "carte_fausse_brands_acevo.json"
    (tmp_path / "Brands_Hatch_AC_EVO.json").write_text(src.read_text(encoding="utf-8"), encoding="utf-8")
    m = trackmap.TrackMap()
    m._load("Brands Hatch (AC EVO)")
    assert not m.saved and m.coverage() == 0


def test_trace_appris_remis_a_zero_par_configuration():
    import acevo

    src = Path(acevo.__file__).read_text(encoding="utf-8")
    assert "self.line.track != s.track" in src
