"""28/12 : en free roam, la position de la voiture va dans le journal (pour voir si un GPS est faisable)."""

from types import SimpleNamespace as NS

import acevo


def test_trace_free_roam(capsys, monkeypatch):
    r = acevo.ACEvoSource.__new__(acevo.ACEvoSource)
    monkeypatch.setattr(r, "_player_index", lambda g: 0)
    g = NS(carCoords=[(12.5, 3.0, -40.25)], activeCars=1, status=2)
    r._roam_trace(g)
    r._roam_trace(g)  # 15 s entre deux lignes
    out = capsys.readouterr().out
    assert out.count("free roam : position") == 1 and "x=12.5" in out and "z=-40.2" in out
