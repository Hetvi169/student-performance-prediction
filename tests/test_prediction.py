from app.models import Prediction
from tests.conftest import GOOD_INPUT


def _predict(client, sid, **override):
    data = dict(GOOD_INPUT, student_id=str(sid), **override)
    return client.post("/prediction/new", data=data)


def test_prediction_saved_and_redirects(app, teacher_client):
    sid = app.test_ids["S001"]
    r = _predict(teacher_client, sid)
    assert r.status_code == 302 and "/prediction/result/" in r.headers["Location"]
    p = Prediction.query.filter_by(student_id=sid).first()
    assert p is not None and 0 <= p.predicted_marks <= 100
    assert p.category in ("Excellent", "Very Good", "Good", "Average", "Needs Improvement")
    assert len(p.recommendations) >= 1


def test_result_page_shows_estimate_notice(app, teacher_client):
    r = _predict(teacher_client, app.test_ids["S001"])
    page = teacher_client.get(r.headers["Location"])
    assert page.status_code == 200 and b"ML-based estimate" in page.data


def test_invalid_prediction_input(app, teacher_client):
    sid = app.test_ids["S001"]
    for field, value in [("attendance_percentage", "130"), ("internal_marks", "abc"),
                         ("study_hours_per_day", "-2"), ("assignments_completed", "")]:
        assert _predict(teacher_client, sid, **{field: value}).status_code == 400, field
    assert Prediction.query.count() == 0


def test_prediction_for_unauthorised_student_blocked(app, teacher_client):
    r = _predict(teacher_client, app.test_ids["S002"])      # other teacher's class
    assert r.status_code == 400 and Prediction.query.count() == 0


def test_student_cannot_predict(app, student_client):
    assert _predict(student_client, app.test_ids["S001"]).status_code == 403


def test_history_scoped_and_filtered(app, teacher_client, admin_client):
    _predict(teacher_client, app.test_ids["S001"])
    _predict(admin_client, app.test_ids["S002"])
    page = teacher_client.get("/prediction/history")
    assert page.status_code == 200 and b"Student S001" in page.data and b"Student S002" not in page.data
    assert admin_client.get("/prediction/history").status_code == 200
    assert admin_client.get("/prediction/history?category=Excellent&date_from=2020-01-01").status_code == 200


def test_student_sees_only_own_history(app, teacher_client, admin_client, client):
    _predict(admin_client, app.test_ids["S002"])
    from tests.conftest import login
    login(client, "S001")
    page = client.get("/prediction/history")
    assert page.status_code == 200 and b"Student S002" not in page.data


def test_other_students_prediction_forbidden(app, admin_client, student_client):
    r = _predict(admin_client, app.test_ids["S002"])
    assert student_client.get(r.headers["Location"]).status_code == 403


def test_compare_predictions(app, teacher_client):
    sid = app.test_ids["S001"]
    _predict(teacher_client, sid)
    _predict(teacher_client, sid, internal_marks="40")
    ids = [p.id for p in Prediction.query.filter_by(student_id=sid).all()]
    assert teacher_client.get(f"/prediction/compare?a={ids[0]}&b={ids[1]}").status_code == 200


def test_delete_prediction(app, teacher_client):
    _predict(teacher_client, app.test_ids["S001"])
    pid = Prediction.query.first().id
    assert teacher_client.post(f"/prediction/{pid}/delete").status_code == 302
    assert Prediction.query.count() == 0


def test_configurable_thresholds_change_category(app, admin_client, teacher_client):
    admin_client.post("/admin/settings", data={"excellent": "99", "very_good": "98", "good": "97", "average": "96",
                                              "support_threshold": "50", "min_r2_to_activate": "0.5"})
    _predict(teacher_client, app.test_ids["S001"])
    assert Prediction.query.first().category == "Needs Improvement"


def test_invalid_thresholds_rejected(admin_client):
    r = admin_client.post("/admin/settings", data={"excellent": "50", "very_good": "60", "good": "70", "average": "80",
                                                  "support_threshold": "50", "min_r2_to_activate": "0.5"},
                          follow_redirects=True)
    assert b"decreasing order" in r.data


def test_analysis_and_recommendation_pages(app, teacher_client):
    sid = app.test_ids["S001"]
    _predict(teacher_client, sid)
    assert teacher_client.get(f"/prediction/analysis?student_id={sid}").status_code == 200
    assert teacher_client.get(f"/prediction/recommendations?student_id={sid}").status_code == 200
    assert teacher_client.get(f"/prediction/analysis?student_id={app.test_ids['S002']}").status_code == 403
