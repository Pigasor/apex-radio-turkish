"""Carte apprise avec du bruit (Brands Hatch Indy sur AC EVO, 21/12) : 12 « virages » pour un tracé de 7."""

import json
import math
from pathlib import Path

import trackmap


def _tm(name):
    d = json.loads((Path(__file__).parent / name).read_text(encoding="utf-8"))
    tm = trackmap.TrackMap()
    trackmap_fname = trackmap._fname
    try:
        trackmap._fname = lambda t: Path(__file__).parent / name
        tm._load(d["track"])
    finally:
        trackmap._fname = trackmap_fname
    return tm


def test_brands_indy_plus_de_faux_virages():
    cs = _tm("data_brands_indy_acevo_map.json").corners()
    assert 4 <= len(cs) <= 7


def test_carte_propre_inchangee():
    pts = [[300 * math.cos(i / 400 * 2 * math.pi), 200 * math.sin(i / 400 * 2 * math.pi), 0] for i in range(400)]
    assert trackmap.noise(pts) < trackmap.NOISY
    assert trackmap.dezigzag(pts) == pts
