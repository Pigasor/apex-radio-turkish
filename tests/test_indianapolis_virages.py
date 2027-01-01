"""Indianapolis (LMU 1.5) : pas de faux virage sur la ligne, numéros officiels, « le virage relevé »."""

import json
from pathlib import Path

import cornernames
import trackmap


def _indy() -> trackmap.TrackMap:
    pts = json.loads((Path(__file__).parent / "data_indy_map.json").read_text(encoding="utf-8"))["points"]
    tm = trackmap.TrackMap()
    tm.track = "Indianapolis Road Course"
    s = trackmap.SAMPLES
    tm.sum = [[x * s, z * s] for x, z, _ in pts]
    tm.count = [s] * len(pts)
    tm.sector = [sec for *_, sec in pts]
    tm.saved, tm.version = True, 1
    return tm


def test_no_fake_corner_on_the_start_line():
    ids = [c["id"] for c in _indy().corners()]
    assert ids == [1, 4, 5, 6, 7, 8, 9, 10, 11, 12, 13, 14]


def test_banking_named_and_said():
    _indy().corners()
    assert cornernames.rename("Blocage avant au freinage du virage 14.") == "Blocage avant au freinage du virage relevé."
    assert cornernames.rename("Freine plus tôt au virage 7.") == "Freine plus tôt au virage 7."


def test_despike_keeps_a_clean_map():
    import math

    pts = [[300 * math.cos(i / 400 * 2 * math.pi), 200 * math.sin(i / 400 * 2 * math.pi), 0] for i in range(400)]
    assert trackmap.despike(pts) == pts
