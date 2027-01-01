"""« Je perds l'avant au freinage », « je perds l'arrière en sortie »… : causes (pilotage / réglage) et remèdes."""

import re

import behavior
import questions as q
from strategy import Plan
from telemetry import Snapshot


def _ask(phrase, issues=()):
    from trackmap import TrackMap

    b = behavior.Behavior(TrackMap())
    b.issues = list(issues)
    q.BEHAVIOR = b
    try:
        s = Snapshot()
        s.on_track, s.session = True, "course"
        return q.answer(phrase, s, Plan()), b
    finally:
        q.BEHAVIOR = None


def test_six_cas():
    cas = {
        "je perds l'avant au freinage": ("tu perds l'avant au freinage", "vers l'arrière"),
        "je perds l'arrière au freinage": ("tu perds l'arrière au freinage", "vers l'avant"),
        "je perd l'avant au milieu du virage": ("tu perds l'avant au milieu du virage", "barre antiroulis avant"),
        "je perds l'arrière au milieu du virage": ("tu perds l'arrière au milieu du virage", "barre antiroulis arrière"),
        "je perds l'avant à la sortie du virage": ("tu perds l'avant en sortie de virage", "différentiel"),
        "je perds l'arrière à la sortie du virage": ("tu perds l'arrière en sortie de virage", "contrôle de traction"),
    }
    for phrase, (nom, reglage) in cas.items():
        r, b = _ask(phrase)
        assert nom in r and "Pilotage : " in r and reglage in r, (phrase, r)
        assert b.driver_issue["where"] in ("entrée", "milieu", "sortie")


def test_pilotage_ou_reglage_selon_les_mesures():
    un = [{"kind": "sous-virage", "where": "entrée", "corner": 5}]
    r, _ = _ask("je perds l'avant au freinage", un)
    assert "virage 5" in r and "pilotage" in r
    trois = [{"kind": "survirage", "where": "sortie", "corner": c} for c in (1, 6, 9)]
    r, _ = _ask("je perds l'arrière à la sortie", trois)
    assert re.search(r"3 virages.*réglage", r)


def test_phase():
    assert behavior.feel_phase(q._norm("au freinage")) == "entrée"
    assert behavior.feel_phase(q._norm("quand je remets les gaz")) == "sortie"
    assert behavior.feel_phase(q._norm("à la corde")) == "milieu"
    assert behavior.feel_phase(q._norm("ça glisse")) is None
