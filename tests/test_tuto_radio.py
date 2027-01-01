"""22/12 : pendant le tuto, l'ingé ne parle que du tuto ; « la voiture est stable » est compris ; pas de faux « TC passé sur 0 »."""

import i18n
import questions
from strategy import Engineer, Plan
from telemetry import Snapshot


def test_tuto_seul_a_la_radio():
    e = Engineer()
    said = []
    e.on_say = lambda text, urgent: said.append(text)
    e.tuto_only = True
    e.say(None, "1 minute 42, à 2 secondes du record.")
    e.say(None, "Drapeau jaune devant !", urgent=True)
    assert said == ["Drapeau jaune devant !"] or len(said) == 1 and "jaune" in said[0]


def test_voiture_stable_comprise():
    i18n.set_lang("fr")
    s = Snapshot()
    s.connected = s.on_track = True
    r = questions.answer("La voiture est stable.", s, Plan())
    assert "garde ce réglage" in r
    assert "garde ce réglage" in questions.answer("Ma voiture est stable.", s, Plan())
    r = questions.answer("La voiture est instable", s, Plan())
    assert "garde ce réglage" not in r


def test_tuto_note_comme_dit():
    e = Engineer()
    e.on_say = lambda text, urgent: None
    e.tuto_only = True
    e.say("damier", "Damier !")
    assert "damier" in e._said  # 23/12 : sinon répété à chaque lecture du jeu


def test_radio_check_mal_reconnu():
    i18n.set_lang("fr")
    s = Snapshot()
    s.connected = True
    assert "pas compris" not in questions.answer("R2 Tech.", s, Plan())
