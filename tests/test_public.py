from app.models import ContactMessage
from tests.conftest import PASSWORD

VALID = {"name": "Visitor", "email": "visitor@example.com", "subject": "Demo request",
         "message": "Hello, I would like to see a demo of the system."}


def test_public_pages_open_without_login(client):
    for url in ("/", "/about", "/contact"):
        assert client.get(url).status_code == 200


def test_home_has_role_logins(client):
    page = client.get("/").data
    assert b"/login/admin" in page and b"/login/teacher" in page and b"/login/student" in page


def test_contact_message_saved(client):
    r = client.post("/contact", data=VALID)
    assert r.status_code == 302 and ContactMessage.query.count() == 1


def test_contact_validation(client):
    r = client.post("/contact", data=dict(VALID, email="bad", message="short"))
    assert r.status_code == 400 and ContactMessage.query.count() == 0


def test_contact_honeypot_ignored(client):
    client.post("/contact", data=dict(VALID, website="http://spam.example"))
    assert ContactMessage.query.count() == 0


def test_role_portals_render(client):
    for role in ("admin", "teacher", "student"):
        assert client.get(f"/login/{role}").status_code == 200
    assert client.get("/login/hacker").status_code == 404


def test_role_login_success_and_mismatch(app):
    ok = app.test_client().post("/login/student", data={"username": "S001", "password": PASSWORD})
    assert ok.status_code == 302 and "/student/dashboard" in ok.headers["Location"]
    wrong = app.test_client().post("/login/admin", data={"username": "S001", "password": PASSWORD})
    assert wrong.status_code == 403 and b"cannot log in on the Admin login page" in wrong.data


def test_logout_goes_to_home(admin_client):
    r = admin_client.post("/logout")
    assert r.status_code == 302 and r.headers["Location"].endswith("/")


def test_logged_in_user_sees_dashboard_button(admin_client):
    assert b"My Dashboard" in admin_client.get("/").data


def test_admin_can_read_messages_others_cannot(app, admin_client):
    app.test_client().post("/contact", data=VALID)
    assert b"Demo request" in admin_client.get("/admin/messages").data


def test_teacher_cannot_read_messages(teacher_client):
    assert teacher_client.get("/admin/messages").status_code == 403
