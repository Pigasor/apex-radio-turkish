"""30/12 (course de Laurent au Mans) : plus de trafic après le damier, « ils sont là » une fois par voiture."""

from types import SimpleNamespace as NS

import alerts
import i18n
from alerts import Traffic


def _snap(f_hyper, done=False):
    me = {"id": 1, "me": True, "f": 0.50, "c": "LMP2", "cls": "LMP2", "best": 230.0, "spd": 60.0}
    hy = {"id": 2, "f": f_hyper, "c": "Hypercar", "cls": "Hypercar", "best": 212.0, "spd": 80.0, "p": 1}
    return NS(
        on_track=True,
        in_pits=False,
        track_len=13600.0,
        cars=[me, hy],
        session="course",
        done=done,
        track="Le Mans",
        last_lap=230.0,
        best_lap=230.0,
        laps_done=5,
    )


def _run(seq, monkeypatch):
    clock = [1000.0]
    monkeypatch.setattr(alerts.time, "monotonic", lambda: clock[0])
    t = Traffic()
    said = []
    plan = NS(avg_lap=230.0)
    for f, done in seq:
        clock[0] += 15.0  # une mesure toutes les 15 s
        t.update(_snap(f, done), plan, lambda _k, m, **kw: said.append(m))
    return said


def test_rien_apres_le_damier(monkeypatch):
    assert _run([(0.50 - 0.012, True), (0.50 - 0.006, True)] * 3, monkeypatch) == []


def test_ils_sont_la_une_seule_fois(monkeypatch):
    monkeypatch.setattr(i18n, "LANG", "fr", raising=False)
    # l'Hypercar recolle (2,5 s → 1,5 s) trois fois de suite, comme dans le trafic
    seq = []
    for _ in range(3):
        seq += [(0.50 - 0.012, False), (0.50 - 0.006, False)]
    said = [m for m in _run(seq, monkeypatch) if "roues" in m or "sont là" in m]
    assert len(said) <= 1


def test_setup_dit_sans_valeurs_illisibles():
    import app

    assert app._spoken_label("Barre antiroulis avant") == "barre antiroulis avant"
    assert app._spoken_label("ABS") == "ABS"
    import inspect

    assert "from_disp" not in inspect.getsource(app).split("Pour le setup, je te propose")[0][-600:]
