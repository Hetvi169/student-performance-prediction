"""Load the saved model and predict final exam marks for one student."""
import os
import joblib
import pandas as pd
from ml.preprocessing import FEATURE_COLUMNS

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
MODEL_PATH = os.path.join(BASE_DIR, "ml", "saved_models", "best_model.joblib")

_cache = {"model": None, "mtime": None, "path": None}


def load_model(path=None):
    path = path or MODEL_PATH
    if not os.path.exists(path):
        raise FileNotFoundError("Trained model not found. Run: python -m ml.train_model")
    mtime = os.path.getmtime(path)
    if _cache["model"] is None or _cache["mtime"] != mtime or _cache["path"] != path:
        _cache.update(model=joblib.load(path), mtime=mtime, path=path)
    return _cache["model"]


def predict_marks(features: dict, path=None) -> float:
    """features: dict with the 8 FEATURE_COLUMNS. Returns marks clipped to 0-100."""
    model = load_model(path)
    row = pd.DataFrame([[features[c] for c in FEATURE_COLUMNS]], columns=FEATURE_COLUMNS)
    value = float(model.predict(row)[0])
    return round(max(0.0, min(100.0, value)), 2)
