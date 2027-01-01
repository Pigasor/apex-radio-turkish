"""28/12 (un joueur) : « avec un setup fixe, l'ingénieur présente quand même les modifications à apporter »."""

from pathlib import Path

import behavior
from trackmap import TrackMap


def test_pas_de_conseil_de_garage(monkeypatch):
    k, w = next(iter(behavior.GARAGE_TIPS))
    assert behavior._garage(k, w)
    monkeypatch.setattr(behavior, "FIXED", True)
    assert behavior._garage(k, w) == ""


def test_pas_de_resume_setup_en_fin_de_seance(monkeypatch):
    b = behavior.Behavior(TrackMap())
    b.garage_notes[("x", None)] = "survirage : barre plus souple"
    assert b.end_of_session()
    monkeypatch.setattr(behavior, "FIXED", True)
    assert b.end_of_session() is None


def test_case_dans_l_atelier():
    root = Path(behavior.__file__).parent
    html = (root / "ui" / "index.html").read_text(encoding="utf-8")
    assert 'id="wsfixed"' in html and "fixed: c.checked" in html
    app = (root / "app.py").read_text(encoding="utf-8")
    assert 'cfg["setup_fixe"]' in app and '"fixed": _bh_mod.FIXED' in app
