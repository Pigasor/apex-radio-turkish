"""15/12 (ACC) : « est-ce que tu vois du sous-virage ou du survirage ? » -> ce que l'ingé mesure, pas un ressenti noté."""

import questions


class FakeBehavior:
    def __init__(self):
        self.calls = []

    def summary(self):
        self.calls.append("summary")
        return "résumé"

    def driver_report(self, kind, where=None):
        self.calls.append(kind)
        return "noté"


def _ask(monkeypatch, text):
    b = FakeBehavior()
    monkeypatch.setattr(questions, "BEHAVIOR", b)
    monkeypatch.setattr(questions, "QUESTION_TEXT", questions._norm(text) if hasattr(questions, "_norm") else text.lower())
    questions.behavior(None, None)
    return b.calls


def test_question_ou_ressenti(monkeypatch):
    assert _ask(monkeypatch, "Est-ce que tu vois du sous-virage ou du survirage ?") == ["summary"]
    assert _ask(monkeypatch, "tu vois du survirage") == ["summary"]
    assert _ask(monkeypatch, "je perds l'arrière en sortie") == ["survirage"]
    assert _ask(monkeypatch, "la voiture sous-vire") == ["sous-virage"]


def test_defense_entendu_pour_essence():
    assert questions.fix_mishearing(questions._norm("Défense.")) == "essence"
    assert questions.fix_mishearing(questions._norm("défense de position")) != "essence"
