"""API tests - Endpoints: GET /materials/<id>/file and POST /materials/<id>/delete (own material)."""
import os

from app import db
from app.models import Material
from tests.conftest import PDF_BYTES, login, make_material, make_user


def test_open_material_returns_the_file(client, app, student, course):
    material = make_material(course, student, app=app)
    res = client.get(f"/materials/{material.id}/file")
    assert res.status_code == 200
    assert res.data == PDF_BYTES


def test_missing_file_shows_friendly_404(client, app, student, course):
    material = make_material(course, student, app=app)
    os.remove(material.file_path())
    res = client.get(f"/materials/{material.id}/file")
    assert res.status_code == 404
    assert b"This file is no longer available" in res.data


def test_student_deletes_own_material(client, app, student, course):
    material = make_material(course, student, app=app)
    material_id = material.id
    login(client)
    res = client.post(f"/materials/{material_id}/delete")
    assert res.status_code == 302
    db.session.expire_all()
    assert db.session.get(Material, material_id) is None


def test_student_cannot_delete_someone_elses_material(client, app, student, course):
    material = make_material(course, make_user("owner"), app=app)
    login(client)
    assert client.post(f"/materials/{material.id}/delete").status_code == 403
