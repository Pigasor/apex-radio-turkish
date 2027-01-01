"""Personnalités de l'ingé (24/12) : pro (comme avant), chaleureux, taquin. Même quantité de messages, autre ton."""

from pathlib import Path

import pytest

import alerts
import phrases
import questions


@pytest.fixture(autouse=True)
def _remet_le_ton():
    yield
    phrases.set_tone("radio")


def test_l_ancien_ton_detendu_devient_chaleureux():
    phrases.set_tone("detente")
    assert phrases.TONE == "chaleureux"
    phrases.set_tone("n'importe quoi")
    assert phrases.TONE == "radio"


def test_chaque_personnalite_a_ses_phrases():
    pro = [("Pro.", "Pro.")]
    kw = {"chaleureux": [("Chaleureux.", "Warm.")], "taquin": [("Taquin.", "Cheeky.")]}
    for tone, want in (("sobre", "Pro."), ("radio", "Pro."), ("chaleureux", "Chaleureux."), ("taquin", "Taquin.")):
        phrases.set_tone(tone)
        assert phrases.persona("essai", pro, **kw) == want
    phrases.set_tone("taquin")
    assert phrases.persona("essai2", pro) == "Pro."  # pas de liste taquine : celle de l'ingé pro
    assert phrases.persona("essai3", [], chaleureux=[("x", "x")]) == ""  # liste vide : rien à dire


def test_le_damier_change_de_ton_mais_garde_la_place():
    alerts.RACE.update(start=None, t0=None)
    phrases.set_tone("radio")
    assert "Victoire" in alerts.finish_line(1)
    phrases.set_tone("taquin")
    assert "Les autres ont regardé ta course" in alerts.finish_line(1)
    phrases.set_tone("chaleureux")
    p3 = alerts.finish_line(3)
    assert "P3" in p3 and "podium" in p3


def test_petite_discussion_selon_la_personnalite():
    phrases.set_tone("taquin")
    assert questions._thanks(None) in ("De rien, je mets ça sur ta note.", "Pas de quoi, on me paie en chronos.")
    assert "manqué" in questions._hello(None)
    phrases.set_tone("radio")
    assert questions._thanks(None) in ("Avec plaisir.", "De rien, c'est mon boulot.", "Pas de quoi, on fait équipe.")


def test_le_menu_propose_les_quatre_personnalites():
    html = (Path(phrases.__file__).resolve().parent / "ui" / "index.html").read_text(encoding="utf-8")
    for key in phrases.TONES:
        assert f'["{key}", ' in html, key
