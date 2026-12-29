from datetime import date

from coach import build_context

PROFILE = {"sex": "male", "birth_date": "1996-01-01", "height_cm": 180,
           "activity": "moderate", "goal": "lose"}


def test_context_has_calculated_numbers():
    text = build_context(PROFILE, 80, today=date(2026, 12, 29))
    assert "2345 kcal" in text and "Lunch" in text


def test_incomplete_profile():
    assert build_context({}, 80) is None