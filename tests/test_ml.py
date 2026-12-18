"""Machine-learning tests."""
import pandas as pd
import pytest

from ml.predict import predict_marks
from ml.preprocessing import FEATURE_COLUMNS, clean_dataset, inspect_dataset, validate_columns
from ml.train_model import train_and_save
from ml.generate_dataset import generate

GOOD = {"attendance_percentage": 82, "previous_semester_percentage": 70, "internal_marks": 68,
        "assignment_marks": 72, "practical_marks": 75, "study_hours_per_day": 3.5,
        "assignments_completed": 9, "previous_exam_marks": 66}


def test_prediction_in_range(model_dir):
    marks = predict_marks(GOOD, str(model_dir / "best_model.joblib"))
    assert 0 <= marks <= 100


def test_prediction_is_clipped(model_dir):
    path = str(model_dir / "best_model.joblib")
    top = {k: 100 for k in GOOD}
    top.update(study_hours_per_day=16, assignments_completed=20)
    assert predict_marks(top, path) <= 100
    assert predict_marks({k: 0 for k in GOOD}, path) >= 0


def test_better_inputs_give_higher_marks(model_dir):
    path = str(model_dir / "best_model.joblib")
    weak = dict(GOOD, internal_marks=30, previous_exam_marks=35, attendance_percentage=50)
    assert predict_marks(GOOD, path) > predict_marks(weak, path)


def test_dataset_properties():
    df = generate()
    assert len(df) >= 500
    assert df["student_id"].is_unique
    assert df.isnull().sum().sum() > 0          # some missing values on purpose
    assert "final_exam_marks" in df.columns
    assert validate_columns(df) == []


def test_cleaning_and_inspection():
    df = generate().head(50)
    df.loc[0, "attendance_percentage"] = 250     # impossible value
    df = pd.concat([df, df.head(2)])             # duplicates
    report = inspect_dataset(df)
    assert report["invalid_values"]["attendance_percentage"] >= 1 and report["duplicate_rows"] == 2
    cleaned = clean_dataset(df)
    assert len(cleaned) == 50 and cleaned["attendance_percentage"].max() <= 100


def test_missing_column_detected():
    df = generate().drop(columns=["internal_marks"])
    assert validate_columns(df) == ["internal_marks"]


def test_features_exclude_identifiers():
    assert not any("id" == c or "name" in c or "email" in c for c in FEATURE_COLUMNS)


def test_training_requires_min_r2(tmp_path):
    csv = tmp_path / "d.csv"
    generate().to_csv(csv, index=False)
    with pytest.raises(ValueError):
        train_and_save(str(csv), model_dir=str(tmp_path / "m"), save=True, min_r2_to_save=0.999)
    assert not (tmp_path / "m" / "best_model.joblib").exists()   # production model not replaced


def test_trial_training_does_not_save(tmp_path):
    csv = tmp_path / "d.csv"
    generate().to_csv(csv, index=False)
    summary = train_and_save(str(csv), model_dir=str(tmp_path / "m"), save=False)
    assert not summary["saved"] and len(summary["results"]) == 3
