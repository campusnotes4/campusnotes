"""API tests - CSRF protection on all POST forms (NFR-8).

The other tests switch CSRF off to keep them short. Here it is ON, like on the
real server: a form must send the secret token that our own page put into it.
A form sent from another website does not have the token and is rejected.
"""
import re

import pytest

from app import create_app, db
from app.models import User, Vote
from tests.conftest import make_course, make_material, make_user


@pytest.fixture
def csrf_app(tmp_path):
    app = create_app({
        "TESTING": True,
        "SQLALCHEMY_DATABASE_URI": "sqlite://",
        "UPLOAD_FOLDER": str(tmp_path / "uploads"),
        "SECRET_KEY": "test",
        "WTF_CSRF_ENABLED": True,
    })
    with app.app_context():
        yield app
        db.session.remove()
        db.drop_all()
        db.engine.dispose()


def token_from(page):
    return re.search(r'name="csrf_token" value="([^"]+)"', page.get_data(as_text=True)).group(1)


def test_form_without_csrf_token_is_rejected(csrf_app):
    client = csrf_app.test_client()
    res = client.post("/auth/signup", data={"username": "ayse", "password": "password123"})
    assert res.status_code == 400
    assert b"The form has expired" in res.data
    assert User.query.count() == 0


def test_form_with_token_from_our_page_works(csrf_app):
    make_user("ayse", "password123")
    client = csrf_app.test_client()
    token = token_from(client.get("/auth/login"))
    res = client.post("/auth/login", data={"username": "ayse", "password": "password123",
                                           "csrf_token": token})
    assert res.status_code == 302


def test_vote_without_token_is_rejected_even_when_logged_in(csrf_app):
    user = make_user("ayse", "password123")
    material = make_material(make_course(), user, app=csrf_app)
    client = csrf_app.test_client()
    token = token_from(client.get("/auth/login"))
    client.post("/auth/login", data={"username": "ayse", "password": "password123", "csrf_token": token})
    res = client.post(f"/materials/{material.id}/vote")  # like a hidden form on another site
    assert res.status_code == 400
    assert Vote.query.count() == 0
