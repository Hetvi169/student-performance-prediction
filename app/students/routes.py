"""Student management + academic records."""
import csv
import io

from flask import (Blueprint, Response, abort, flash, redirect, render_template, request, url_for)
from flask_login import current_user, login_required
from sqlalchemy import false, or_
from sqlalchemy.exc import IntegrityError

from app.decorators import role_required
from app.extensions import db
from app.models import ClassRoom, Student, StudentAcademicRecord, Subject, User
from app.queries import get_student_or_403, log_activity, visible_students_query
from app.services import (FEATURES, password_problem, valid_academic_year, valid_email,
                          validate_academic_inputs)

bp = Blueprint("students", __name__, url_prefix="/students")

EXPORT_COLUMNS = ["student_code", "full_name", "email", "course", "department", "semester",
                  "academic_year", "class_name", "division"]


def _clean_student_form(form, editing=None):
    """Validate student fields. Returns (data, errors)."""
    errors = []
    data = {
        "student_code": form.get("student_code", "").strip(),
        "full_name": form.get("full_name", "").strip(),
        "email": form.get("email", "").strip().lower(),
        "course": form.get("course", "").strip() or "BCA",
        "department": form.get("department", "").strip(),
        "academic_year": form.get("academic_year", "").strip(),
    }
    if editing is None and not (2 <= len(data["student_code"]) <= 30
                                and data["student_code"].replace("-", "").replace("_", "").isalnum()):
        errors.append("Student ID must be 2-30 letters/digits (- and _ allowed).")
    if not (2 <= len(data["full_name"]) <= 100):
        errors.append("Full name must be 2-100 characters.")
    if not valid_email(data["email"]):
        errors.append("Enter a valid email address.")
    if not data["department"]:
        errors.append("Department is required.")
    if not valid_academic_year(data["academic_year"]):
        errors.append("Academic year must look like 2025-26.")
    try:
        data["semester"] = int(form.get("semester", ""))
        if not 1 <= data["semester"] <= 12:
            raise ValueError
    except ValueError:
        errors.append("Semester must be a number between 1 and 12.")
    class_id = form.get("class_id", "").strip()
    data["class_id"] = None
    if class_id:
        if class_id.isdigit() and db.session.get(ClassRoom, int(class_id)):
            data["class_id"] = int(class_id)
        else:
            errors.append("Selected class does not exist.")
    return data, errors


# ----------------------------------------------------------------- list
@bp.route("/")
@role_required("admin", "teacher")
def index():
    q = visible_students_query(current_user)
    search = request.args.get("q", "").strip()
    class_id = request.args.get("class_id", "")
    semester = request.args.get("semester", "")
    department = request.args.get("department", "")
    if search:
        like = f"%{search}%"
        q = q.filter(or_(Student.full_name.like(like), Student.student_code.like(like),
                            Student.email.like(like)))
    if class_id.isdigit():
        q = q.filter(Student.class_id == int(class_id))
    if semester.isdigit():
        q = q.filter(Student.semester == int(semester))
    if department:
        q = q.filter(Student.department == department)
    page = request.args.get("page", 1, type=int)
    pagination = q.order_by(Student.full_name).paginate(page=page, per_page=15, error_out=False)
    departments = [d[0] for d in db.session.query(Student.department).distinct().order_by(Student.department)]
    return render_template("students/list.html", pagination=pagination, classes=ClassRoom.query.all(),
                           departments=departments, filters=request.args)


# --------------------------------------------------------------- detail
@bp.route("/<int:student_id>")
@login_required
def detail(student_id):
    student = get_student_or_403(student_id)
    return render_template("students/detail.html", student=student,
                           predictions=list(reversed(student.predictions)),
                           records=list(reversed(student.records)))


# ------------------------------------------------------------------ add
@bp.route("/add", methods=["GET", "POST"])
@role_required("admin")
def add():
    values = request.form
    if request.method == "POST":
        data, errors = _clean_student_form(request.form)
        password = request.form.get("password", "")
        problem = password_problem(password)
        if problem:
            errors.append(problem)
        if not errors:
            if User.query.filter((User.username == data["student_code"]) | (User.email == data["email"])).first() \
                    or Student.query.filter_by(student_code=data["student_code"]).first():
                errors.append("A user with this Student ID or email already exists.")
        if errors:
            for e in errors:
                flash(e, "danger")
            return render_template("students/form.html", student=None, values=values,
                                   classes=ClassRoom.query.all()), 400
        try:
            user = User(username=data["student_code"], email=data["email"], role="student",
                        full_name=data["full_name"])
            user.set_password(password)
            db.session.add(user)
            db.session.flush()
            db.session.add(Student(user_id=user.id, **data))
            log_activity("student_added", f"Added student {data['student_code']}")
            db.session.commit()
        except IntegrityError:
            db.session.rollback()
            flash("Could not save the student (duplicate data).", "danger")
            return render_template("students/form.html", student=None, values=values,
                                   classes=ClassRoom.query.all()), 400
        flash("Student added successfully.", "success")
        return redirect(url_for("students.index"))
    return render_template("students/form.html", student=None, values={}, classes=ClassRoom.query.all())


# ----------------------------------------------------------------- edit
@bp.route("/<int:student_id>/edit", methods=["GET", "POST"])
@role_required("admin", "teacher")
def edit(student_id):
    student = get_student_or_403(student_id)
    is_admin = current_user.role == "admin"
    if request.method == "POST":
        data, errors = _clean_student_form(request.form, editing=student)
        if not is_admin:           # teachers cannot move students between classes
            data["class_id"] = student.class_id
        other = User.query.filter(User.email == data["email"], User.id != student.user_id).first()
        if other:
            errors.append("That email is used by another account.")
        new_pw = request.form.get("password", "")
        if new_pw and is_admin and password_problem(new_pw):
            errors.append(password_problem(new_pw))
        if errors:
            for e in errors:
                flash(e, "danger")
            return render_template("students/form.html", student=student, values=request.form,
                                   classes=ClassRoom.query.all()), 400
        for key in ("full_name", "email", "course", "department", "semester", "academic_year", "class_id"):
            setattr(student, key, data[key])
        student.user.full_name, student.user.email = data["full_name"], data["email"]
        if new_pw and is_admin:
            student.user.set_password(new_pw)
        log_activity("student_updated", f"Updated student {student.student_code}")
        db.session.commit()
        flash("Student updated.", "success")
        return redirect(url_for("students.detail", student_id=student.id))
    values = {c: getattr(student, c) for c in ("student_code", "full_name", "email", "course",
              "department", "semester", "academic_year", "class_id")}
    return render_template("students/form.html", student=student, values=values, classes=ClassRoom.query.all())


# --------------------------------------------------------------- delete
@bp.route("/<int:student_id>/delete", methods=["POST"])
@role_required("admin")
def delete(student_id):
    student = db.session.get(Student, student_id) or abort(404)
    code = student.student_code
    db.session.delete(student.user)      # cascades to student, records, predictions
    log_activity("student_deleted", f"Deleted student {code}")
    db.session.commit()
    flash(f"Student {code} deleted.", "success")
    return redirect(url_for("students.index"))


# --------------------------------------------------------- CSV import/export
@bp.route("/import", methods=["GET", "POST"])
@role_required("admin")
def import_csv():
    report = None
    if request.method == "POST":
        file = request.files.get("file")
        default_pw = request.form.get("default_password", "")
        if not file or not file.filename.lower().endswith(".csv"):
            flash("Please choose a .csv file.", "danger")
        elif password_problem(default_pw):
            flash(password_problem(default_pw), "danger")
        else:
            try:
                text = file.stream.read().decode("utf-8-sig")
            except UnicodeDecodeError:
                flash("The file is not valid UTF-8 text.", "danger")
                return render_template("students/import.html", report=None), 400
            reader = csv.DictReader(io.StringIO(text))
            required = {"student_code", "full_name", "email", "department", "semester", "academic_year"}
            if not reader.fieldnames or not required.issubset(set(reader.fieldnames)):
                flash("CSV must contain columns: " + ", ".join(sorted(required)), "danger")
                return render_template("students/import.html", report=None), 400
            added, skipped = 0, []
            for line_no, row in enumerate(reader, start=2):
                if line_no > 2001:
                    skipped.append("Stopped at 2000 rows (limit).")
                    break
                form = {k: (v or "") for k, v in row.items() if k}
                classroom = None
                if form.get("class_name"):
                    classroom = ClassRoom.query.filter_by(name=form["class_name"].strip(),
                                                          division=(form.get("division") or "A").strip()).first()
                form["class_id"] = str(classroom.id) if classroom else ""
                data, errors = _clean_student_form(form)
                if not errors and (User.query.filter((User.username == data["student_code"]) |
                                                     (User.email == data["email"])).first()):
                    errors.append("duplicate Student ID or email")
                if errors:
                    skipped.append(f"Line {line_no}: " + "; ".join(errors))
                    continue
                user = User(username=data["student_code"], email=data["email"], role="student",
                            full_name=data["full_name"])
                user.set_password(default_pw)
                db.session.add(user)
                db.session.flush()
                db.session.add(Student(user_id=user.id, **data))
                added += 1
            log_activity("students_imported", f"Imported {added} students from CSV")
            db.session.commit()
            report = {"added": added, "skipped": skipped}
    return render_template("students/import.html", report=report)


@bp.route("/export")
@role_required("admin", "teacher")
def export_csv():
    out = io.StringIO()
    writer = csv.writer(out)
    writer.writerow(EXPORT_COLUMNS)
    for s in visible_students_query(current_user).order_by(Student.student_code).all():
        writer.writerow([s.student_code, s.full_name, s.email, s.course, s.department, s.semester,
                         s.academic_year, s.classroom.name if s.classroom else "",
                         s.classroom.division if s.classroom else ""])
    return Response(out.getvalue(), mimetype="text/csv",
                    headers={"Content-Disposition": "attachment; filename=students.csv"})


# ------------------------------------------------------- academic records
def _record_from_form(form):
    clean, errors = validate_academic_inputs(form, include_optional=True)
    try:
        semester = int(form.get("semester", ""))
        if not 1 <= semester <= 12:
            raise ValueError
    except ValueError:
        semester = None
        errors.append("Semester must be between 1 and 12.")
    subject_id = form.get("subject_id", "").strip()
    subject = None
    if subject_id:
        subject = db.session.get(Subject, int(subject_id)) if subject_id.isdigit() else None
        if subject is None:
            errors.append("Selected subject does not exist.")
    return clean, semester, subject, errors


@bp.route("/records")
@role_required("admin", "teacher")
def records():
    ids = [s.id for s in visible_students_query(current_user).with_entities(Student.id).all()]
    q = StudentAcademicRecord.query.filter(StudentAcademicRecord.student_id.in_(ids)) if ids \
        else StudentAcademicRecord.query.filter(false())
    student_id = request.args.get("student_id", "")
    if student_id.isdigit():
        q = q.filter(StudentAcademicRecord.student_id == int(student_id))
    page = request.args.get("page", 1, type=int)
    pagination = q.order_by(StudentAcademicRecord.created_at.desc()).paginate(page=page, per_page=15, error_out=False)
    students = visible_students_query(current_user).order_by(Student.full_name).all()
    return render_template("students/records.html", pagination=pagination, students=students,
                           selected=student_id)


@bp.route("/<int:student_id>/records/add", methods=["GET", "POST"])
@role_required("admin", "teacher")
def record_add(student_id):
    student = get_student_or_403(student_id)
    subjects = Subject.query.order_by(Subject.semester, Subject.name).all()
    if request.method == "POST":
        clean, semester, subject, errors = _record_from_form(request.form)
        if errors:
            for e in errors:
                flash(e, "danger")
            return render_template("students/record_form.html", student=student, subjects=subjects,
                                   values=request.form, record=None), 400
        db.session.add(StudentAcademicRecord(student_id=student.id, semester=semester,
                                             subject_id=subject.id if subject else None,
                                             created_by=current_user.id, **clean))
        log_activity("record_added", f"Academic record added for {student.student_code}")
        db.session.commit()
        flash("Academic record saved.", "success")
        return redirect(url_for("students.detail", student_id=student.id))
    return render_template("students/record_form.html", student=student, subjects=subjects,
                           values={"semester": student.semester}, record=None)


@bp.route("/records/<int:record_id>/edit", methods=["GET", "POST"])
@role_required("admin", "teacher")
def record_edit(record_id):
    record = db.session.get(StudentAcademicRecord, record_id) or abort(404)
    student = get_student_or_403(record.student_id)
    subjects = Subject.query.order_by(Subject.semester, Subject.name).all()
    if request.method == "POST":
        clean, semester, subject, errors = _record_from_form(request.form)
        if errors:
            for e in errors:
                flash(e, "danger")
            return render_template("students/record_form.html", student=student, subjects=subjects,
                                   values=request.form, record=record), 400
        for k, v in clean.items():
            setattr(record, k, v)
        record.semester = semester
        record.subject_id = subject.id if subject else None
        log_activity("record_updated", f"Academic record updated for {student.student_code}")
        db.session.commit()
        flash("Academic record updated.", "success")
        return redirect(url_for("students.detail", student_id=student.id))
    values = {f: getattr(record, f) for f in list(FEATURES) + ["class_participation", "final_exam_marks", "semester", "subject_id"]}
    return render_template("students/record_form.html", student=student, subjects=subjects,
                           values=values, record=record)


@bp.route("/records/<int:record_id>/delete", methods=["POST"])
@role_required("admin", "teacher")
def record_delete(record_id):
    record = db.session.get(StudentAcademicRecord, record_id) or abort(404)
    student = get_student_or_403(record.student_id)
    db.session.delete(record)
    log_activity("record_deleted", f"Academic record deleted for {student.student_code}")
    db.session.commit()
    flash("Academic record deleted.", "success")
    return redirect(url_for("students.detail", student_id=student.id))
