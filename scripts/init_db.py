"""Create the MySQL database, all tables, the first admin account and (optionally) demo data.

Usage (from the project folder, with the virtual environment active):
    python -m scripts.init_db            # database + tables + admin
    python -m scripts.init_db --demo     # also adds DEMO classes, teacher and 24 SYNTHETIC students
"""
import os
import random
import secrets
import sys
from datetime import datetime, timedelta

import pandas as pd
from sqlalchemy import create_engine, text
from sqlalchemy.engine import make_url

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from app import create_app  # noqa: E402
from app.extensions import db  # noqa: E402
from app.models import (ClassRoom, Prediction, Recommendation, Student, StudentAcademicRecord,  # noqa: E402
                        Subject, Teacher, User)
from app.services import FEATURES, categorize, generate_recommendations, load_settings  # noqa: E402
from ml.predict import predict_marks  # noqa: E402

DEMO_PASSWORD = "Demo@12345"   # demo accounts only - change or delete them before real use
DEMO_NAMES = ["Aarav Shah", "Diya Patel", "Vivaan Mehta", "Anaya Joshi", "Kabir Desai", "Isha Trivedi",
              "Rohan Vyas", "Meera Pandya", "Arjun Thakkar", "Kavya Bhatt", "Yash Solanki", "Nidhi Parmar",
              "Dev Raval", "Riya Gohil", "Harsh Chauhan", "Pooja Dave", "Jay Kotak", "Sneha Rana",
              "Karan Zala", "Tanvi Jani", "Om Makwana", "Hetal Dodiya", "Smit Kapadia", "Bhumi Sheth"]


def create_database_if_missing(uri):
    url = make_url(uri)
    if url.get_backend_name() != "mysql":
        return
    engine = create_engine(url._replace(database=None))
    with engine.begin() as conn:
        conn.execute(text(f"CREATE DATABASE IF NOT EXISTS `{url.database}` "
                          "CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci"))
    engine.dispose()
    print(f"Database '{url.database}' is ready.")


def create_admin():
    if User.query.filter_by(role="admin").first():
        print("Admin account already exists - skipped.")
        return
    password = os.environ.get("ADMIN_DEFAULT_PASSWORD") or secrets.token_urlsafe(9) + "1a"
    admin = User(username="admin", email="admin@example.com", role="admin", full_name="System Administrator")
    admin.set_password(password)
    db.session.add(admin)
    db.session.commit()
    print("\n=== ADMIN ACCOUNT CREATED ===")
    print("Username: admin")
    print(f"Password: {password}")
    print("(Change it after the first login from 'My Profile'.)\n")


def create_demo_data(app):
    if Student.query.filter(Student.student_code.like("DEMO%")).first():
        print("Demo data already exists - skipped.")
        return
    random.seed(7)
    class_a = ClassRoom(name="BCA Sem 6", division="A", department="Computer Applications", semester=6)
    class_b = ClassRoom(name="BCA Sem 6", division="B", department="Computer Applications", semester=6)
    db.session.add_all([class_a, class_b])
    subjects = [Subject(code=c, name=n, semester=6) for c, n in [
        ("BCA601", "Python Programming"), ("BCA602", "Web Technologies"), ("BCA603", "Software Engineering"),
        ("BCA604", "Machine Learning Basics"), ("BCA605", "Database Administration"), ("BCA606", "Project Work")]]
    db.session.add_all(subjects)
    user = User(username="teacher1", email="teacher1@example.com", role="teacher",
                full_name="Demo Teacher", is_approved=True)
    user.set_password(DEMO_PASSWORD)
    db.session.add(user)
    db.session.flush()
    teacher = Teacher(user_id=user.id, employee_code="EMP001", department="Computer Applications")
    db.session.add(teacher)
    db.session.flush()
    class_a.teacher_id = teacher.id            # teacher1 only sees class A students
    for s in subjects[:3]:
        s.teacher_id = teacher.id

    df = pd.read_csv(os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))),
                                  "datasets", "student_performance.csv")).dropna().head(len(DEMO_NAMES))
    settings = load_settings(app.config["SETTINGS_FILE"])
    model_ok = os.path.exists(app.config["MODEL_PATH"])
    now = datetime.now()
    for i, (_, row) in enumerate(df.iterrows()):
        code = f"DEMO{i + 1:03d}"
        name = DEMO_NAMES[i]
        u = User(username=code, email=f"{code.lower()}@example.com", role="student", full_name=name)
        u.set_password(DEMO_PASSWORD)
        db.session.add(u)
        db.session.flush()
        st = Student(student_code=code, user_id=u.id, full_name=name, email=u.email, course="BCA",
                     department="Computer Applications", semester=6, academic_year="2025-26",
                     class_id=(class_a if i % 2 == 0 else class_b).id)
        db.session.add(st)
        db.session.flush()
        feats = {f: (int(row[f]) if f == "assignments_completed" else float(row[f])) for f in FEATURES}
        # previous semester record (with an actual final result)
        db.session.add(StudentAcademicRecord(
            student_id=st.id, semester=5, subject_id=None, created_by=user.id,
            created_at=now - timedelta(days=150),
            attendance_percentage=min(100, max(0, feats["attendance_percentage"] + random.uniform(-6, 6))),
            previous_semester_percentage=feats["previous_semester_percentage"],
            internal_marks=feats["previous_exam_marks"], assignment_marks=feats["assignment_marks"],
            practical_marks=feats["practical_marks"], study_hours_per_day=feats["study_hours_per_day"],
            assignments_completed=feats["assignments_completed"],
            previous_exam_marks=feats["previous_semester_percentage"],
            final_exam_marks=feats["previous_exam_marks"]))
        # current semester records, one per subject (first 3 subjects)
        for s in subjects[:3]:
            jitter = lambda v: round(min(100, max(0, v + random.uniform(-5, 5))), 1)
            db.session.add(StudentAcademicRecord(
                student_id=st.id, semester=6, subject_id=s.id, created_by=user.id,
                created_at=now - timedelta(days=20),
                attendance_percentage=jitter(feats["attendance_percentage"]),
                previous_semester_percentage=feats["previous_semester_percentage"],
                internal_marks=jitter(feats["internal_marks"]), assignment_marks=jitter(feats["assignment_marks"]),
                practical_marks=jitter(feats["practical_marks"]), study_hours_per_day=feats["study_hours_per_day"],
                assignments_completed=feats["assignments_completed"],
                previous_exam_marks=feats["previous_exam_marks"]))
        if model_ok:
            for months_ago in (2, 1, 0):
                f2 = dict(feats)
                f2["internal_marks"] = round(min(100, max(0, f2["internal_marks"] - months_ago * 3)), 1)
                marks = predict_marks(f2, app.config["MODEL_PATH"])
                p = Prediction(student_id=st.id, predicted_by=user.id, predicted_marks=marks,
                               category=categorize(marks, settings["thresholds"]), model_name="best_model",
                               created_at=now - timedelta(days=30 * months_ago + 1), **f2)
                db.session.add(p)
                db.session.flush()
                for r in generate_recommendations(f2):
                    db.session.add(Recommendation(prediction_id=p.id, student_id=st.id, **r))
    db.session.commit()
    print(f"\nDemo data created ({len(df)} SYNTHETIC students). Demo logins (password for all: {DEMO_PASSWORD}):")
    print("  teacher1  (sees only class A)   |   DEMO001 ... DEMO024  (students)")
    if not model_ok:
        print("  NOTE: model not trained yet - run 'python -m ml.train_model' then make predictions from the app.")


if __name__ == "__main__":
    app = create_app()
    create_database_if_missing(app.config["SQLALCHEMY_DATABASE_URI"])
    with app.app_context():
        db.create_all()
        print("All tables created.")
        create_admin()
        if "--demo" in sys.argv:
            create_demo_data(app)
