"""24/12 (Yoshitaka, appli en italien, #general-en) : des morceaux de phrases restaient en français."""

import pytest

import i18n
from i18n import L, dec


@pytest.fixture
def italien():
    i18n.set_lang("it")
    yield
    i18n.set_lang("fr")


def test_reglage_change_en_piste(italien):
    # avant : « Contrôle de traction passé: 6.0, rivaluto. » et « Répartition de freinage passée al 55,0: davanti, rivaluto. »
    from behavior import CTRL_NAME, CTRL_NAME_EN

    name, name_en, v = CTRL_NAME["tc"], CTRL_NAME_EN["tc"], 6
    assert L(f"{name} passé sur {v}, je réévalue.", f"{name_en} now {v}, re-evaluating.") == "Controllo di trazione ora a 6, rivaluto."
    name, name_en, pct = CTRL_NAME["bias"], CTRL_NAME_EN["bias"], dec("55.0")
    msg = L(f"{name} passée à {pct} % à l'avant, je réévalue.", f"{name_en} now {pct} % front, re-evaluating.")
    assert msg == "Ripartizione di frenata al 55,0 % davanti, rivaluto."


def test_phase_du_virage(italien):
    import behavior

    assert behavior.phase_words() == ["entrata", "percorrenza", "uscita"]
    k, w, lst = "sous-virage", "entrée", "3, 5"
    assert L(f"{k} en {w} des virages {lst}", "") == "sottosterzo in entrata delle curve 3, 5"
    k, w, c = "survirage", "sortie", "7"
    assert L(f"{k} en {w} du virage {c}", "") == "sovrasterzo in uscita della curva 7"


def test_premier_chrono_de_reference(italien):
    t = "1 minuto 15,72"
    out = L(
        f"Premier chrono de référence avec cette voiture sur ce circuit : {t}.", f"First reference lap with this car on this track: {t}."
    )
    assert out == "Primo tempo di riferimento con questa vettura su questo circuito: 1 minuto 15,72."


def test_toi_dans_le_debrief(italien):
    import debrief

    assert debrief.radio_line("Toi : quanta benzina?") == "Tu: quanta benzina?"
    assert debrief.radio_line("Box, box!") == "Box, box!"


def test_toi_en_francais_et_en_anglais():
    import debrief

    i18n.set_lang("fr")
    assert debrief.radio_line("Toi : combien d'essence ?") == "Toi : combien d'essence ?"
    i18n.set_lang("en")
    try:
        assert debrief.radio_line("Toi : how much fuel?") == "You: how much fuel?"
    finally:
        i18n.set_lang("fr")
