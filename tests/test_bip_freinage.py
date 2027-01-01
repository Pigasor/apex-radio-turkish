"""Bip au point de freinage (essais) : là où tu freinais sur ton meilleur tour, un bip par virage et par tour."""

import reflap
from telemetry import Snapshot


class _Beh:
    class map:  # noqa: N801
        @staticmethod
        def corners():
            return []


def _ref():
    r = reflap.RefLap(_Beh())
    # virage 1 à 20 % du tour, freinage 50 m avant ; virage 2 sans freinage (à fond)
    r.ref = {"lap": 100.0, "L": 5000.0, "corners": {"1": {"s": 0.2, "b": -50.0}, "2": {"s": 0.6, "b": None}}}
    got = []
    r.beep, r.brake_beep = lambda: got.append(1), True
    return r, got


def _rouler(r, f0, f1, speed=50.0, n=200):
    for k in range(n + 1):
        r._brake_cue((f0 + (f1 - f0) * k / n) % 1, speed, 5000.0)


def test_un_bip_au_point_de_freinage():
    r, got = _ref()
    assert r._brake_points() == [(0.19, "1")]  # 0,2 - 50 m / 5000 m
    _rouler(r, 0.15, 0.25)
    assert len(got) == 1
    _rouler(r, 0.15, 0.25)  # même tour : pas deux fois
    assert len(got) == 1
    r.beeped = set()  # nouveau tour
    _rouler(r, 0.15, 0.25)
    assert len(got) == 2


def test_un_peu_avant_le_point():
    r, got = _ref()
    _rouler(r, 0.15, 0.1885)  # à 50 m/s, le bip part 6 m avant (0,12 s), soit à 0,1888 du tour
    assert got == []
    _rouler(r, 0.1885, 0.1895)  # avant le point de freinage (0,19)
    assert len(got) == 1


def test_pas_de_bip_au_ralenti_ni_apres_un_saut():
    r, got = _ref()
    _rouler(r, 0.15, 0.25, speed=10.0)
    assert got == []
    r.prev_f = 0.10
    r._brake_cue(0.30, 50.0, 5000.0)  # saut de 20 % du tour (retour au stand) : rien
    assert got == []


def test_pas_en_course(monkeypatch):
    """feed() ne demande le bip qu'en essais : la course et la qualif restent sans bip."""
    r, got = _ref()
    called = []
    monkeypatch.setattr(r, "_brake_cue", lambda *a: called.append(a))
    s = Snapshot()
    s.track, s.track_len, s.car, s.session, s.game_phase = "Spa", 5000.0, "Porsche", "course", 5
    m = {"lap": 3, "f": 0.18, "speed": 50.0, "pits": False}
    r.key = "lmu | Spa | Porsche"
    r.lap = 3
    r.feed(m, s, lambda *a, **k: None)
    s.session = "essais"
    r.feed(m, s, lambda *a, **k: None)
    assert len(called) == 1
