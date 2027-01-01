"""20/12 (un pilote) : « température des pneus » -> les 4 températures ; « usure des pneus » -> les 4 usures."""

import i18n
import questions
import strategy
from telemetry import Snapshot


def _s():
    i18n.set_lang("fr")
    s = Snapshot()
    s.on_track, s.session = True, "course"
    s.tyre_temp = [78.4, 74.0, 72.2, 70.0]
    s.tyre_wear = [0.97, 0.98, 0.98, 0.99]
    s.tyre_opt = 90
    return s


def test_temperature_des_pneus():
    r = questions.answer("Température des pneus", _s(), strategy.Plan())
    assert "Avant gauche 78" in r and "arrière droit 70 degrés" in r
    assert "%" not in r and "gomme" not in r


def test_usure_des_pneus():
    p = strategy.Plan()
    p.tyre_laps_left = 25
    r = questions.answer("Usure des pneus ?", _s(), p)
    assert "avant gauche 97" in r and "arrière droit 99 %" in r and "25 tours" in r
    assert "degrés" not in r


def test_question_generale_inchangee():
    r = questions.answer("Comment sont mes pneus ?", _s(), strategy.Plan())
    assert "comme neufs" in r and "degrés" in r


def test_temps_n_est_pas_temperature():
    r = questions.answer("Combien de temps tiennent mes pneus ?", _s(), strategy.Plan())
    assert "Avant gauche 78" not in r
