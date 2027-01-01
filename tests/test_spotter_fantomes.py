"""29/12 (Laurent, LMU) : en qualif, voitures fantômes : le spotter parlait sans voiture réelle."""

from alerts import Spotter


def test_coupe_en_qualif_sauf_iracing():
    sp = Spotter(None)
    sp.session = "qualif"
    vu = []
    sp._sides = lambda left, right, now: vu.append((left, right))
    sp.feed({"me": (0.0, 0.0), "others": [(3.0, 0.0)]})
    assert vu == []


def test_fantome_met_en_pause(monkeypatch):
    import alerts

    sp = Spotter(None)
    sp.session = "essais"
    vu = []
    sp._sides = lambda left, right, now: vu.append((left, right))
    t = [100.0]
    monkeypatch.setattr(alerts.time, "monotonic", lambda: t[0])
    for k in range(5):  # je roule vers -z ; une voiture passe exactement au même endroit
        t[0] = 100 + k * 0.1
        sp.feed({"me": (0.0, -k * 3.0), "others": [(0.2, -k * 3.0 - 0.5)]})
    assert sp.ghost_until > t[0]
    n = len(vu)
    t[0] += 10
    sp.feed({"me": (0.0, -30.0), "others": [(3.0, -30.0)]})  # voiture à côté 10 s plus tard : on se tait
    assert len(vu) == n
