from app.models import Student, User
from tests.conftest import GOOD_INPUT

NEW = {"student_code": "S100", "full_name": "Test Student", "email": "s100@example.com", "course": "BCA",
       "department": "CA", "semester": "6", "academic_year": "2025-26", "class_id": "", "password": "Passw0rd123"}


def test_add_student(admin_client):
    r = admin_client.post("/students/add", data=NEW)
    assert r.status_code == 302
    s = Student.query.filter_by(student_code="S100").first()
    assert s is not None and s.user.role == "student" and s.user.password_hash != NEW["password"]


def test_add_student_validation(admin_client):
    bad = dict(NEW, email="not-an-email", semester="99", academic_year="x", password="123")
    assert admin_client.post("/students/add", data=bad).status_code == 400
    assert Student.query.filter_by(student_code="S100").first() is None


def test_duplicate_student_rejected(admin_client):
    admin_client.post("/students/add", data=NEW)
    assert admin_client.post("/students/add", data=NEW).status_code == 400
    assert Student.query.filter_by(student_code="S100").count() == 1


def test_update_student(app, admin_client):
    sid = app.test_ids["S001"]
    data = {"full_name": "Renamed Student", "email": "renamed@example.com", "course": "BCA",
            "department": "CA", "semester": "5", "academic_year": "2025-26", "class_id": ""}
    r = admin_client.post(f"/students/{sid}/edit", data=data)
    assert r.status_code == 302
    s = Student.query.get(sid)
    assert s.full_name == "Renamed Student" and s.semester == 5 and s.user.email == "renamed@example.com"


def test_delete_student_removes_user(app, admin_client):
    sid = app.test_ids["S001"]
    assert admin_client.post(f"/students/{sid}/delete").status_code == 302
    assert Student.query.get(sid) is None and User.query.filter_by(username="S001").first() is None


def test_teacher_cannot_delete_student(app, teacher_client):
    assert teacher_client.post(f"/students/{app.test_ids['S001']}/delete").status_code == 403


def test_search_and_filter(admin_client):
    r = admin_client.get("/students/?q=S001")
    assert b"S001" in r.data and b"S002" not in r.data
    assert admin_client.get("/students/?semester=6").status_code == 200


def test_export_csv(admin_client):
    r = admin_client.get("/students/export")
    assert r.status_code == 200 and r.mimetype == "text/csv" and b"S001" in r.data


# ---- academic record validation
RECORD = dict(GOOD_INPUT, semester="6", subject_id="", class_participation="7", final_exam_marks="")


def test_add_valid_record(app, teacher_client):
    sid = app.test_ids["S001"]
    assert teacher_client.post(f"/students/{sid}/records/add", data=RECORD).status_code == 302
    assert len(Student.query.get(sid).records) == 1


def test_invalid_record_rejected(app, teacher_client):
    sid = app.test_ids["S001"]
    for field, value in [("attendance_percentage", "150"), ("internal_marks", "-5"),
                         ("study_hours_per_day", "abc"), ("assignments_completed", "1.5"), ("practical_marks", "")]:
        r = teacher_client.post(f"/students/{sid}/records/add", data=dict(RECORD, **{field: value}))
        assert r.status_code == 400, field
    assert len(Student.query.get(sid).records) == 0


def test_teacher_cannot_add_record_for_other_class(app, teacher_client):
    assert teacher_client.post(f"/students/{app.test_ids['S002']}/records/add", data=RECORD).status_code == 403


def test_import_students_csv(admin_client):
    import io
    csv_text = ("student_code,full_name,email,department,semester,academic_year\n"
                "IMP1,Imported One,imp1@example.com,CA,6,2025-26\n"
                "IMP2,Bad Row,not-an-email,CA,6,2025-26\n")
    r = admin_client.post("/students/import", data={"default_password": "Passw0rd123",
                          "file": (io.BytesIO(csv_text.encode()), "students.csv")}, content_type="multipart/form-data")
    assert r.status_code == 200 and b"1</strong> students added" in r.data
    assert Student.query.filter_by(student_code="IMP1").first() is not None
    assert Student.query.filter_by(student_code="IMP2").first() is None
