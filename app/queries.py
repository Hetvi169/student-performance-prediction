"""Database query helpers: access scoping and dashboard/chart data."""
from collections import defaultdict

from flask import abort
from flask_login import current_user
from sqlalchemy import false

from app.extensions import db
from app.models import (ActivityLog, ClassRoom, Prediction, Student, StudentAcademicRecord,
                        Subject, Teacher)


def log_activity(action, details=None, user_id=None):
    uid = user_id if user_id is not None else (current_user.id if current_user.is_authenticated else None)
    db.session.add(ActivityLog(user_id=uid, action=action, details=(details or "")[:255]))


# ------------------------------------------------------------ access control
def visible_students_query(user):
    """Admin: all. Teacher: students of assigned classes. Student: only self."""
    q = Student.query
    if user.role == "admin":
        return q
    if user.role == "teacher":
        class_ids = [c.id for c in user.teacher.classes] if user.teacher else []
        return q.filter(Student.class_id.in_(class_ids)) if class_ids else q.filter(false())
    return q.filter(Student.user_id == user.id)


def get_student_or_403(student_id):
    student = visible_students_query(current_user).filter(Student.id == student_id).first()
    if student is None:
        abort(403)
    return student


def visible_class_ids(user):
    if user.role == "admin":
        return [c.id for c in ClassRoom.query.all()]
    if user.role == "teacher" and user.teacher:
        return [c.id for c in user.teacher.classes]
    return []


def visible_predictions_query(user):
    ids = [s.id for s in visible_students_query(user).with_entities(Student.id).all()]
    if not ids:
        return Prediction.query.filter(false())
    return Prediction.query.filter(Prediction.student_id.in_(ids))


# ------------------------------------------------------------------ support
def needs_support(student, support_threshold):
    """A student 'may need additional support' if the latest prediction is below the
    configured threshold OR latest attendance is below 75%. Shown with the reason."""
    reasons = []
    p, r = student.latest_prediction, student.latest_record
    if p is not None and p.predicted_marks < support_threshold:
        reasons.append(f"Predicted marks {p.predicted_marks:.1f} < {support_threshold:g}")
    if r is not None and r.attendance_percentage < 75:
        reasons.append(f"Attendance {r.attendance_percentage:.1f}% < 75%")
    return reasons


def support_list(user, support_threshold):
    out = []
    for s in visible_students_query(user).order_by(Student.full_name).all():
        reasons = needs_support(s, support_threshold)
        if reasons:
            out.append((s, reasons))
    return out


# ------------------------------------------------------------- chart data
def dashboard_stats(user, settings):
    from app.services import categorize
    students = visible_students_query(user).all()
    latest_preds = [s.latest_prediction for s in students if s.latest_prediction]
    latest_recs = [s.latest_record for s in students if s.latest_record]
    thresholds = settings["thresholds"]

    def avg(values):
        values = list(values)
        return round(sum(values) / len(values), 1) if values else 0

    cats = ["Excellent", "Very Good", "Good", "Average", "Needs Improvement"]
    dist = {c: 0 for c in cats}
    for p in latest_preds:
        dist[categorize(p.predicted_marks, thresholds)] += 1

    att_bins = {"Below 60": 0, "60-74": 0, "75-89": 0, "90-100": 0}
    for r in latest_recs:
        a = r.attendance_percentage
        key = "Below 60" if a < 60 else "60-74" if a < 75 else "75-89" if a < 90 else "90-100"
        att_bins[key] += 1

    class_avg = defaultdict(list)
    for s in students:
        if s.latest_prediction and s.classroom:
            class_avg[s.classroom.label].append(s.latest_prediction.predicted_marks)

    monthly = defaultdict(list)
    for p in visible_predictions_query(user).all():
        monthly[p.created_at.strftime("%Y-%m")].append(p.predicted_marks)

    return {
        "total_students": len(students),
        "avg_internal": avg(r.internal_marks for r in latest_recs),
        "avg_attendance": avg(r.attendance_percentage for r in latest_recs),
        "avg_predicted": avg(p.predicted_marks for p in latest_preds),
        "total_predictions": visible_predictions_query(user).count(),
        "support_count": len(support_list(user, settings["support_threshold"])),
        "charts": {
            "distribution": {"labels": cats, "values": [dist[c] for c in cats]},
            "attendance": {"labels": list(att_bins), "values": list(att_bins.values())},
            "class_avg": {"labels": list(class_avg), "values": [round(sum(v) / len(v), 1) for v in class_avg.values()]},
            "monthly": {"labels": sorted(monthly), "values": [round(sum(monthly[m]) / len(monthly[m]), 1) for m in sorted(monthly)]},
        },
    }


def student_analysis(student):
    """Chart data for one student (used by analysis page and student dashboard)."""
    recs = student.records
    preds = student.predictions
    # semester-wise averages
    sem = defaultdict(lambda: {"internal": [], "final": []})
    for r in recs:
        sem[r.semester]["internal"].append(r.internal_marks)
        if r.final_exam_marks is not None:
            sem[r.semester]["final"].append(r.final_exam_marks)
    sem_labels = sorted(sem)
    avg = lambda v: round(sum(v) / len(v), 1) if v else None
    # subject-wise
    subj = defaultdict(list)
    for r in recs:
        if r.subject:
            subj[r.subject.name].append(r.internal_marks)
    # class average for comparison (latest predictions in same class)
    class_avg = None
    if student.class_id:
        vals = [s.latest_prediction.predicted_marks for s in Student.query.filter_by(class_id=student.class_id).all()
                if s.latest_prediction]
        class_avg = round(sum(vals) / len(vals), 1) if vals else None
    return {
        "semester": {"labels": [f"Sem {s}" for s in sem_labels],
                     "internal": [avg(sem[s]["internal"]) for s in sem_labels],
                     "final": [avg(sem[s]["final"]) for s in sem_labels]},
        "subjects": {"labels": list(subj), "values": [avg(v) for v in subj.values()]},
        "attendance_vs_marks": [{"x": r.attendance_percentage, "y": r.internal_marks} for r in recs],
        "internal_vs_final": [{"x": r.internal_marks, "y": r.final_exam_marks} for r in recs if r.final_exam_marks is not None],
        "study_vs_perf": [{"x": p.study_hours_per_day, "y": p.predicted_marks} for p in preds],
        "predictions": {"labels": [p.created_at.strftime("%d %b %H:%M") for p in preds],
                        "values": [p.predicted_marks for p in preds]},
        "class_average": class_avg,
        "latest_prediction": preds[-1].predicted_marks if preds else None,
    }
