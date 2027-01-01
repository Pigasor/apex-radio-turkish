"""Watkins Glen (LMU 1.5) : noms des virages célèbres."""

import json
from pathlib import Path

import cornernames
import trackmap


def test_watkins_names():
    pts = json.loads((Path(__file__).parent / "data_watkins_map.json").read_text(encoding="utf-8"))["points"]
    tm = trackmap.TrackMap()
    tm.track = "Watkins Glen International"
    s = trackmap.SAMPLES
    tm.sum = [[x * s, z * s] for x, z, _ in pts]
    tm.count = [s] * len(pts)
    tm.sector = [sec for *_, sec in pts]
    tm.saved, tm.version = True, 1
    tm.corners()
    assert cornernames.rename("Blocage au freinage du virage 1.") == "Blocage au freinage du 90."
    assert cornernames.rename("Survirage au virage 2.") == "Survirage aux Esses."
    assert cornernames.rename("Voiture arrêtée au virage 3 !") == "Voiture arrêtée à l'Inner Loop !"
    assert cornernames.rename("Freine plus tôt au virage 10.") == "Freine plus tôt au dernier virage."
