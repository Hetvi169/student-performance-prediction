"""Application configuration. Secrets come from the .env file - never hardcode them."""
import os
from datetime import timedelta

from dotenv import load_dotenv

BASE_DIR = os.path.abspath(os.path.dirname(__file__))
load_dotenv(os.path.join(BASE_DIR, ".env"))


class Config:
    SECRET_KEY = os.environ.get("SECRET_KEY")
    SQLALCHEMY_DATABASE_URI = os.environ.get("DATABASE_URL")
    SQLALCHEMY_TRACK_MODIFICATIONS = False
    SQLALCHEMY_ENGINE_OPTIONS = {"pool_pre_ping": True}

    # Uploads
    MAX_CONTENT_LENGTH = 5 * 1024 * 1024  # 5 MB
    UPLOAD_FOLDER = os.path.join(BASE_DIR, "uploads")
    ALLOWED_EXTENSIONS = {"csv"}

    # Sessions / CSRF
    SESSION_COOKIE_HTTPONLY = True
    SESSION_COOKIE_SAMESITE = "Lax"
    PERMANENT_SESSION_LIFETIME = timedelta(hours=8)
    WTF_CSRF_TIME_LIMIT = None

    # Public website details (shown on Home / About / Contact). Edit them in .env
    SITE_DEVELOPER = os.environ.get("DEVELOPER_NAME", "Your Name")
    SITE_COLLEGE = os.environ.get("COLLEGE_NAME", "Your College Name")
    SITE_EMAIL = os.environ.get("CONTACT_EMAIL", "contact@example.com")
    SITE_PHONE = os.environ.get("CONTACT_PHONE", "+91 00000 00000")
    SITE_ADDRESS = os.environ.get("CONTACT_ADDRESS", "Rajkot, Gujarat, India")

    # ML and settings
    MODEL_PATH = os.path.join(BASE_DIR, "ml", "saved_models", "best_model.joblib")
    METRICS_PATH = os.path.join(BASE_DIR, "ml", "saved_models", "model_metrics.json")
    SETTINGS_FILE = os.path.join(BASE_DIR, "settings.json")
    REPORTS_FOLDER = os.path.join(BASE_DIR, "reports_out")


class TestingConfig(Config):
    TESTING = True
    SECRET_KEY = "test-only-secret-key"
    SQLALCHEMY_DATABASE_URI = "sqlite:///:memory:"
    WTF_CSRF_ENABLED = False
