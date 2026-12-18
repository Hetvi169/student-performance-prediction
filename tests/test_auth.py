from tests.conftest import PASSWORD, login


def test_login_success_redirects_by_role(client):
    r = login(client, "admin")
    assert r.status_code == 302 and "/admin/dashboard" in r.headers["Location"]


def test_login_teacher_and_student_redirects(app):
    c1, c2 = app.test_client(), app.test_client()
    assert "/teacher/dashboard" in login(c1, "teacher1").headers["Location"]
    assert "/student/dashboard" in login(c2, "S001").headers["Location"]


def test_invalid_login(client):
    r = login(client, "admin", "wrong-password")
    assert r.status_code == 401 and b"Invalid username or password" in r.data


def test_empty_login_rejected(client):
    r = client.post("/login", data={"username": "", "password": ""})
    assert r.status_code == 400


def test_unapproved_teacher_cannot_login(client):
    r = login(client, "pending_teacher")
    assert r.status_code == 403 and b"waiting for admin approval" in r.data


def test_logout(admin_client):
    r = admin_client.post("/logout")
    assert r.status_code == 302
    assert admin_client.get("/admin/dashboard").status_code == 302   # redirected to login


def test_login_required(client):
    r = client.get("/students/")
    assert r.status_code == 302 and "/login" in r.headers["Location"]


def test_open_redirect_blocked(client):
    r = client.post("/login?next=https://evil.example.com", data={"username": "admin", "password": PASSWORD})
    assert "evil.example.com" not in r.headers["Location"]


def test_teacher_registration_needs_approval(client):
    r = client.post("/register", data={
        "full_name": "New Teacher", "username": "newteacher", "email": "nt@example.com",
        "password": "Secret123", "confirm": "Secret123", "employee_code": "E99", "department": "CA"})
    assert r.status_code == 302
    assert login(client, "newteacher", "Secret123").status_code == 403


def test_registration_validation(client):
    r = client.post("/register", data={"full_name": "x", "username": "a", "email": "bad",
                                       "password": "123", "confirm": "456"})
    assert r.status_code == 400


def test_passwords_are_hashed(app):
    from app.models import User
    u = User.query.filter_by(username="admin").first()
    assert u.password_hash != PASSWORD and u.check_password(PASSWORD)


# ---- role based access control
def test_student_cannot_open_admin_pages(student_client):
    assert student_client.get("/admin/dashboard").status_code == 403
    assert student_client.get("/admin/datasets").status_code == 403
    assert student_client.get("/students/").status_code == 403
    assert student_client.get("/prediction/new").status_code == 403


def test_teacher_cannot_open_admin_pages(teacher_client):
    assert teacher_client.get("/admin/dashboard").status_code == 403
    assert teacher_client.get("/students/add").status_code == 403
    assert teacher_client.get("/admin/settings").status_code == 403


def test_admin_cannot_open_student_dashboard(admin_client):
    assert admin_client.get("/student/dashboard").status_code == 403


def test_teacher_sees_only_own_class_students(app, teacher_client):
    own, other = app.test_ids["S001"], app.test_ids["S002"]
    assert teacher_client.get(f"/students/{own}").status_code == 200
    assert teacher_client.get(f"/students/{other}").status_code == 403


def test_student_sees_only_own_record(app, student_client):
    own, other = app.test_ids["S001"], app.test_ids["S002"]
    assert student_client.get(f"/students/{own}").status_code == 200
    assert student_client.get(f"/students/{other}").status_code == 403
