from urllib.parse import urlparse

from flask import Blueprint, abort, flash, redirect, render_template, request, url_for
from flask_login import current_user, login_required, login_user, logout_user

from app.extensions import db
from app.models import Teacher, User
from app.queries import log_activity
from app.services import password_problem, valid_email, valid_username

bp = Blueprint("auth", __name__)


def dashboard_url(user):
    return url_for({"admin": "admin.dashboard", "teacher": "teacher.dashboard",
                    "student": "student.dashboard"}[user.role])


def _safe_next(target):
    if not target:
        return None
    parsed = urlparse(target)
    if parsed.netloc or parsed.scheme or not target.startswith("/") or target.startswith("//"):
        return None
    return target


@bp.route("/dashboard")
def dashboard():
    if current_user.is_authenticated:
        return redirect(dashboard_url(current_user))
    return redirect(url_for("auth.login"))


ROLE_TITLES = {"admin": "Admin", "teacher": "Teacher", "student": "Student"}


@bp.route("/login", methods=["GET", "POST"], defaults={"role": None})
@bp.route("/login/<role>", methods=["GET", "POST"])
def login(role):
    """Generic login (/login) or a role portal (/login/admin, /login/teacher, /login/student)."""
    if role is not None and role not in ROLE_TITLES:
        abort(404)
    if current_user.is_authenticated:
        return redirect(dashboard_url(current_user))
    if request.method == "POST":
        username = request.form.get("username", "").strip()
        password = request.form.get("password", "")
        if not username or not password:
            flash("Please enter both username and password.", "danger")
            return render_template("auth/login.html", role=role, titles=ROLE_TITLES), 400
        user = User.query.filter_by(username=username).first()
        if user is None or not user.check_password(password):
            flash("Invalid username or password.", "danger")
            return render_template("auth/login.html", role=role, titles=ROLE_TITLES), 401
        if not user.is_approved:
            flash("Your account is waiting for admin approval.", "warning")
            return render_template("auth/login.html", role=role, titles=ROLE_TITLES), 403
        if role is not None and user.role != role:
            flash(f"This account cannot log in on the {ROLE_TITLES[role]} login page. Please use the correct login.", "danger")
            return render_template("auth/login.html", role=role, titles=ROLE_TITLES), 403
        login_user(user)
        log_activity("login", f"{user.username} logged in", user_id=user.id)
        db.session.commit()
        return redirect(_safe_next(request.args.get("next")) or dashboard_url(user))
    return render_template("auth/login.html", role=role, titles=ROLE_TITLES)


@bp.route("/logout", methods=["POST"])
@login_required
def logout():
    log_activity("logout", f"{current_user.username} logged out")
    db.session.commit()
    logout_user()
    flash("You have been logged out.", "info")
    return redirect(url_for("main.home"))


@bp.route("/register", methods=["GET", "POST"])
def register():
    """Teacher self-registration. The account stays inactive until an admin approves it."""
    if current_user.is_authenticated:
        return redirect(dashboard_url(current_user))
    form = request.form
    if request.method == "POST":
        errors = []
        full_name = form.get("full_name", "").strip()
        username = form.get("username", "").strip()
        email = form.get("email", "").strip().lower()
        password = form.get("password", "")
        employee_code = form.get("employee_code", "").strip()
        department = form.get("department", "").strip()
        if len(full_name) < 2:
            errors.append("Full name is required.")
        if not valid_username(username):
            errors.append("Username must be 3-30 characters (letters, digits, . _ -).")
        if not valid_email(email):
            errors.append("Enter a valid email address.")
        if password != form.get("confirm", ""):
            errors.append("Passwords do not match.")
        problem = password_problem(password)
        if problem:
            errors.append(problem)
        if not employee_code or not department:
            errors.append("Employee code and department are required.")
        if User.query.filter_by(username=username).first():
            errors.append("That username is already taken.")
        if User.query.filter_by(email=email).first():
            errors.append("That email is already registered.")
        if Teacher.query.filter_by(employee_code=employee_code).first():
            errors.append("That employee code is already registered.")
        if errors:
            for e in errors:
                flash(e, "danger")
            return render_template("auth/register.html"), 400
        user = User(username=username, email=email, role="teacher", full_name=full_name, is_approved=False)
        user.set_password(password)
        db.session.add(user)
        db.session.flush()
        db.session.add(Teacher(user_id=user.id, employee_code=employee_code, department=department))
        log_activity("teacher_registered", f"{username} requested approval", user_id=user.id)
        db.session.commit()
        flash("Registration submitted. You can log in after the admin approves your account.", "success")
        return redirect(url_for("auth.login"))
    return render_template("auth/register.html")


@bp.route("/profile", methods=["GET", "POST"])
@login_required
def profile():
    if request.method == "POST":
        action = request.form.get("action")
        if action == "details":
            full_name = request.form.get("full_name", "").strip()
            email = request.form.get("email", "").strip().lower()
            other = User.query.filter(User.email == email, User.id != current_user.id).first()
            if len(full_name) < 2 or not valid_email(email):
                flash("Enter a valid name and email.", "danger")
            elif other:
                flash("That email is used by another account.", "danger")
            else:
                current_user.full_name, current_user.email = full_name, email
                if current_user.student:
                    current_user.student.full_name, current_user.student.email = full_name, email
                log_activity("profile_updated", "Profile details changed")
                db.session.commit()
                flash("Profile updated.", "success")
        elif action == "password":
            problem = password_problem(request.form.get("new_password", ""))
            if not current_user.check_password(request.form.get("current_password", "")):
                flash("Current password is incorrect.", "danger")
            elif request.form.get("new_password") != request.form.get("confirm_password"):
                flash("New passwords do not match.", "danger")
            elif problem:
                flash(problem, "danger")
            else:
                current_user.set_password(request.form["new_password"])
                log_activity("password_changed", "Password changed")
                db.session.commit()
                flash("Password changed successfully.", "success")
        return redirect(url_for("auth.profile"))
    return render_template("auth/profile.html")
