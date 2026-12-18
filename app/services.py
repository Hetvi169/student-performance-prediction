"""Pure helper logic (no database): validation, categories, recommendations, settings."""
import json
import os

# field -> (label, min, max, step, is_integer)
FIELD_META = {
    "attendance_percentage": ("Attendance (%)", 0, 100, 0.1, False),
    "previous_semester_percentage": ("Previous Semester (%)", 0, 100, 0.1, False),
    "internal_marks": ("Internal Marks (0-100)", 0, 100, 0.1, False),
    "assignment_marks": ("Assignment Marks (0-100)", 0, 100, 0.1, False),
    "practical_marks": ("Practical Marks (0-100)", 0, 100, 0.1, False),
    "study_hours_per_day": ("Study Hours / Day", 0, 16, 0.1, False),
    "assignments_completed": ("Assignments Completed", 0, 20, 1, True),
    "previous_exam_marks": ("Previous Exam Marks (0-100)", 0, 100, 0.1, False),
}
OPTIONAL_META = {
    "class_participation": ("Class Participation (0-10)", 0, 10, 0.1, False),
    "final_exam_marks": ("Actual Final Exam Marks (0-100, if known)", 0, 100, 0.1, False),
}
FEATURES = list(FIELD_META.keys())

ASSIGNMENTS_EXPECTED = 10  # used only by the recommendation rules

DEFAULT_SETTINGS = {
    "thresholds": {"excellent": 85, "very_good": 75, "good": 60, "average": 40},
    "support_threshold": 50,        # predicted marks below this => "may need extra support"
    "min_r2_to_activate": 0.50,     # a retrained model must reach this R2 to be activated
}

CATEGORY_BADGE = {
    "Excellent": "success", "Very Good": "primary", "Good": "info",
    "Average": "warning", "Needs Improvement": "danger",
}


# ---------------------------------------------------------------- settings
def load_settings(path=None):
    settings = json.loads(json.dumps(DEFAULT_SETTINGS))
    if path and os.path.exists(path):
        try:
            with open(path) as f:
                saved = json.load(f)
            settings["thresholds"].update(saved.get("thresholds", {}))
            for k in ("support_threshold", "min_r2_to_activate"):
                if k in saved:
                    settings[k] = saved[k]
        except (OSError, ValueError):
            pass
    return settings


def save_settings(settings, path):
    with open(path, "w") as f:
        json.dump(settings, f, indent=2)


def validate_thresholds(excellent, very_good, good, average):
    """Return (clean_dict, error_message)."""
    try:
        vals = [float(excellent), float(very_good), float(good), float(average)]
    except (TypeError, ValueError):
        return None, "All thresholds must be numbers."
    if not all(0 < v <= 100 for v in vals):
        return None, "Thresholds must be between 0 and 100."
    if not (vals[0] > vals[1] > vals[2] > vals[3]):
        return None, "Thresholds must be in strictly decreasing order (Excellent > Very Good > Good > Average)."
    return dict(zip(["excellent", "very_good", "good", "average"], vals)), None


# -------------------------------------------------------------- categories
def categorize(marks, thresholds=None):
    t = thresholds or DEFAULT_SETTINGS["thresholds"]
    if marks >= t["excellent"]:
        return "Excellent"
    if marks >= t["very_good"]:
        return "Very Good"
    if marks >= t["good"]:
        return "Good"
    if marks >= t["average"]:
        return "Average"
    return "Needs Improvement"


# -------------------------------------------------------------- validation
def validate_academic_inputs(data, include_optional=False):
    """Validate numeric form data. Returns (clean_values, errors_list)."""
    clean, errors = {}, []
    meta = dict(FIELD_META)
    if include_optional:
        meta.update(OPTIONAL_META)
    for field, (label, lo, hi, _step, is_int) in meta.items():
        raw = (data.get(field) or "").strip() if isinstance(data.get(field), str) else data.get(field)
        if raw in (None, ""):
            if field in OPTIONAL_META:
                clean[field] = None
                continue
            errors.append(f"{label} is required.")
            continue
        try:
            value = float(raw)
        except (TypeError, ValueError):
            errors.append(f"{label} must be a number.")
            continue
        if value != value or value in (float("inf"), float("-inf")):
            errors.append(f"{label} must be a valid number.")
            continue
        if is_int:
            if value != int(value):
                errors.append(f"{label} must be a whole number.")
                continue
            value = int(value)
        if not (lo <= value <= hi):
            errors.append(f"{label} must be between {lo} and {hi}.")
            continue
        clean[field] = value
    return clean, errors


# --------------------------------------------------------- recommendations
def generate_recommendations(f):
    """Rule-based recommendations. f = dict with the 8 feature values.

    Each item explains WHICH indicator triggered it. These are study suggestions only,
    not medical, psychological or final judgments.
    """
    recs = []

    def add(indicator, message, severity):
        recs.append({"indicator": indicator, "message": message, "severity": severity})

    if f["attendance_percentage"] < 75:
        sev = "high" if f["attendance_percentage"] < 60 else "medium"
        add("Attendance", f"Attendance is {f['attendance_percentage']:.1f}%, below the commonly required 75%. "
            "Try to attend lectures and practicals regularly; consistent attendance usually helps understanding.", sev)
    if f["internal_marks"] < 50:
        add("Internal Marks", f"Internal marks are {f['internal_marks']:.1f}. Solve additional practice questions "
            "and previous internal papers, and ask the teacher about weak topics.", "high" if f["internal_marks"] < 40 else "medium")
    if f["assignment_marks"] < 50:
        add("Assignment Marks", f"Assignment marks are {f['assignment_marks']:.1f}. Review the feedback given on "
            "assignments and follow the submission guidelines more closely.", "medium")
    if f["assignments_completed"] < 0.7 * ASSIGNMENTS_EXPECTED:
        add("Assignment Completion", f"Only {f['assignments_completed']} assignments are completed "
            f"(about {ASSIGNMENTS_EXPECTED} expected). Complete the pending assignments before the exam.", "medium")
    if f["study_hours_per_day"] < 2:
        add("Study Hours", f"Study time is {f['study_hours_per_day']:.1f} hours/day. Consider a consistent daily "
            "study schedule (for example 2-3 focused hours with short breaks).", "medium")
    if f["practical_marks"] < 50:
        add("Practical Marks", f"Practical marks are {f['practical_marks']:.1f}. Repeat lab exercises and "
            "practise programs/experiments regularly.", "high" if f["practical_marks"] < 40 else "medium")
    if f["previous_exam_marks"] < 50 or f["previous_semester_percentage"] < 50:
        add("Earlier Performance", "Earlier exam/semester results are low. Revise foundation topics of previous "
            "semesters that connect to the current subjects.", "medium")
    if not recs:
        add("Overall", "All tracked indicators look healthy. Keep the same routine and revise regularly.", "info")
    return recs


# ------------------------------------------------------- account validation
import re

_USERNAME_RE = re.compile(r"^[A-Za-z0-9_.-]{3,30}$")
_EMAIL_RE = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")
_YEAR_RE = re.compile(r"^\d{4}-\d{2,4}$")


def valid_username(v):
    return bool(v and _USERNAME_RE.match(v))


def valid_email(v):
    return bool(v and len(v) <= 120 and _EMAIL_RE.match(v))


def valid_academic_year(v):
    return bool(v and _YEAR_RE.match(v))


def password_problem(pw):
    """Return an error message or None."""
    if not pw or len(pw) < 8:
        return "Password must be at least 8 characters long."
    if not re.search(r"[A-Za-z]", pw) or not re.search(r"\d", pw):
        return "Password must contain at least one letter and one digit."
    return None
