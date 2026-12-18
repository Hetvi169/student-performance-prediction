"""Generate a SYNTHETIC (fake, demonstration-only) student dataset.

Run:  python -m ml.generate_dataset
"""
import os
import numpy as np
import pandas as pd

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT_PATH = os.path.join(BASE_DIR, "datasets", "student_performance.csv")


def generate(n=600, seed=42):
    rng = np.random.default_rng(seed)
    ability = rng.normal(0, 1, n)  # hidden factor so that features are correlated
    attendance = np.clip(75 + 10 * ability * 0.5 + rng.normal(0, 10, n), 35, 100)
    prev_sem = np.clip(65 + 11 * ability + rng.normal(0, 6, n), 30, 98)
    internal = np.clip(0.5 * prev_sem + 0.15 * attendance + 12 + rng.normal(0, 7, n), 15, 100)
    assignment = np.clip(0.4 * prev_sem + 0.3 * attendance + 12 + rng.normal(0, 8, n), 15, 100)
    practical = np.clip(0.5 * prev_sem + 0.2 * attendance + 12 + rng.normal(0, 8, n), 20, 100)
    study = np.clip(3.0 + 0.8 * ability + rng.normal(0, 1.2, n), 0.5, 10)
    completed = np.clip(np.round(7 + 2 * ability + 0.04 * (attendance - 75) + rng.normal(0, 1.5, n)), 0, 15)
    prev_exam = np.clip(0.8 * prev_sem + 12 + rng.normal(0, 6, n), 20, 100)

    final = (0.22 * internal + 0.10 * assignment + 0.10 * practical + 0.18 * prev_exam
             + 0.12 * prev_sem + 0.10 * attendance + 2.0 * study + 0.5 * completed
             - 2 + rng.normal(0, 4, n))
    final = np.clip(final, 0, 100)

    df = pd.DataFrame({
        "student_id": [f"SYN{1001 + i}" for i in range(n)],
        "attendance_percentage": attendance.round(1),
        "previous_semester_percentage": prev_sem.round(1),
        "internal_marks": internal.round(1),
        "assignment_marks": assignment.round(1),
        "practical_marks": practical.round(1),
        "study_hours_per_day": study.round(1),
        "assignments_completed": completed.astype(int),
        "previous_exam_marks": prev_exam.round(1),
        "final_exam_marks": final.round(1),
    })
    # a few missing values for preprocessing practice (about 1% of some columns)
    for col in ["attendance_percentage", "study_hours_per_day", "practical_marks", "previous_exam_marks"]:
        idx = rng.choice(n, size=max(3, n // 100), replace=False)
        df.loc[idx, col] = np.nan
    return df


if __name__ == "__main__":
    os.makedirs(os.path.dirname(OUT_PATH), exist_ok=True)
    data = generate()
    data.to_csv(OUT_PATH, index=False)
    print(f"Synthetic dataset saved: {OUT_PATH}  ({len(data)} rows)")
