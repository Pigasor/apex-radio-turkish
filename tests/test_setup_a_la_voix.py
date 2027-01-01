"""28/12 (un joueur) : « enregistre mon setup » : maintenant une vraie commande, au garage seulement."""

import re

import questions
from strategy import Plan
from telemetry import Snapshot


def _t(x):
    return questions._norm(x)


def test_phrases_comprises():
    for p in (
        "enregistre le setup",
        "enregistre mon setup",
        "sauvegarde le setup",
        "crée le setup",
        "tu peux enregistrer mon setup",
        "applique les réglages",
        "crée-moi le nouveau setup",
        "save the setup",
        "save my setup",
    ):
        assert re.search(questions.SETUP_SAVE, _t(p)), p


def test_pas_de_faux_ordres():
    for p in (
        "garde ce setup",
        "qu'est-ce que tu changerais au setup",
        "enregistre ce moment",
        "tu as enregistré mon tour",
        "baisse l'appui",
        "quel setup j'ai",
        "prépare l'arrêt",
    ):
        assert not re.search(questions.SETUP_SAVE, _t(p)), p


def test_en_piste_on_attend_le_garage(monkeypatch):
    appel = []
    monkeypatch.setattr(questions, "SETUP_CREATE", lambda: appel.append(1) or "fait")
    s = Snapshot(connected=True, on_track=True, speed=150.0, track="Monza", session="course", game="lmu")
    r = questions.answer("enregistre le setup", s, Plan())
    assert "garage" in r and not appel


def test_au_garage_on_enregistre(monkeypatch):
    monkeypatch.setattr(questions, "SETUP_CREATE", lambda: "C'est fait : setup course mis à jour, version 3.")
    s = Snapshot(connected=True, on_track=False, track="Monza", session="essais", game="lmu")
    assert "version 3" in questions.answer("enregistre mon setup", s, Plan())


def test_autre_jeu(monkeypatch):
    monkeypatch.setattr(questions, "SETUP_CREATE", lambda: "fait")
    s = Snapshot(connected=True, on_track=False, track="Monza", game="acevo")
    assert "Le Mans Ultimate" in questions.answer("enregistre le setup", s, Plan())
