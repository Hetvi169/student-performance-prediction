"""Train and compare Linear Regression, Decision Tree and Random Forest.

Run:  python -m ml.train_model
Can also be called from Flask (admin dataset page) using train_and_save().
"""
import json
import os
from datetime import datetime

import joblib
import numpy as np
import pandas as pd
from sklearn.ensemble import RandomForestRegressor
from sklearn.linear_model import LinearRegression
from sklearn.model_selection import cross_val_score, train_test_split
from sklearn.pipeline import Pipeline
from sklearn.tree import DecisionTreeRegressor

from ml.evaluate_model import evaluate
from ml.preprocessing import (FEATURE_COLUMNS, TARGET_COLUMN, build_preprocessor,
                              clean_dataset, validate_columns)

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
MODEL_DIR = os.path.join(BASE_DIR, "ml", "saved_models")
DEFAULT_DATASET = os.path.join(BASE_DIR, "datasets", "student_performance.csv")


def _models():
    return {
        "Linear Regression": LinearRegression(),
        "Decision Tree": DecisionTreeRegressor(max_depth=6, min_samples_leaf=5, random_state=42),
        "Random Forest": RandomForestRegressor(n_estimators=200, max_depth=10,
                                               min_samples_leaf=3, random_state=42, n_jobs=-1),
    }


def train_and_save(dataset_path=DEFAULT_DATASET, model_dir=MODEL_DIR, save=True, min_r2_to_save=0.0):
    """Train all models, pick the best by lowest RMSE on the TEST set, optionally save it.

    Returns a dictionary with all results. Nothing is saved when save=False
    (used for validation / preview before replacing the production model).
    """
    raw = pd.read_csv(dataset_path)
    missing_cols = validate_columns(raw)
    if missing_cols:
        raise ValueError("Dataset is missing required columns: " + ", ".join(missing_cols))
    df = clean_dataset(raw)
    if len(df) < 100:
        raise ValueError(f"Not enough valid rows to train (found {len(df)}, need at least 100).")

    X = df[FEATURE_COLUMNS]
    y = df[TARGET_COLUMN]
    # Split FIRST, then fit preprocessing inside the pipeline -> no data leakage
    X_train, X_test, y_train, y_test = train_test_split(X, y, test_size=0.2, random_state=42)

    results, fitted = [], {}
    for name, model in _models().items():
        pipe = Pipeline([("prep", build_preprocessor()), ("model", model)])
        cv = cross_val_score(pipe, X_train, y_train, cv=5, scoring="r2")
        pipe.fit(X_train, y_train)
        pred = np.clip(pipe.predict(X_test), 0, 100)
        m = evaluate(y_test, pred)
        m.update({"model": name, "cv_r2_mean": round(float(cv.mean()), 4),
                  "cv_r2_std": round(float(cv.std()), 4)})
        results.append(m)
        fitted[name] = pipe

    best = min(results, key=lambda r: r["rmse"])
    summary = {
        "trained_at": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
        "dataset": os.path.basename(dataset_path),
        "rows_raw": int(len(raw)),
        "rows_used": int(len(df)),
        "train_rows": int(len(X_train)),
        "test_rows": int(len(X_test)),
        "features": FEATURE_COLUMNS,
        "results": results,
        "best_model": best["model"],
        "saved": False,
    }
    if save:
        if best["r2"] < min_r2_to_save:
            raise ValueError(f"Best R2 ({best['r2']}) is below the required minimum ({min_r2_to_save}). "
                             "Production model was NOT replaced.")
        os.makedirs(model_dir, exist_ok=True)
        joblib.dump(fitted[best["model"]], os.path.join(model_dir, "best_model.joblib"))
        summary["saved"] = True
        with open(os.path.join(model_dir, "model_metrics.json"), "w") as f:
            json.dump(summary, f, indent=2)
    return summary


if __name__ == "__main__":
    s = train_and_save()
    print(f"Rows used: {s['rows_used']} (train {s['train_rows']} / test {s['test_rows']})")
    print(f"{'Model':20s} {'MAE':>7} {'MSE':>8} {'RMSE':>7} {'R2':>7} {'CV R2':>8}")
    for r in s["results"]:
        print(f"{r['model']:20s} {r['mae']:7.3f} {r['mse']:8.3f} {r['rmse']:7.3f} {r['r2']:7.3f} {r['cv_r2_mean']:8.3f}")
    print("Best model:", s["best_model"], "(saved)" if s["saved"] else "")
