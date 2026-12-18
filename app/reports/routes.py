from flask import Blueprint, Response, abort, render_template
from flask_login import current_user, login_required

from app.models import ClassRoom, Prediction, Student
from app.queries import (log_activity, visible_class_ids, visible_predictions_query,
                         visible_students_query)
from app.extensions import db
from app.reports.builders import build
from app.reports.renderers import render_csv, render_pdf

bp = Blueprint("reports", __name__, url_prefix="/reports")


@bp.route("/")
@login_required
def index():
    students = visible_students_query(current_user).order_by(Student.full_name).all()
    class_ids = visible_class_ids(current_user)
    classes = ClassRoom.query.filter(ClassRoom.id.in_(class_ids)).all() if class_ids else []
    semesters = sorted({s.semester for s in students})
    latest = visible_predictions_query(current_user).order_by(Prediction.created_at.desc()).limit(10).all()
    return render_template("reports/index.html", students=students, classes=classes,
                           semesters=semesters, predictions=latest)


@bp.route("/<kind>/<int:ident>/<fmt>")
@login_required
def download(kind, ident, fmt):
    if fmt not in ("pdf", "csv", "print"):
        abort(404)
    report = build(kind, ident)
    log_activity("report_generated", f"{kind} report ({fmt}) id={ident}")
    db.session.commit()
    if fmt == "pdf":
        return Response(render_pdf(report), mimetype="application/pdf",
                        headers={"Content-Disposition": f"attachment; filename={kind}_{ident}_report.pdf"})
    if fmt == "csv":
        return Response(render_csv(report), mimetype="text/csv",
                        headers={"Content-Disposition": f"attachment; filename={kind}_{ident}_report.csv"})
    return render_template("reports/print.html", report=report)
