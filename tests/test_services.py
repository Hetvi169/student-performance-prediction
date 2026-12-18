"""Tests for pure logic (no database needed)."""
import pytest

from app.services import (categorize, generate_recommendations, validate_academic_inputs,
                          validate_thresholds, DEFAULT_SETTINGS)

GOOD = {"attendance_percentage": "82", "previous_semester_percentage": "70", "internal_marks": "68",
        "assignment_marks": "72", "practical_marks": "75", "study_hours_per_day": "3.5",
        "assignments_completed": "9", "previous_exam_marks": "66"}


@pytest.mark.parametrize("marks,expected", [
    (100, "Excellent"), (85, "Excellent"), (84.9, "Very Good"), (75, "Very Good"),
    (74, "Good"), (60, "Good"), (59.9, "Average"), (40, "Average"), (39.9, "Needs Improvement"), (0, "Needs Improvement")])
def test_categories(marks, expected):
    assert categorize(marks) == expected


def test_configurable_thresholds():
    t = {"excellent": 90, "very_good": 80, "good": 65, "average": 45}
    assert categorize(85, t) == "Very Good"
    assert categorize(85) == "Excellent"


def test_threshold_validation():
    assert validate_thresholds(85, 75, 60, 40)[1] is None
    assert validate_thresholds(60, 75, 60, 40)[1] is not None
    assert validate_thresholds("a", 75, 60, 40)[1] is not None
    assert validate_thresholds(101, 75, 60, 40)[1] is not None


def test_valid_inputs():
    clean, errors = validate_academic_inputs(GOOD)
    assert errors == [] and clean["assignments_completed"] == 9 and clean["study_hours_per_day"] == 3.5


@pytest.mark.parametrize("field,value", [
    ("attendance_percentage", "101"), ("attendance_percentage", "-1"), ("internal_marks", "abc"),
    ("study_hours_per_day", "17"), ("assignments_completed", "2.5"), ("practical_marks", ""),
    ("previous_exam_marks", "nan")])
def test_invalid_inputs(field, value):
    data = dict(GOOD, **{field: value})
    _, errors = validate_academic_inputs(data)
    assert errors


def test_optional_fields():
    clean, errors = validate_academic_inputs(dict(GOOD, final_exam_marks="", class_participation="7"), include_optional=True)
    assert errors == [] and clean["final_exam_marks"] is None and clean["class_participation"] == 7
    _, errors = validate_academic_inputs(dict(GOOD, final_exam_marks="120"), include_optional=True)
    assert errors


def test_recommendations_explain_trigger():
    f = {k: float(v) for k, v in GOOD.items()}
    f.update(attendance_percentage=50, internal_marks=35, study_hours_per_day=1, assignments_completed=2)
    recs = generate_recommendations(f)
    indicators = {r["indicator"] for r in recs}
    assert {"Attendance", "Internal Marks", "Study Hours", "Assignment Completion"} <= indicators
    assert all(r["message"] for r in recs)


def test_recommendations_all_good():
    f = {k: float(v) for k, v in GOOD.items()}
    recs = generate_recommendations(f)
    assert len(recs) == 1 and recs[0]["indicator"] == "Overall"
