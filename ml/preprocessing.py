"""Data loading, cleaning and the scikit-learn preprocessing pipeline.

IMPORTANT (beginner note): the imputer and scaler are placed INSIDE a Pipeline so
they are fitted on training data only. This avoids "data leakage".
"""
import pandas as pd
from sklearn.impute import SimpleImputer
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import StandardScaler

# Only academic, non-identifying columns are used as features.
FEATURE_COLUMNS = [
    "attendance_percentage",
    "previous_semester_percentage",
    "internal_marks",
    "assignment_marks",
    "practical_marks",
    "study_hours_per_day",
    "assignments_completed",
    "previous_exam_marks",
]
TARGET_COLUMN = "final_exam_marks"
ID_COLUMN = "student_id"  # kept for duplicate checking only - NEVER used as a feature

# (min, max) valid ranges for validation
VALID_RANGES = {
    "attendance_percentage": (0, 100),
    "previous_semester_percentage": (0, 100),
    "internal_marks": (0, 100),
    "assignment_marks": (0, 100),
    "practical_marks": (0, 100),
    "study_hours_per_day": (0, 16),
    "assignments_completed": (0, 20),
    "previous_exam_marks": (0, 100),
    "final_exam_marks": (0, 100),
}


def validate_columns(df: pd.DataFrame):
    """Return a list of missing required columns."""
    required = FEATURE_COLUMNS + [TARGET_COLUMN]
    return [c for c in required if c not in df.columns]


def inspect_dataset(df: pd.DataFrame) -> dict:
    """Return a small summary dictionary used by the dataset page."""
    missing = df.isnull().sum().to_dict()
    invalid = {}
    for col, (lo, hi) in VALID_RANGES.items():
        if col in df.columns:
            s = pd.to_numeric(df[col], errors="coerce")
            bad = ((s < lo) | (s > hi)).sum()
            invalid[col] = int(bad)
    return {
        "rows": int(len(df)),
        "columns": list(df.columns),
        "missing_values": {k: int(v) for k, v in missing.items()},
        "invalid_values": invalid,
        "duplicate_rows": int(df.duplicated().sum()),
        "duplicate_ids": int(df[ID_COLUMN].duplicated().sum()) if ID_COLUMN in df.columns else 0,
    }


def clean_dataset(df: pd.DataFrame) -> pd.DataFrame:
    """Remove duplicates and rows with impossible values / missing target."""
    df = df.copy()
    df = df.drop_duplicates()
    if ID_COLUMN in df.columns:
        df = df.drop_duplicates(subset=[ID_COLUMN], keep="first")
    for col in FEATURE_COLUMNS + [TARGET_COLUMN]:
        df[col] = pd.to_numeric(df[col], errors="coerce")
    # impossible values become NaN (features are imputed later inside the pipeline)
    for col, (lo, hi) in VALID_RANGES.items():
        if col in df.columns:
            df.loc[(df[col] < lo) | (df[col] > hi), col] = float("nan")
    # rows without a target value cannot be used for training
    df = df.dropna(subset=[TARGET_COLUMN])
    return df.reset_index(drop=True)


def build_preprocessor() -> Pipeline:
    return Pipeline([
        ("imputer", SimpleImputer(strategy="median")),
        ("scaler", StandardScaler()),
    ])
