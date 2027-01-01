"""Regression coverage for AC1 car and fuel question paths."""

import i18n

import questions
from strategy import Plan
from telemetry import Snapshot


def _ac1_snapshot() -> Snapshot:
    return Snapshot(
        connected=True,
        game="ac1",
        on_track=True,
        car="Ferrari 488 GT3",
        car_class="Ferrari 488 GT3",
        fuel=29.8,
        fuel_capacity=100.0,
    )


def test_ac1_car_question_reports_model_through_answer_path():
    i18n.set_lang("fr")
    answer = questions.answer("quelle voiture ?", _ac1_snapshot(), Plan())
    assert "Ferrari 488 GT3" in answer
    assert "Pas compris" not in answer


def test_ac1_fuel_questions_report_reader_litres_through_answer_path():
    i18n.set_lang("fr")
    questions.LAST_TEXT = ""
    for prompt in (
        "combien d'essence",
        "quel est mon niveau de carburant",
        "réservoir",
        "il me reste combien de litres",
    ):
        answer = questions.answer(prompt, _ac1_snapshot(), Plan())
        assert "30 litres" in answer, (prompt, answer)
