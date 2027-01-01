"""23/12 (tuto) : au garage, après la course, « qu'est-ce que tu changerais au setup » répondait « je n'ai pas encore
de données, monte dans la voiture ». L'analyse des tours de la séance qui vient de finir est encore là : on s'en sert."""

import behavior
import questions as q
from strategy import Plan
from telemetry import Snapshot

PHRASE = "qu'est-ce que tu changerais au setup"


def _garage(phrase, laps=0, issues=(), hook=None):
    from trackmap import TrackMap

    b = behavior.Behavior(TrackMap())
    b.laps_seen, b.issues = laps, list(issues)
    q.BEHAVIOR, q.SETUP_AFTER = b, hook
    try:
        s = Snapshot()
        s.on_track = False
        return q.answer(phrase, s, Plan())
    finally:
        q.BEHAVIOR = q.SETUP_AFTER = None


def test_sans_tours_on_demande_de_rouler():
    assert "monte dans la voiture" in _garage(PHRASE)


def test_conseil_de_l_atelier_apres_la_course():
    r = _garage(PHRASE, laps=4, hook=lambda: "Pour le setup, je te propose : aileron arrière de 5 à 6.")
    assert r.startswith("Pour le setup, je te propose")


def test_pas_assez_de_tours():
    r = _garage(PHRASE, laps=2, hook=lambda: None)
    assert "au moins trois" in r and "monte dans la voiture" not in r


def test_bilan_de_la_seance_sans_proposition_de_l_atelier(monkeypatch):
    monkeypatch.setattr(behavior.Behavior, "summary", lambda self: "La voiture est plutôt équilibrée.")
    assert _garage(PHRASE, laps=5, hook=lambda: None) == "La voiture est plutôt équilibrée."


def test_les_autres_questions_au_garage_ne_changent_pas():
    assert "monte dans la voiture" in _garage("combien il me reste d'essence", laps=5, hook=lambda: "setup")
