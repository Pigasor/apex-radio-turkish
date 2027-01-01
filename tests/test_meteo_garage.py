"""23/12 (tuto) : au garage, « quelle météo » répondait « monte dans la voiture », alors que le jeu donne déjà
la météo de la séance (et LMU les prévisions) avant de rouler."""

import questions as q
from strategy import Plan
from telemetry import Snapshot


def _garage(phrase, air=18.0, track=25.0, connected=True, fc=""):
    s = Snapshot()
    s.on_track, s.connected, s.air_temp, s.track_temp = False, connected, air, track
    p = Plan()
    p.weather = "Sec"
    old = q.forecast_answer
    q.forecast_answer = lambda t, s, live=True: fc if not live else "FAUX"
    try:
        return q.answer(phrase, s, p)
    finally:
        q.forecast_answer = old


def test_meteo_au_garage():
    r = _garage("quelle météo", fc="Pour la course : risque de pluie vers la mi-course.")
    assert r.startswith("Sec. Air 18 degrés, piste 25.") and "Pour la course" in r and "monte dans la voiture" not in r


def test_meteo_au_garage_sans_previsions():
    assert _garage("il va pleuvoir ?") == "Sec. Air 18 degrés, piste 25."


def test_rien_du_jeu_dans_les_menus():
    assert "monte dans la voiture" in _garage("quelle météo", air=0.0, track=0.0)
    assert "monte dans la voiture" in _garage("quelle météo", connected=False)


def test_les_autres_questions_au_garage_ne_changent_pas():
    assert "monte dans la voiture" in _garage("combien il me reste d'essence")
