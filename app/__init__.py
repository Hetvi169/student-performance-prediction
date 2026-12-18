import os

from flask import Flask, g, render_template

from app.extensions import csrf, db, login_manager
from app.services import CATEGORY_BADGE, FIELD_META, OPTIONAL_META, load_settings
from config import Config


def create_app(config_class=Config):
    app = Flask(__name__)
    app.config.from_object(config_class)

    if not app.config.get("SECRET_KEY"):
        raise RuntimeError("SECRET_KEY is not set. Copy .env.example to .env and set it.")
    if not app.config.get("SQLALCHEMY_DATABASE_URI"):
        raise RuntimeError("DATABASE_URL is not set. Copy .env.example to .env and set it.")

    for folder in (app.config["UPLOAD_FOLDER"], app.config["REPORTS_FOLDER"]):
        os.makedirs(folder, exist_ok=True)

    db.init_app(app)
    login_manager.init_app(app)
    csrf.init_app(app)

    from app import models  # noqa: F401  (registers tables)
    from app.admin.routes import bp as admin_bp
    from app.auth.routes import bp as auth_bp
    from app.main.routes import bp as main_bp
    from app.prediction.routes import bp as prediction_bp
    from app.reports.routes import bp as reports_bp
    from app.student.routes import bp as student_bp
    from app.students.routes import bp as students_bp
    from app.teacher.routes import bp as teacher_bp

    for bp in (main_bp, auth_bp, admin_bp, teacher_bp, student_bp, students_bp, prediction_bp, reports_bp):
        app.register_blueprint(bp)

    @app.before_request
    def reset_cached_login():
        # Always load the logged-in user from THIS request's session cookie
        # (prevents a stale user when an app context is kept open, e.g. in tests).
        g.pop("_login_user", None)

    @app.context_processor
    def inject_globals():
        return {
            "settings": load_settings(app.config["SETTINGS_FILE"]),
            "FIELD_META": FIELD_META,
            "OPTIONAL_META": OPTIONAL_META,
            "CATEGORY_BADGE": CATEGORY_BADGE,
            "site": {k: app.config.get("SITE_" + k.upper(), "") for k in
                     ("developer", "college", "email", "phone", "address")},
        }

    @app.errorhandler(403)
    def forbidden(e):
        return render_template("errors/error.html", code=403, title="Access denied",
                               message="You are not allowed to view this page or record."), 403

    @app.errorhandler(404)
    def not_found(e):
        return render_template("errors/error.html", code=404, title="Page not found",
                               message="The page or record you requested does not exist."), 404

    @app.errorhandler(413)
    def too_large(e):
        return render_template("errors/error.html", code=413, title="File too large",
                               message="The uploaded file is larger than the 5 MB limit."), 413

    @app.errorhandler(500)
    def server_error(e):
        db.session.rollback()
        return render_template("errors/error.html", code=500, title="Something went wrong",
                               message="An unexpected error occurred. Please try again."), 500

    return app
