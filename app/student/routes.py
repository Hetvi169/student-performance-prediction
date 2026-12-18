from flask import Blueprint, abort, render_template
from flask_login import current_user

from app.decorators import role_required
from app.queries import student_analysis
from app.services import generate_recommendations, FEATURES

bp = Blueprint("student", __name__, url_prefix="/student")


@bp.route("/dashboard")
@role_required("student")
def dashboard():
    student = current_user.student
    if student is None:
        abort(404)
    rec = student.latest_record
    recommendations = []
    if rec is not None:
        recommendations = generate_recommendations({f: getattr(rec, f) for f in FEATURES})
    return render_template("student/dashboard.html", student=student, rec=rec,
                           prediction=student.latest_prediction, recommendations=recommendations,
                           history=list(reversed(student.predictions))[:5],
                           analysis=student_analysis(student))
