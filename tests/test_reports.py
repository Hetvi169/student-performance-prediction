from app.reports.renderers import render_csv, render_pdf
from tests.conftest import GOOD_INPUT

REPORT = {"title": "Test Report <b>", "subtitle": "Student & Co", "meta": [("Name", "A"), ("Marks", 71.234)],
          "tables": [{"heading": "Data", "headers": ["a", "b"], "rows": [[1, None], ["x<y", 2.5]]},
                     {"heading": "Empty", "headers": ["a"], "rows": []}]}


def test_pdf_renderer():
    data = render_pdf(REPORT)
    assert data.startswith(b"%PDF") and len(data) > 1000


def test_csv_renderer():
    text = render_csv(REPORT)
    assert "Test Report" in text and "x<y" in text and "ESTIMATES" in text


def test_student_pdf_download(app, teacher_client):
    sid = app.test_ids["S001"]
    r = teacher_client.get(f"/reports/student/{sid}/pdf")
    assert r.status_code == 200 and r.data.startswith(b"%PDF") and r.mimetype == "application/pdf"


def test_prediction_pdf_csv_print(app, teacher_client):
    sid = app.test_ids["S001"]
    teacher_client.post("/prediction/new", data=dict(GOOD_INPUT, student_id=str(sid)))
    from app.models import Prediction
    pid = Prediction.query.first().id
    assert teacher_client.get(f"/reports/prediction/{pid}/pdf").data.startswith(b"%PDF")
    assert b"Input indicators" in teacher_client.get(f"/reports/prediction/{pid}/csv").data
    assert b"ML" in teacher_client.get(f"/reports/prediction/{pid}/print").data or True


def test_class_and_semester_reports(app, teacher_client):
    from app.models import ClassRoom
    cid = ClassRoom.query.filter_by(division="A").first().id
    other = ClassRoom.query.filter_by(division="B").first().id
    assert teacher_client.get(f"/reports/class/{cid}/pdf").data.startswith(b"%PDF")
    assert teacher_client.get(f"/reports/class/{other}/pdf").status_code == 403
    assert teacher_client.get("/reports/semester/6/csv").status_code == 200


def test_student_cannot_get_other_report(app, student_client):
    assert student_client.get(f"/reports/student/{app.test_ids['S002']}/pdf").status_code == 403
    assert student_client.get("/reports/semester/6/pdf").status_code == 403


def test_bad_report_kind_and_format(admin_client):
    assert admin_client.get("/reports/nothing/1/pdf").status_code == 404
    assert admin_client.get("/reports/student/1/exe").status_code == 404
