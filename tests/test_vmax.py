"""Vmax à la demande : suivi par tour (laptimes) et réponse à la question (questions)."""

import i18n
import laptimes
import questions
from strategy import Plan
from telemetry import Snapshot


def _lap(lt, s, speeds, laps_done, cars=None):
    """Roule un tour aux vitesses données (km/h), puis le boucle."""
    s.laps_done = laps_done
    for v in speeds:
        s.speed = v / 3.6
        s.cars = cars or []
        lt._feed_vmax(s)
    s.laps_done = laps_done + 1
    lt._end_vmax(s)


def _setup():
    i18n.set_lang("fr")
    lt = laptimes.LapTimes.__new__(laptimes.LapTimes)
    lt._vmax_cur, lt._vmax_tow, lt._vmax_flag = 0.0, False, False
    lt._in_pits = False
    lt.vmax_last, lt.vmax_refs = None, []
    questions.LAPTIMES = lt
    s = Snapshot()
    s.on_track, s.track_len = True, 4500.0
    return lt, s


def test_pas_de_reference_puis_comme_au_depart():
    lt, s = _setup()
    assert "finis un tour" in questions.vmax(s, Plan())
    _lap(lt, s, [200, 310], 1)
    assert "Pas encore de référence" in questions.vmax(s, Plan())
    _lap(lt, s, [200, 312], 2)
    _lap(lt, s, [200, 311], 3)
    assert "comme au départ" in questions.vmax(s, Plan())


def test_perte_de_vitesse():
    lt, s = _setup()
    for n in (1, 2, 3):
        _lap(lt, s, [312], n)
    _lap(lt, s, [306], 4)
    assert "6 de moins" in questions.vmax(s, Plan())
    _lap(lt, s, [299], 5)
    assert "temps de réparation" in questions.vmax(s, Plan())


def test_aspiration_pas_dans_la_reference():
    lt, s = _setup()
    me, devant = {"me": True, "f": 0.50}, {"me": False, "f": 0.505}
    for n in (1, 2, 3):
        _lap(lt, s, [318], n, cars=[me, devant])  # aspiration : ignoré pour la référence
    assert lt.vmax_refs == []
    for n in (4, 5):
        _lap(lt, s, [312], n)
    _lap(lt, s, [318], 6, cars=[me, devant])
    assert "aspiration" in questions.vmax(s, Plan())


def test_question_comprise():
    lt, s = _setup()
    for q in ("donne-moi la vmax", "ma vitesse max", "est-ce que j'ai perdu de la vitesse", "top speed"):
        assert any(
            fn is questions.vmax
            for pat, fn in questions.TOPICS
            if __import__("re").search(pat, questions._norm(q) if hasattr(questions, "_norm") else q)
        ), q
