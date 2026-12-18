"""Build report dictionaries from the database (with access control)."""
from collections import defaultdict

from flask import abort, current_app
from flask_login import current_user

from app.extensions import db
from app.models import ClassRoom, Prediction, Student
from app.queries import get_student_or_403, needs_support, visible_class_ids, visible_students_query
from app.services import FIELD_META, FEATURES, categorize, load_settings

RECORD_HEADERS = ["Date", "Sem", "Subject", "Attend %", "Prev Sem %", "Internal", "Assign", "Practical",
                  "Study h/d", "Assign done", "Prev Exam", "Final (actual)"]


def _settings():
    return load_settings(current_app.config["SETTINGS_FILE"])


def _record_rows(records):
    return [[r.created_at.strftime("%Y-%m-%d"), r.semester, r.subject.name if r.subject else "-",
             r.attendance_percentage, r.previous_semester_percentage, r.internal_marks, r.assignment_marks,
             r.practical_marks, r.study_hours_per_day, r.assignments_completed, r.previous_exam_marks,
             r.final_exam_marks] for r in records]


def _prediction_rows(preds):
    return [[p.created_at.strftime("%Y-%m-%d %H:%M"), p.predicted_marks, p.category] for p in preds]


def _student_meta(s):
    return [("Student ID", s.student_code), ("Name", s.full_name), ("Course", s.course),
            ("Department", s.department), ("Semester", s.semester), ("Academic year", s.academic_year),
            ("Class", s.classroom.label if s.classroom else "-")]


def student_report(student_id):
    s = get_student_or_403(student_id)
    return {"title": "Individual Student Performance Report", "subtitle": s.full_name, "meta": _student_meta(s),
            "tables": [
                {"heading": "Academic records", "headers": RECORD_HEADERS, "rows": _record_rows(s.records)},
                {"heading": "Prediction history", "headers": ["Date", "Predicted marks", "Category"],
                 "rows": _prediction_rows(s.predictions)}]}


def progress_report(student_id):
    s = get_student_or_403(student_id)
    sem = defaultdict(lambda: defaultdict(list))
    for r in s.records:
        for key in ("attendance_percentage", "internal_marks", "final_exam_marks"):
            v = getattr(r, key)
            if v is not None:
                sem[r.semester][key].append(v)
    avg = lambda v: round(sum(v) / len(v), 1) if v else None
    rows = [[f"Semester {k}", avg(v["attendance_percentage"]), avg(v["internal_marks"]), avg(v["final_exam_marks"])]
            for k, v in sorted(sem.items())]
    return {"title": "Academic Progress Report", "subtitle": s.full_name, "meta": _student_meta(s),
            "tables": [
                {"heading": "Semester-wise averages",
                 "headers": ["Semester", "Avg attendance %", "Avg internal", "Avg final (actual)"], "rows": rows},
                {"heading": "Predicted marks over time", "headers": ["Date", "Predicted marks", "Category"],
                 "rows": _prediction_rows(s.predictions)}]}


def prediction_report(prediction_id):
    p = db.session.get(Prediction, prediction_id) or abort(404)
    s = get_student_or_403(p.student_id)
    return {"title": "Student Performance Prediction Report", "subtitle": s.full_name,
            "meta": _student_meta(s) + [("Predicted marks (estimate)", p.predicted_marks),
                                        ("Category", p.category),
                                        ("Predicted on", p.created_at.strftime("%d %b %Y %H:%M"))],
            "tables": [
                {"heading": "Input indicators", "headers": ["Indicator", "Value"],
                 "rows": [[FIELD_META[f][0], getattr(p, f)] for f in FEATURES]},
                {"heading": "Study recommendations", "headers": ["Indicator", "Suggestion", "Priority"],
                 "rows": [[r.indicator, r.message, r.severity] for r in p.recommendations]}]}


def _students_table(students, settings):
    rows = []
    for s in students:
        rec, pred = s.latest_record, s.latest_prediction
        support = "; ".join(needs_support(s, settings["support_threshold"])) or "-"
        rows.append([s.student_code, s.full_name, rec.attendance_percentage if rec else None,
                     rec.internal_marks if rec else None, pred.predicted_marks if pred else None,
                     pred.category if pred else "-", support])
    return {"headers": ["Student ID", "Name", "Attendance %", "Internal", "Predicted", "Category",
                        "May need support because"], "rows": rows}


def class_report(class_id):
    if class_id not in visible_class_ids(current_user):
        abort(403)
    c = db.session.get(ClassRoom, class_id) or abort(404)
    settings = _settings()
    students = Student.query.filter_by(class_id=c.id).order_by(Student.full_name).all()
    table = _students_table(students, settings)
    preds = [s.latest_prediction.predicted_marks for s in students if s.latest_prediction]
    return {"title": "Class-wise Performance Report", "subtitle": c.label,
            "meta": [("Department", c.department), ("Semester", c.semester), ("Students", len(students)),
                     ("Class average (predicted)", round(sum(preds) / len(preds), 1) if preds else None)],
            "tables": [{"heading": "Students", **table}]}


def semester_report(semester):
    if current_user.role not in ("admin", "teacher"):
        abort(403)
    settings = _settings()
    students = visible_students_query(current_user).filter(Student.semester == semester) \
        .order_by(Student.full_name).all()
    table = _students_table(students, settings)
    cats = defaultdict(int)
    for s in students:
        if s.latest_prediction:
            cats[categorize(s.latest_prediction.predicted_marks, settings["thresholds"])] += 1
    return {"title": "Semester-wise Performance Report", "subtitle": f"Semester {semester}",
            "meta": [("Students", len(students))],
            "tables": [{"heading": "Category summary", "headers": ["Category", "Students"],
                        "rows": [[k, v] for k, v in cats.items()]},
                       {"heading": "Students", **table}]}


def build(kind, ident):
    builders = {"student": student_report, "progress": progress_report, "prediction": prediction_report,
                "class": class_report, "semester": semester_report}
    if kind not in builders:
        abort(404)
    return builders[kind](ident)
