"""Prediction form, result, history, comparison, analysis and recommendations."""
from datetime import datetime, timedelta

from flask import (Blueprint, abort, current_app, flash, redirect, render_template, request, url_for)
from flask_login import current_user, login_required

from app.decorators import role_required
from app.extensions import db
from app.models import Prediction, Recommendation, Student
from app.queries import (get_student_or_403, log_activity, student_analysis,
                         visible_predictions_query, visible_students_query)
from app.services import (FEATURES, categorize, generate_recommendations, load_settings,
                          validate_academic_inputs)
from ml.predict import predict_marks

bp = Blueprint("prediction", __name__, url_prefix="/prediction")


def _settings():
    return load_settings(current_app.config["SETTINGS_FILE"])


def _get_prediction_or_403(prediction_id):
    p = db.session.get(Prediction, prediction_id) or abort(404)
    get_student_or_403(p.student_id)
    return p


# ------------------------------------------------------------------- new
@bp.route("/new", methods=["GET", "POST"])
@role_required("admin", "teacher")
def new():
    students = visible_students_query(current_user).order_by(Student.full_name).all()
    values = {}
    selected = request.values.get("student_id", "")
    if request.method == "POST":
        errors = []
        student = None
        if selected.isdigit():
            student = visible_students_query(current_user).filter(Student.id == int(selected)).first()
        if student is None:
            errors.append("Please choose a valid student.")
        clean, input_errors = validate_academic_inputs(request.form)
        errors += input_errors
        if errors:
            for e in errors:
                flash(e, "danger")
            return render_template("prediction/form.html", students=students, values=request.form,
                                   selected=selected), 400
        try:
            marks = predict_marks(clean, current_app.config["MODEL_PATH"])
        except FileNotFoundError:
            flash("The ML model has not been trained yet. Ask the admin to train it "
                  "(python -m ml.train_model).", "danger")
            return render_template("prediction/form.html", students=students, values=request.form,
                                   selected=selected), 503
        category = categorize(marks, _settings()["thresholds"])
        pred = Prediction(student_id=student.id, predicted_by=current_user.id, predicted_marks=marks,
                          category=category, model_name="best_model", **clean)
        db.session.add(pred)
        db.session.flush()
        for r in generate_recommendations(clean):
            db.session.add(Recommendation(prediction_id=pred.id, student_id=student.id, **r))
        log_activity("prediction_made", f"Predicted {marks} for {student.student_code}")
        db.session.commit()
        return redirect(url_for("prediction.result", prediction_id=pred.id))

    if selected.isdigit():
        student = visible_students_query(current_user).filter(Student.id == int(selected)).first()
        if student and student.latest_record:
            values = {f: getattr(student.latest_record, f) for f in FEATURES}
    return render_template("prediction/form.html", students=students, values=values, selected=selected)


# ---------------------------------------------------------------- result
@bp.route("/result/<int:prediction_id>")
@login_required
def result(prediction_id):
    p = _get_prediction_or_403(prediction_id)
    inputs = {f: getattr(p, f) for f in FEATURES}
    return render_template("prediction/result.html", p=p, inputs=inputs,
                           recommendations=p.recommendations)


# --------------------------------------------------------------- history
@bp.route("/history")
@login_required
def history():
    q = visible_predictions_query(current_user)
    student_id = request.args.get("student_id", "")
    category = request.args.get("category", "")
    date_from = request.args.get("date_from", "")
    date_to = request.args.get("date_to", "")
    if student_id.isdigit():
        q = q.filter(Prediction.student_id == int(student_id))
    if category:
        q = q.filter(Prediction.category == category)
    try:
        if date_from:
            q = q.filter(Prediction.created_at >= datetime.strptime(date_from, "%Y-%m-%d"))
        if date_to:
            q = q.filter(Prediction.created_at < datetime.strptime(date_to, "%Y-%m-%d") + timedelta(days=1))
    except ValueError:
        flash("Dates must be in YYYY-MM-DD format.", "warning")
    page = request.args.get("page", 1, type=int)
    pagination = q.order_by(Prediction.created_at.desc()).paginate(page=page, per_page=15, error_out=False)
    students = visible_students_query(current_user).order_by(Student.full_name).all() \
        if current_user.role != "student" else []
    return render_template("prediction/history.html", pagination=pagination, students=students,
                           filters=request.args)


@bp.route("/compare")
@login_required
def compare():
    ids = [request.args.get("a", ""), request.args.get("b", "")]
    if not all(i.isdigit() for i in ids):
        flash("Select exactly two predictions to compare.", "warning")
        return redirect(url_for("prediction.history"))
    a, b = (_get_prediction_or_403(int(i)) for i in ids)
    if a.student_id != b.student_id:
        flash("You can only compare predictions of the same student.", "warning")
        return redirect(url_for("prediction.history"))
    if a.created_at > b.created_at:
        a, b = b, a
    rows = [(f, getattr(a, f), getattr(b, f)) for f in FEATURES]
    return render_template("prediction/compare.html", a=a, b=b, rows=rows)


@bp.route("/<int:prediction_id>/delete", methods=["POST"])
@role_required("admin", "teacher")
def delete(prediction_id):
    p = _get_prediction_or_403(prediction_id)
    db.session.delete(p)
    log_activity("prediction_deleted", f"Prediction {prediction_id} deleted")
    db.session.commit()
    flash("Prediction deleted.", "success")
    return redirect(url_for("prediction.history"))


# ------------------------------------------------- analysis & recommendations
def _pick_student():
    """Return (student, all_students_for_dropdown)."""
    if current_user.role == "student":
        return current_user.student, []
    students = visible_students_query(current_user).order_by(Student.full_name).all()
    sid = request.args.get("student_id", "")
    chosen = None
    if sid.isdigit():
        chosen = get_student_or_403(int(sid))
    return chosen, students


@bp.route("/analysis")
@login_required
def analysis():
    student, students = _pick_student()
    data = student_analysis(student) if student else None
    return render_template("prediction/analysis.html", student=student, students=students, data=data)


@bp.route("/recommendations")
@login_required
def recommendations():
    student, students = _pick_student()
    recs, source = [], None
    if student:
        pred = student.latest_prediction
        if pred and pred.recommendations:
            recs, source = pred.recommendations, f"latest prediction ({pred.created_at:%d %b %Y})"
        elif student.latest_record:
            rec = student.latest_record
            recs = generate_recommendations({f: getattr(rec, f) for f in FEATURES})
            source = "latest academic record"
    return render_template("prediction/recommendations.html", student=student, students=students,
                           recs=recs, source=source)
