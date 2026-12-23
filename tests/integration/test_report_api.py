"""API tests - Endpoint: POST /materials/<id>/report."""
from app.models import Report
from tests.conftest import login, make_material, make_user


def test_report_valid_shows_thank_you(client, app, student, course):
    material = make_material(course, make_user("owner"), app=app)
    login(client)
    res = client.post(f"/materials/{material.id}/report", data={"reason": "Current exam"},
                      follow_redirects=True)
    assert res.status_code == 200
    assert b"Thank you, an admin will review it" in res.data
    assert Report.query.count() == 1


def test_report_twice_returns_400(client, app, student, course):
    material = make_material(course, make_user("owner"), app=app)
    login(client)
    client.post(f"/materials/{material.id}/report", data={"reason": "Current exam"})
    res = client.post(f"/materials/{material.id}/report", data={"reason": "Again"})
    assert res.status_code == 400
    assert b"already reported" in res.data
    assert Report.query.count() == 1


def test_report_button_is_disabled_after_reporting(client, app, student, course):
    material = make_material(course, make_user("owner"), app=app)
    login(client)
    client.post(f"/materials/{material.id}/report", data={"reason": "Current exam"})
    page = client.get("/courses/MAT1071")
    assert b"disabled" in page.data


def test_report_as_guest_redirects_to_login(client, app, student, course):
    material = make_material(course, student, app=app)
    res = client.post(f"/materials/{material.id}/report", data={"reason": "x"})
    assert res.status_code == 302
    assert "/auth/login" in res.headers["Location"]


def test_student_can_write_a_reason_on_the_course_page(client, app, student, course):
    make_material(course, make_user("owner"), app=app)
    login(client)
    page = client.get("/courses/MAT1071").get_data(as_text=True)
    assert 'name="reason"' in page
    assert 'type="hidden" name="reason"' not in page
