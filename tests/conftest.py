import os
import sys

import pytest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from app import create_app  # noqa: E402
from app.extensions import db  # noqa: E402
from app.models import ClassRoom, Student, Teacher, User  # noqa: E402
from config import TestingConfig  # noqa: E402
from ml.generate_dataset import OUT_PATH, generate  # noqa: E402
from ml.train_model import train_and_save  # noqa: E402

PASSWORD = "Passw0rd123"

GOOD_INPUT = {
    "attendance_percentage": "82", "previous_semester_percentage": "70", "internal_marks": "68",
    "assignment_marks": "72", "practical_marks": "75", "study_hours_per_day": "3.5",
    "assignments_completed": "9", "previous_exam_marks": "66",
}


@pytest.fixture(scope="session")
def model_dir(tmp_path_factory):
    d = tmp_path_factory.mktemp("model")
    if not os.path.exists(OUT_PATH):
        os.makedirs(os.path.dirname(OUT_PATH), exist_ok=True)
        generate().to_csv(OUT_PATH, index=False)
    train_and_save(OUT_PATH, model_dir=str(d), save=True)
    return d


def _make_user(role, username, approved=True):
    u = User(username=username, email=f"{username}@example.com", role=role,
             full_name=username.title(), is_approved=approved)
    u.set_password(PASSWORD)
    db.session.add(u)
    db.session.flush()
    return u


@pytest.fixture()
def app(model_dir, tmp_path):
    cfg = type("Cfg", (TestingConfig,), {
        "MODEL_PATH": str(model_dir / "best_model.joblib"),
        "METRICS_PATH": str(model_dir / "model_metrics.json"),
        "SETTINGS_FILE": str(tmp_path / "settings.json"),
        "UPLOAD_FOLDER": str(tmp_path / "uploads"),
        "REPORTS_FOLDER": str(tmp_path / "reports"),
    })
    app = create_app(cfg)
    with app.app_context():
        db.create_all()
        _make_user("admin", "admin")
        class_a = ClassRoom(name="BCA Sem 6", division="A", department="CA", semester=6)
        class_b = ClassRoom(name="BCA Sem 6", division="B", department="CA", semester=6)
        db.session.add_all([class_a, class_b])
        db.session.flush()
        t1 = _make_user("teacher", "teacher1")
        t2 = _make_user("teacher", "teacher2")
        _make_user("teacher", "pending_teacher", approved=False)
        db.session.add_all([Teacher(user_id=t1.id, employee_code="E1", department="CA"),
                            Teacher(user_id=t2.id, employee_code="E2", department="CA")])
        db.session.flush()
        class_a.teacher_id = t1.teacher.id
        class_b.teacher_id = t2.teacher.id
        ids = {}
        for code, cls in (("S001", class_a), ("S002", class_b)):
            su = _make_user("student", code)
            st = Student(student_code=code, user_id=su.id, full_name=f"Student {code}", email=su.email,
                         course="BCA", department="CA", semester=6, academic_year="2025-26", class_id=cls.id)
            db.session.add(st)
            db.session.flush()
            ids[code] = st.id
        db.session.commit()
        app.test_ids = ids
        yield app
        db.session.remove()
        db.drop_all()


@pytest.fixture()
def client(app):
    """An anonymous (not logged in) browser."""
    return app.test_client()


def login(client, username, password=PASSWORD):
    return client.post("/login", data={"username": username, "password": password})


def _logged_in(app, username):
    c = app.test_client()          # every role gets its OWN browser session
    login(c, username)
    return c


@pytest.fixture()
def admin_client(app):
    return _logged_in(app, "admin")


@pytest.fixture()
def teacher_client(app):
    return _logged_in(app, "teacher1")


@pytest.fixture()
def student_client(app):
    return _logged_in(app, "S001")
