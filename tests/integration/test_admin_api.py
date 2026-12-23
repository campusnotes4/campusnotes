"""API tests - Endpoints: GET /admin/reports, POST /admin/materials/<id>/delete,
POST /admin/reports/<id>/dismiss, POST /admin/courses/new."""
import os

from app import db
from app.models import Course, Material, Report, ReportStatus
from app.services import report_material
from tests.conftest import login, make_material


def reported_material(app, student, course):
    material = make_material(course, student, "Leaked exam", app=app)
    report_material(student, material, "This is the current midterm")
    return material


def test_admin_sees_reports_with_reason_and_count(client, app, admin, student, course):
    reported_material(app, student, course)
    login(client, "admin", "adminpass123")
    res = client.get("/admin/reports")
    assert res.status_code == 200
    assert b"Leaked exam" in res.data
    assert b"This is the current midterm" in res.data


def test_student_gets_403_on_reports_page(client, student):
    login(client)
    res = client.get("/admin/reports")
    assert res.status_code == 403
    assert b"Access denied" in res.data


def test_guest_is_sent_to_login_from_reports_page(client):
    res = client.get("/admin/reports")
    assert res.status_code == 302
    assert "/auth/login" in res.headers["Location"]


def test_admin_delete_removes_file_record_and_resolves_report(client, app, admin, student, course):
    material = reported_material(app, student, course)
    material_id, path = material.id, material.file_path()
    report_id = Report.query.one().id
    login(client, "admin", "adminpass123")
    res = client.post(f"/admin/materials/{material_id}/delete")
    assert res.status_code == 302
    db.session.expire_all()
    assert db.session.get(Material, material_id) is None
    assert not os.path.exists(path)
    assert db.session.get(Report, report_id).status == ReportStatus.RESOLVED


def test_student_cannot_use_admin_delete(client, app, student, course):
    material = reported_material(app, student, course)
    login(client)
    assert client.post(f"/admin/materials/{material.id}/delete").status_code == 403
    assert db.session.get(Material, material.id) is not None


def test_admin_dismiss_keeps_material(client, app, admin, student, course):
    material = reported_material(app, student, course)
    report_id, material_id = Report.query.one().id, material.id
    login(client, "admin", "adminpass123")
    res = client.post(f"/admin/reports/{report_id}/dismiss")
    assert res.status_code == 302
    db.session.expire_all()
    assert db.session.get(Report, report_id).status == ReportStatus.DISMISSED
    assert db.session.get(Material, material_id) is not None


def test_admin_adds_a_course(client, admin):
    login(client, "admin", "adminpass123")
    res = client.post("/admin/courses/new", data={"code": "bto2110", "name": "Çokluortam Tasarımı"})
    assert res.status_code == 302
    assert Course.query.filter_by(code="BTO2110").count() == 1


def test_admin_adding_existing_course_returns_400(client, admin, course):
    login(client, "admin", "adminpass123")
    res = client.post("/admin/courses/new", data={"code": "MAT1071", "name": "Calculus again"})
    assert res.status_code == 400
    assert b"This course already exists" in res.data
