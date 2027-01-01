"""La carte remise à zéro pendant une lecture ne doit pas planter (/api/map, 07/12)."""

import trackmap


def test_points_pendant_remise_a_zero():
    m = trackmap.TrackMap.__new__(trackmap.TrackMap)
    m.count, m.sum, m.sector = [], [], []
    assert m.points() == []
