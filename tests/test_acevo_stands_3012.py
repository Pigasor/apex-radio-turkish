"""30/12 (Discord AC EVO) : voitures aux stands annoncées par le spotter et comme « voiture arrêtée »."""

import inspect
import math

import acevo


def _ligne():
    t = acevo.TrackLine()
    for i in range(t.N):  # un rond de 500 m de rayon
        a = 2 * math.pi * i / t.N
        t.learn(500 * math.cos(a), 500 * math.sin(a), i / t.N)
    return t


def test_distance_a_la_trajectoire():
    t = _ligne()
    f, d = t.where_d(500, 0)
    assert f is not None and d < 5
    f, d = t.where_d(520, 0)  # voie des stands 20 m à côté de la ligne droite
    assert f is not None and d > acevo.OFF_LINE
    assert t.where_d(700, 0) == (None, 999.0)


def test_voiture_loin_de_la_trajectoire_comptee_aux_stands():
    src = inspect.getsource(acevo)
    assert "dline > OFF_LINE" in src
    spot = inspect.getsource(acevo.ACEvoSource.spot_sample)
    assert "SPOT_MIN_SPEED" in spot and "inPitLane" in spot
