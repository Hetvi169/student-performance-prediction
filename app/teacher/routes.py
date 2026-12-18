from flask import Blueprint, current_app, render_template
from flask_login import current_user

from app.decorators import role_required
from app.extensions import db
from app.models import ClassRoom, Student
from app.queries import dashboard_stats, support_list, visible_class_ids
from app.services import load_settings


bp = Blueprint("teacher", __name__, url_prefix="/teacher")


def _settings():
    return load_settings(current_app.config["SETTINGS_FILE"])


@bp.route("/dashboard")
@role_required("teacher")
def dashboard():
    settings = _settings()
    stats = dashboard_stats(current_user, settings)
    support = support_list(current_user, settings["support_threshold"])[:5]
    return render_template("teacher/dashboard.html", stats=stats, support=support)


@bp.route("/support")
@role_required("teacher", "admin")
def support():
    settings = _settings()
    items = support_list(current_user, settings["support_threshold"])
    return render_template("teacher/support.html", items=items)


@bp.route("/classes")
@role_required("teacher", "admin")
def classes():
    rows = []
    for cid in visible_class_ids(current_user):
        c = db.session.get(ClassRoom, cid)
        students = Student.query.filter_by(class_id=cid).all()
        preds = [s.latest_prediction.predicted_marks for s in students if s.latest_prediction]
        atts = [s.latest_record.attendance_percentage for s in students if s.latest_record]
        rows.append({
            "classroom": c, "count": len(students),
            "avg_pred": round(sum(preds) / len(preds), 1) if preds else None,
            "avg_att": round(sum(atts) / len(atts), 1) if atts else None,
        })
    return render_template("teacher/classes.html", rows=rows)
