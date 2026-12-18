"""Admin: dashboard, teachers, classes, subjects, datasets/model training, settings, logs."""
import json
import os
import shutil
import uuid
from datetime import datetime

import pandas as pd
from flask import Blueprint, current_app, flash, redirect, render_template, request, url_for, abort
from flask_login import current_user
from sqlalchemy.exc import IntegrityError
from werkzeug.utils import secure_filename

from app.decorators import role_required
from app.extensions import db
from app.models import (ActivityLog, ClassRoom, ContactMessage, Prediction, Student, Subject, Teacher, UploadedDataset, User)
from app.queries import dashboard_stats, log_activity
from app.services import (load_settings, password_problem, save_settings, valid_email, valid_username,
                          validate_thresholds)
from ml.preprocessing import FEATURE_COLUMNS, TARGET_COLUMN, inspect_dataset, validate_columns
from ml.train_model import train_and_save

bp = Blueprint("admin", __name__, url_prefix="/admin")


def _settings():
    return load_settings(current_app.config["SETTINGS_FILE"])


# -------------------------------------------------------------- dashboard
@bp.route("/dashboard")
@role_required("admin")
def dashboard():
    stats = dashboard_stats(current_user, _settings())
    recent = ActivityLog.query.order_by(ActivityLog.created_at.desc(), ActivityLog.id.desc()).limit(8).all()
    return render_template("admin/dashboard.html", stats=stats, recent=recent,
                           total_teachers=Teacher.query.count(), total_subjects=Subject.query.count())


# --------------------------------------------------------------- teachers
@bp.route("/teachers")
@role_required("admin")
def teachers():
    return render_template("admin/teachers.html", teachers=Teacher.query.join(User).order_by(User.full_name).all())


def _teacher_form_errors(form, teacher=None):
    errors = []
    username = form.get("username", "").strip()
    email = form.get("email", "").strip().lower()
    code = form.get("employee_code", "").strip()
    if len(form.get("full_name", "").strip()) < 2:
        errors.append("Full name is required.")
    if teacher is None and not valid_username(username):
        errors.append("Username must be 3-30 characters (letters, digits, . _ -).")
    if not valid_email(email):
        errors.append("Enter a valid email address.")
    if not code or not form.get("department", "").strip():
        errors.append("Employee code and department are required.")
    pw = form.get("password", "")
    if teacher is None or pw:
        problem = password_problem(pw)
        if problem:
            errors.append(problem)
    uid = teacher.user_id if teacher else None
    if teacher is None and User.query.filter_by(username=username).first():
        errors.append("That username is already taken.")
    if User.query.filter(User.email == email, User.id != uid).first():
        errors.append("That email is already registered.")
    if Teacher.query.filter(Teacher.employee_code == code, Teacher.id != (teacher.id if teacher else 0)).first():
        errors.append("That employee code is already used.")
    return errors


def _apply_assignments(teacher, form):
    subject_ids = {int(x) for x in form.getlist("subject_ids") if x.isdigit()}
    class_ids = {int(x) for x in form.getlist("class_ids") if x.isdigit()}
    for s in list(teacher.subjects):
        if s.id not in subject_ids:
            s.teacher_id = None
    for c in list(teacher.classes):
        if c.id not in class_ids:
            c.teacher_id = None
    for s in Subject.query.filter(Subject.id.in_(subject_ids)).all() if subject_ids else []:
        s.teacher_id = teacher.id
    for c in ClassRoom.query.filter(ClassRoom.id.in_(class_ids)).all() if class_ids else []:
        c.teacher_id = teacher.id


@bp.route("/teachers/add", methods=["GET", "POST"])
@role_required("admin")
def teacher_add():
    ctx = dict(teacher=None, subjects=Subject.query.all(), classes=ClassRoom.query.all())
    if request.method == "POST":
        errors = _teacher_form_errors(request.form)
        if errors:
            for e in errors:
                flash(e, "danger")
            return render_template("admin/teacher_form.html", values=request.form, **ctx), 400
        f = request.form
        user = User(username=f["username"].strip(), email=f["email"].strip().lower(), role="teacher",
                    full_name=f["full_name"].strip(), is_approved=True)
        user.set_password(f["password"])
        db.session.add(user)
        db.session.flush()
        teacher = Teacher(user_id=user.id, employee_code=f["employee_code"].strip(),
                          department=f["department"].strip(), phone=f.get("phone", "").strip() or None)
        db.session.add(teacher)
        db.session.flush()
        _apply_assignments(teacher, f)
        log_activity("teacher_added", f"Added teacher {user.username}")
        db.session.commit()
        flash("Teacher added.", "success")
        return redirect(url_for("admin.teachers"))
    return render_template("admin/teacher_form.html", values={}, **ctx)


@bp.route("/teachers/<int:teacher_id>/edit", methods=["GET", "POST"])
@role_required("admin")
def teacher_edit(teacher_id):
    teacher = db.session.get(Teacher, teacher_id) or abort(404)
    ctx = dict(teacher=teacher, subjects=Subject.query.all(), classes=ClassRoom.query.all())
    if request.method == "POST":
        errors = _teacher_form_errors(request.form, teacher)
        if errors:
            for e in errors:
                flash(e, "danger")
            return render_template("admin/teacher_form.html", values=request.form, **ctx), 400
        f = request.form
        teacher.user.full_name = f["full_name"].strip()
        teacher.user.email = f["email"].strip().lower()
        teacher.user.is_approved = bool(f.get("is_approved"))
        teacher.employee_code = f["employee_code"].strip()
        teacher.department = f["department"].strip()
        teacher.phone = f.get("phone", "").strip() or None
        if f.get("password"):
            teacher.user.set_password(f["password"])
        _apply_assignments(teacher, f)
        log_activity("teacher_updated", f"Updated teacher {teacher.user.username}")
        db.session.commit()
        flash("Teacher updated.", "success")
        return redirect(url_for("admin.teachers"))
    values = {"full_name": teacher.user.full_name, "username": teacher.user.username, "email": teacher.user.email,
              "employee_code": teacher.employee_code, "department": teacher.department,
              "phone": teacher.phone or "", "is_approved": teacher.user.is_approved}
    return render_template("admin/teacher_form.html", values=values, **ctx)


@bp.route("/teachers/<int:teacher_id>/approve", methods=["POST"])
@role_required("admin")
def teacher_approve(teacher_id):
    teacher = db.session.get(Teacher, teacher_id) or abort(404)
    teacher.user.is_approved = not teacher.user.is_approved
    log_activity("teacher_approval", f"{teacher.user.username} approved={teacher.user.is_approved}")
    db.session.commit()
    flash("Teacher approved." if teacher.user.is_approved else "Teacher access suspended.", "success")
    return redirect(url_for("admin.teachers"))


@bp.route("/teachers/<int:teacher_id>/delete", methods=["POST"])
@role_required("admin")
def teacher_delete(teacher_id):
    teacher = db.session.get(Teacher, teacher_id) or abort(404)
    name = teacher.user.username
    for s in teacher.subjects:
        s.teacher_id = None
    for c in teacher.classes:
        c.teacher_id = None
    db.session.delete(teacher.user)
    log_activity("teacher_deleted", f"Deleted teacher {name}")
    db.session.commit()
    flash("Teacher deleted.", "success")
    return redirect(url_for("admin.teachers"))


# ---------------------------------------------------------- classes/subjects
@bp.route("/classes", methods=["GET", "POST"])
@role_required("admin")
def classes():
    if request.method == "POST":
        name = request.form.get("name", "").strip()
        division = request.form.get("division", "A").strip() or "A"
        dept = request.form.get("department", "").strip()
        sem = request.form.get("semester", "")
        if not name or not dept or not sem.isdigit() or not 1 <= int(sem) <= 12:
            flash("Name, department and a semester (1-12) are required.", "danger")
        elif ClassRoom.query.filter_by(name=name, division=division).first():
            flash("That class and division already exist.", "danger")
        else:
            db.session.add(ClassRoom(name=name, division=division, department=dept, semester=int(sem)))
            log_activity("class_added", f"Added class {name}-{division}")
            db.session.commit()
            flash("Class added.", "success")
        return redirect(url_for("admin.classes"))
    return render_template("admin/classes.html", classes=ClassRoom.query.order_by(ClassRoom.name).all())


@bp.route("/classes/<int:class_id>/delete", methods=["POST"])
@role_required("admin")
def class_delete(class_id):
    c = db.session.get(ClassRoom, class_id) or abort(404)
    for s in c.students:
        s.class_id = None
    db.session.delete(c)
    log_activity("class_deleted", f"Deleted class {c.label}")
    db.session.commit()
    flash("Class deleted. Its students are now unassigned.", "success")
    return redirect(url_for("admin.classes"))


@bp.route("/subjects", methods=["GET", "POST"])
@role_required("admin")
def subjects():
    if request.method == "POST":
        code = request.form.get("code", "").strip().upper()
        name = request.form.get("name", "").strip()
        sem = request.form.get("semester", "")
        if not code or not name or not sem.isdigit() or not 1 <= int(sem) <= 12:
            flash("Code, name and a semester (1-12) are required.", "danger")
        elif Subject.query.filter_by(code=code).first():
            flash("That subject code already exists.", "danger")
        else:
            db.session.add(Subject(code=code, name=name, semester=int(sem)))
            log_activity("subject_added", f"Added subject {code}")
            db.session.commit()
            flash("Subject added.", "success")
        return redirect(url_for("admin.subjects"))
    return render_template("admin/subjects.html", subjects=Subject.query.order_by(Subject.semester, Subject.name).all())


@bp.route("/subjects/<int:subject_id>/delete", methods=["POST"])
@role_required("admin")
def subject_delete(subject_id):
    s = db.session.get(Subject, subject_id) or abort(404)
    db.session.delete(s)
    log_activity("subject_deleted", f"Deleted subject {s.code}")
    db.session.commit()
    flash("Subject deleted.", "success")
    return redirect(url_for("admin.subjects"))


# --------------------------------------------------------------- datasets
def _current_metrics():
    path = current_app.config["METRICS_PATH"]
    if os.path.exists(path):
        try:
            with open(path) as f:
                return json.load(f)
        except (OSError, ValueError):
            return None
    return None


@bp.route("/datasets")
@role_required("admin")
def datasets():
    items = UploadedDataset.query.order_by(UploadedDataset.created_at.desc()).all()
    return render_template("admin/datasets.html", items=items, metrics=_current_metrics(),
                           required=FEATURE_COLUMNS + [TARGET_COLUMN])


@bp.route("/datasets/upload", methods=["POST"])
@role_required("admin")
def dataset_upload():
    file = request.files.get("file")
    if not file or not file.filename:
        flash("Please choose a CSV file.", "danger")
        return redirect(url_for("admin.datasets"))
    original = secure_filename(file.filename)
    if "." not in original or original.rsplit(".", 1)[1].lower() not in current_app.config["ALLOWED_EXTENSIONS"]:
        flash("Only .csv files are allowed.", "danger")
        return redirect(url_for("admin.datasets"))
    stored = f"{uuid.uuid4().hex}.csv"
    path = os.path.join(current_app.config["UPLOAD_FOLDER"], stored)
    file.save(path)

    status, report, rows = "validated", {}, 0
    try:
        df = pd.read_csv(path)
        rows = len(df)
        missing_cols = validate_columns(df)
        if rows == 0:
            status, report = "invalid", {"error": "The file has no data rows."}
        elif missing_cols:
            status, report = "invalid", {"error": "Missing required columns: " + ", ".join(missing_cols)}
        elif rows > 50000:
            status, report = "invalid", {"error": "File has more than 50,000 rows."}
        else:
            report = inspect_dataset(df)
            if sum(report["invalid_values"].values()) > 0.05 * rows * len(FEATURE_COLUMNS):
                status = "invalid"
                report["error"] = "More than 5% of values are outside valid ranges."
    except (UnicodeDecodeError, pd.errors.ParserError, pd.errors.EmptyDataError, ValueError) as exc:
        status, report = "invalid", {"error": f"Could not read the CSV file: {exc}"}

    record = UploadedDataset(original_name=original, stored_name=stored, uploaded_by=current_user.id,
                             row_count=rows, status=status, validation_report=json.dumps(report))
    db.session.add(record)
    log_activity("dataset_uploaded", f"Uploaded {original} ({status})")
    db.session.commit()
    flash("Dataset uploaded and validated." if status == "validated" else
          "Dataset uploaded but it failed validation: " + report.get("error", ""),
          "success" if status == "validated" else "warning")
    return redirect(url_for("admin.dataset_detail", dataset_id=record.id))


@bp.route("/datasets/<int:dataset_id>")
@role_required("admin")
def dataset_detail(dataset_id):
    ds = db.session.get(UploadedDataset, dataset_id) or abort(404)
    path = os.path.join(current_app.config["UPLOAD_FOLDER"], ds.stored_name)
    preview, stats, columns = [], [], []
    if os.path.exists(path):
        try:
            df = pd.read_csv(path)
            columns = list(df.columns)
            preview = df.head(15).fillna("").to_dict("records")
            stats = df.select_dtypes("number").describe().round(2).T.reset_index() \
                .rename(columns={"index": "column"}).to_dict("records")
        except Exception:  # unreadable file: the validation report already explains why
            pass
    return render_template("admin/dataset_detail.html", ds=ds, preview=preview, stats=stats, columns=columns,
                           validation=json.loads(ds.validation_report or "{}"),
                           training=json.loads(ds.training_report) if ds.training_report else None,
                           min_r2=_settings()["min_r2_to_activate"])


@bp.route("/datasets/<int:dataset_id>/train", methods=["POST"])
@role_required("admin")
def dataset_train(dataset_id):
    """Train on the uploaded data WITHOUT replacing the production model (save=False)."""
    ds = db.session.get(UploadedDataset, dataset_id) or abort(404)
    if ds.status == "invalid":
        flash("An invalid dataset cannot be used for training.", "danger")
        return redirect(url_for("admin.dataset_detail", dataset_id=ds.id))
    path = os.path.join(current_app.config["UPLOAD_FOLDER"], ds.stored_name)
    try:
        summary = train_and_save(path, model_dir=os.path.dirname(current_app.config["MODEL_PATH"]), save=False)
    except ValueError as exc:
        flash(str(exc), "danger")
        return redirect(url_for("admin.dataset_detail", dataset_id=ds.id))
    ds.training_report = json.dumps(summary)
    log_activity("dataset_trained", f"Trial training on {ds.original_name}; best={summary['best_model']}")
    db.session.commit()
    flash("Trial training finished. Review the results below before activating the model.", "success")
    return redirect(url_for("admin.dataset_detail", dataset_id=ds.id))


@bp.route("/datasets/<int:dataset_id>/activate", methods=["POST"])
@role_required("admin")
def dataset_activate(dataset_id):
    ds = db.session.get(UploadedDataset, dataset_id) or abort(404)
    if not ds.training_report:
        flash("Run the trial training first and review the results.", "danger")
        return redirect(url_for("admin.dataset_detail", dataset_id=ds.id))
    trial = json.loads(ds.training_report)
    best = next(r for r in trial["results"] if r["model"] == trial["best_model"])
    min_r2 = _settings()["min_r2_to_activate"]
    if best["r2"] < min_r2:
        flash(f"Best R2 ({best['r2']}) is below the required minimum ({min_r2}). Model NOT replaced.", "danger")
        return redirect(url_for("admin.dataset_detail", dataset_id=ds.id))
    model_dir = os.path.dirname(current_app.config["MODEL_PATH"])
    if os.path.exists(current_app.config["MODEL_PATH"]):   # keep a backup of the old model
        backup = os.path.join(model_dir, f"backup_{datetime.now():%Y%m%d_%H%M%S}.joblib")
        shutil.copy2(current_app.config["MODEL_PATH"], backup)
    path = os.path.join(current_app.config["UPLOAD_FOLDER"], ds.stored_name)
    try:
        summary = train_and_save(path, model_dir=model_dir, save=True, min_r2_to_save=min_r2)
    except ValueError as exc:
        flash(str(exc), "danger")
        return redirect(url_for("admin.dataset_detail", dataset_id=ds.id))
    ds.training_report = json.dumps(summary)
    ds.status = "activated"
    log_activity("model_activated", f"Activated model from {ds.original_name}: {summary['best_model']}")
    db.session.commit()
    flash("New model validated and activated. The previous model was backed up.", "success")
    return redirect(url_for("admin.dataset_detail", dataset_id=ds.id))


@bp.route("/datasets/<int:dataset_id>/delete", methods=["POST"])
@role_required("admin")
def dataset_delete(dataset_id):
    ds = db.session.get(UploadedDataset, dataset_id) or abort(404)
    path = os.path.join(current_app.config["UPLOAD_FOLDER"], ds.stored_name)
    if os.path.exists(path):
        os.remove(path)
    db.session.delete(ds)
    log_activity("dataset_deleted", f"Deleted dataset {ds.original_name}")
    db.session.commit()
    flash("Dataset deleted.", "success")
    return redirect(url_for("admin.datasets"))


# ---------------------------------------------------------- settings / logs
@bp.route("/settings", methods=["GET", "POST"])
@role_required("admin")
def settings():
    if request.method == "POST":
        f = request.form
        thresholds, error = validate_thresholds(f.get("excellent"), f.get("very_good"), f.get("good"), f.get("average"))
        try:
            support = float(f.get("support_threshold", ""))
            min_r2 = float(f.get("min_r2_to_activate", ""))
            if not (0 <= support <= 100 and 0 <= min_r2 <= 1):
                raise ValueError
        except ValueError:
            error = error or "Support threshold must be 0-100 and minimum R2 must be 0-1."
        if error:
            flash(error, "danger")
        else:
            save_settings({"thresholds": thresholds, "support_threshold": support, "min_r2_to_activate": min_r2},
                          current_app.config["SETTINGS_FILE"])
            log_activity("settings_updated", "Category thresholds updated")
            db.session.commit()
            flash("Settings saved.", "success")
        return redirect(url_for("admin.settings"))
    return render_template("admin/settings.html")


@bp.route("/logs")
@role_required("admin")
def logs():
    page = request.args.get("page", 1, type=int)
    pagination = ActivityLog.query.order_by(ActivityLog.created_at.desc(), ActivityLog.id.desc()).paginate(
        page=page, per_page=25, error_out=False)
    return render_template("admin/logs.html", pagination=pagination)


# ---------------------------------------------------------- contact messages
@bp.route("/messages")
@role_required("admin")
def messages():
    page = request.args.get("page", 1, type=int)
    pagination = ContactMessage.query.order_by(ContactMessage.created_at.desc()).paginate(
        page=page, per_page=15, error_out=False)
    return render_template("admin/messages.html", pagination=pagination,
                           unread=ContactMessage.query.filter_by(is_read=False).count())


@bp.route("/messages/<int:message_id>/read", methods=["POST"])
@role_required("admin")
def message_read(message_id):
    m = db.session.get(ContactMessage, message_id) or abort(404)
    m.is_read = not m.is_read
    db.session.commit()
    return redirect(request.referrer or url_for("admin.messages"))


@bp.route("/messages/<int:message_id>/delete", methods=["POST"])
@role_required("admin")
def message_delete(message_id):
    m = db.session.get(ContactMessage, message_id) or abort(404)
    db.session.delete(m)
    log_activity("message_deleted", "Contact message deleted")
    db.session.commit()
    flash("Message deleted.", "success")
    return redirect(url_for("admin.messages"))
