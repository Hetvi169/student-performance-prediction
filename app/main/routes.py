"""Public pages: home, about, contact."""
from flask import Blueprint, flash, redirect, render_template, request, url_for

from app.extensions import db
from app.models import ContactMessage
from app.services import valid_email

bp = Blueprint("main", __name__)


@bp.route("/")
def home():
    return render_template("public/home.html")


@bp.route("/about")
def about():
    return render_template("public/about.html")


@bp.route("/contact", methods=["GET", "POST"])
def contact():
    if request.method == "POST":
        f = request.form
        if f.get("website"):                      # hidden "honeypot" field: only bots fill it
            flash("Thank you! Your message has been sent.", "success")
            return redirect(url_for("main.contact"))
        name = f.get("name", "").strip()
        email = f.get("email", "").strip().lower()
        subject = f.get("subject", "").strip()
        message = f.get("message", "").strip()
        errors = []
        if not 2 <= len(name) <= 100:
            errors.append("Please enter your name (2-100 characters).")
        if not valid_email(email):
            errors.append("Please enter a valid email address.")
        if not 3 <= len(subject) <= 150:
            errors.append("Subject must be 3-150 characters.")
        if not 10 <= len(message) <= 2000:
            errors.append("Message must be 10-2000 characters.")
        if errors:
            for e in errors:
                flash(e, "danger")
            return render_template("public/contact.html"), 400
        db.session.add(ContactMessage(name=name, email=email, subject=subject, message=message))
        db.session.commit()
        flash("Thank you! Your message has been sent. We will get back to you soon.", "success")
        return redirect(url_for("main.contact"))
    return render_template("public/contact.html")
