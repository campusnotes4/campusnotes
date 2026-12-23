"""API tests - Endpoint: POST /materials/<id>/vote."""
from app import db
from app.models import Vote
from tests.conftest import login, make_material


def test_vote_then_unvote(client, app, student, course):
    material = make_material(course, student, app=app)
    login(client)
    res = client.post(f"/materials/{material.id}/vote")
    assert res.status_code == 302
    assert Vote.query.count() == 1
    client.post(f"/materials/{material.id}/vote")
    assert Vote.query.count() == 0


def test_vote_count_is_shown_on_course_page(client, app, student, course):
    material = make_material(course, student, app=app)
    login(client)
    client.post(f"/materials/{material.id}/vote")
    page = client.get("/courses/MAT1071")
    assert b"Remove vote" in page.data


def test_vote_as_guest_redirects_to_login(client, app, student, course):
    material = make_material(course, student, app=app)
    res = client.post(f"/materials/{material.id}/vote")
    assert res.status_code == 302
    assert "/auth/login" in res.headers["Location"]
    assert Vote.query.count() == 0


def test_vote_on_unknown_material_returns_404(client, student):
    login(client)
    assert client.post("/materials/9999/vote").status_code == 404


def test_guest_who_votes_is_back_on_the_course_page_after_login(client, app, student, course):
    material = make_material(course, student, app=app)
    res = client.post(f"/materials/{material.id}/vote",
                      headers={"Referer": "http://localhost/courses/MAT1071"})
    res = client.post(res.headers["Location"], data={"username": "ayse", "password": "password123"},
                      follow_redirects=True)
    assert res.status_code == 200
    assert res.request.path == "/courses/MAT1071"
