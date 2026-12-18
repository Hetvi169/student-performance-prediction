"""Check that your Python / packages are ready.   Run:  python -m scripts.check_env"""
import importlib
from importlib import metadata
import struct
import sys

ok = True
bits = struct.calcsize("P") * 8
print(f"Python {sys.version.split()[0]} ({bits}-bit)")
if sys.version_info[:2] != (3, 14):
    print("  WARNING: this project is set up for Python 3.14 (you have "
          f"{sys.version_info.major}.{sys.version_info.minor}). It may still work, but 3.14 is the target.")
if bits != 64:
    print("  ERROR: 64-bit Python is required (numpy/scikit-learn have no 32-bit wheels).")
    ok = False
if hasattr(sys, "_is_gil_enabled") and not sys._is_gil_enabled():
    print("  NOTE: free-threaded (no-GIL) build detected. Use the normal 3.14 build for best package support.")

PACKAGES = {"flask": "Flask", "flask_sqlalchemy": "Flask-SQLAlchemy", "sqlalchemy": "SQLAlchemy",
            "flask_login": "Flask-Login", "flask_wtf": "Flask-WTF", "pymysql": "PyMySQL",
            "cryptography": "cryptography", "dotenv": "python-dotenv", "numpy": "numpy", "pandas": "pandas",
            "sklearn": "scikit-learn", "joblib": "joblib", "matplotlib": "matplotlib", "seaborn": "seaborn",
            "reportlab": "reportlab", "pytest": "pytest"}
for name, dist in PACKAGES.items():
    try:
        importlib.import_module(name)
        print(f"  OK   {name:18s} {metadata.version(dist)}")
    except Exception as exc:  # noqa: BLE001
        ok = False
        print(f"  FAIL {name:18s} {type(exc).__name__}: {exc}")
print("\nEnvironment is READY." if ok else "\nFix the items marked FAIL (run: pip install -r requirements.txt).")
sys.exit(0 if ok else 1)
