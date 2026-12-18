"""Database models (10 tables)."""
from datetime import datetime

from flask_login import UserMixin
from werkzeug.security import check_password_hash, generate_password_hash

from app.extensions import db, login_manager


class User(UserMixin, db.Model):
    __tablename__ = "users"
    id = db.Column(db.Integer, primary_key=True)
    username = db.Column(db.String(50), unique=True, nullable=False, index=True)
    email = db.Column(db.String(120), unique=True, nullable=False)
    password_hash = db.Column(db.String(255), nullable=False)
    role = db.Column(db.String(10), nullable=False)  # admin | teacher | student
    full_name = db.Column(db.String(100), nullable=False)
    is_approved = db.Column(db.Boolean, nullable=False, default=True)
    created_at = db.Column(db.DateTime, nullable=False, default=datetime.now)

    __table_args__ = (
        db.CheckConstraint("role IN ('admin','teacher','student')", name="ck_users_role"),
    )

    student = db.relationship("Student", back_populates="user", uselist=False,
                              cascade="all, delete-orphan")
    teacher = db.relationship("Teacher", back_populates="user", uselist=False,
                              cascade="all, delete-orphan")

    @property
    def is_active(self):  # Flask-Login: unapproved accounts cannot log in
        return self.is_approved

    def set_password(self, password):
        self.password_hash = generate_password_hash(password)

    def check_password(self, password):
        return check_password_hash(self.password_hash, password)


@login_manager.user_loader
def load_user(user_id):
    return db.session.get(User, int(user_id))


class Teacher(db.Model):
    __tablename__ = "teachers"
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey("users.id", ondelete="CASCADE"),
                        unique=True, nullable=False)
    employee_code = db.Column(db.String(30), unique=True, nullable=False)
    department = db.Column(db.String(80), nullable=False)
    phone = db.Column(db.String(20))

    user = db.relationship("User", back_populates="teacher")
    subjects = db.relationship("Subject", back_populates="teacher")
    classes = db.relationship("ClassRoom", back_populates="teacher")

    @property
    def full_name(self):
        return self.user.full_name


class Subject(db.Model):
    __tablename__ = "subjects"
    id = db.Column(db.Integer, primary_key=True)
    code = db.Column(db.String(20), unique=True, nullable=False)
    name = db.Column(db.String(100), nullable=False)
    semester = db.Column(db.Integer, nullable=False)
    teacher_id = db.Column(db.Integer, db.ForeignKey("teachers.id", ondelete="SET NULL"))

    teacher = db.relationship("Teacher", back_populates="subjects")


class ClassRoom(db.Model):
    __tablename__ = "classes"
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(60), nullable=False)
    division = db.Column(db.String(10), nullable=False, default="A")
    department = db.Column(db.String(80), nullable=False)
    semester = db.Column(db.Integer, nullable=False)
    teacher_id = db.Column(db.Integer, db.ForeignKey("teachers.id", ondelete="SET NULL"))

    __table_args__ = (db.UniqueConstraint("name", "division", name="uq_class_name_division"),)

    teacher = db.relationship("Teacher", back_populates="classes")
    students = db.relationship("Student", back_populates="classroom")

    @property
    def label(self):
        return f"{self.name} - {self.division}"


class Student(db.Model):
    __tablename__ = "students"
    id = db.Column(db.Integer, primary_key=True)
    student_code = db.Column(db.String(30), unique=True, nullable=False, index=True)
    user_id = db.Column(db.Integer, db.ForeignKey("users.id", ondelete="CASCADE"),
                        unique=True, nullable=False)
    full_name = db.Column(db.String(100), nullable=False)
    email = db.Column(db.String(120), nullable=False)
    course = db.Column(db.String(50), nullable=False, default="BCA")
    department = db.Column(db.String(80), nullable=False)
    semester = db.Column(db.Integer, nullable=False)
    academic_year = db.Column(db.String(20), nullable=False)
    class_id = db.Column(db.Integer, db.ForeignKey("classes.id", ondelete="SET NULL"))
    created_at = db.Column(db.DateTime, nullable=False, default=datetime.now)

    __table_args__ = (db.CheckConstraint("semester BETWEEN 1 AND 12", name="ck_student_semester"),)

    user = db.relationship("User", back_populates="student")
    classroom = db.relationship("ClassRoom", back_populates="students")
    records = db.relationship("StudentAcademicRecord", back_populates="student",
                              cascade="all, delete-orphan",
                              order_by=lambda: (StudentAcademicRecord.created_at, StudentAcademicRecord.id))
    predictions = db.relationship("Prediction", back_populates="student",
                                  cascade="all, delete-orphan",
                                  order_by=lambda: (Prediction.created_at, Prediction.id))

    @property
    def latest_record(self):
        return self.records[-1] if self.records else None

    @property
    def latest_prediction(self):
        return self.predictions[-1] if self.predictions else None


class StudentAcademicRecord(db.Model):
    __tablename__ = "student_academic_records"
    id = db.Column(db.Integer, primary_key=True)
    student_id = db.Column(db.Integer, db.ForeignKey("students.id", ondelete="CASCADE"), nullable=False)
    subject_id = db.Column(db.Integer, db.ForeignKey("subjects.id", ondelete="SET NULL"))
    semester = db.Column(db.Integer, nullable=False)
    attendance_percentage = db.Column(db.Float, nullable=False)
    previous_semester_percentage = db.Column(db.Float, nullable=False)
    internal_marks = db.Column(db.Float, nullable=False)
    assignment_marks = db.Column(db.Float, nullable=False)
    practical_marks = db.Column(db.Float, nullable=False)
    study_hours_per_day = db.Column(db.Float, nullable=False)
    assignments_completed = db.Column(db.Integer, nullable=False)
    previous_exam_marks = db.Column(db.Float, nullable=False)
    class_participation = db.Column(db.Float)          # optional, 0-10
    final_exam_marks = db.Column(db.Float)             # optional actual result, 0-100
    created_by = db.Column(db.Integer, db.ForeignKey("users.id", ondelete="SET NULL"))
    created_at = db.Column(db.DateTime, nullable=False, default=datetime.now)

    __table_args__ = (
        db.CheckConstraint("attendance_percentage BETWEEN 0 AND 100", name="ck_rec_attendance"),
        db.CheckConstraint("internal_marks BETWEEN 0 AND 100", name="ck_rec_internal"),
        db.CheckConstraint("study_hours_per_day BETWEEN 0 AND 16", name="ck_rec_study"),
    )

    student = db.relationship("Student", back_populates="records")
    subject = db.relationship("Subject")


class Prediction(db.Model):
    __tablename__ = "predictions"
    id = db.Column(db.Integer, primary_key=True)
    student_id = db.Column(db.Integer, db.ForeignKey("students.id", ondelete="CASCADE"), nullable=False)
    predicted_by = db.Column(db.Integer, db.ForeignKey("users.id", ondelete="SET NULL"))
    attendance_percentage = db.Column(db.Float, nullable=False)
    previous_semester_percentage = db.Column(db.Float, nullable=False)
    internal_marks = db.Column(db.Float, nullable=False)
    assignment_marks = db.Column(db.Float, nullable=False)
    practical_marks = db.Column(db.Float, nullable=False)
    study_hours_per_day = db.Column(db.Float, nullable=False)
    assignments_completed = db.Column(db.Integer, nullable=False)
    previous_exam_marks = db.Column(db.Float, nullable=False)
    predicted_marks = db.Column(db.Float, nullable=False)
    category = db.Column(db.String(30), nullable=False)
    model_name = db.Column(db.String(60), nullable=False, default="best_model")
    created_at = db.Column(db.DateTime, nullable=False, default=datetime.now)

    __table_args__ = (db.CheckConstraint("predicted_marks BETWEEN 0 AND 100", name="ck_pred_marks"),)

    student = db.relationship("Student", back_populates="predictions")
    user = db.relationship("User")
    recommendations = db.relationship("Recommendation", back_populates="prediction",
                                      cascade="all, delete-orphan")


class Recommendation(db.Model):
    __tablename__ = "recommendations"
    id = db.Column(db.Integer, primary_key=True)
    prediction_id = db.Column(db.Integer, db.ForeignKey("predictions.id", ondelete="CASCADE"), nullable=False)
    student_id = db.Column(db.Integer, db.ForeignKey("students.id", ondelete="CASCADE"), nullable=False)
    indicator = db.Column(db.String(60), nullable=False)
    message = db.Column(db.Text, nullable=False)
    severity = db.Column(db.String(10), nullable=False, default="info")  # info | medium | high
    created_at = db.Column(db.DateTime, nullable=False, default=datetime.now)

    prediction = db.relationship("Prediction", back_populates="recommendations")


class UploadedDataset(db.Model):
    __tablename__ = "uploaded_datasets"
    id = db.Column(db.Integer, primary_key=True)
    original_name = db.Column(db.String(255), nullable=False)
    stored_name = db.Column(db.String(255), nullable=False, unique=True)
    uploaded_by = db.Column(db.Integer, db.ForeignKey("users.id", ondelete="SET NULL"))
    row_count = db.Column(db.Integer, nullable=False, default=0)
    status = db.Column(db.String(20), nullable=False, default="uploaded")
    # uploaded | invalid | validated | activated
    validation_report = db.Column(db.Text)   # JSON text
    training_report = db.Column(db.Text)     # JSON text
    created_at = db.Column(db.DateTime, nullable=False, default=datetime.now)

    uploader = db.relationship("User")


class ActivityLog(db.Model):
    __tablename__ = "activity_logs"
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey("users.id", ondelete="SET NULL"))
    action = db.Column(db.String(60), nullable=False)
    details = db.Column(db.String(255))
    created_at = db.Column(db.DateTime, nullable=False, default=datetime.now)

    user = db.relationship("User")


class ContactMessage(db.Model):
    """Messages sent from the public Contact Us form (read by the admin)."""
    __tablename__ = "contact_messages"
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(100), nullable=False)
    email = db.Column(db.String(120), nullable=False)
    subject = db.Column(db.String(150), nullable=False)
    message = db.Column(db.Text, nullable=False)
    is_read = db.Column(db.Boolean, nullable=False, default=False)
    created_at = db.Column(db.DateTime, nullable=False, default=datetime.now)
