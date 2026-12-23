"""API tests - Endpoints: POST /auth/signup, POST /auth/login, GET /auth/logout."""
from app.models import User
from tests.conftest import login, make_user


def test_signup_valid_creates_account_and_logs_in(client):
    res = client.post("/auth/signup", data={"username": "ayse", "password": "password123"})
    assert res.status_code == 302                      # redirect to home page
    assert User.query.filter_by(username="ayse").count() == 1
    home = client.get("/")
    assert b"ayse" in home.data                        # username shown at the top (US-02)


def test_signup_short_password_returns_400(client):
    res = client.post("/auth/signup", data={"username": "ayse", "password": "short"})
    assert res.status_code == 400
    assert b"at least 8 characters" in res.data
    assert User.query.count() == 0


def test_signup_taken_username_returns_400(client, student):
    res = client.post("/auth/signup", data={"username": "ayse", "password": "password123"})
    assert res.status_code == 400
    assert b"This username is already taken" in res.data


def test_login_valid_redirects_to_home(client, student):
    res = login(client, "ayse", "password123")
    assert res.status_code == 302
    assert res.headers["Location"] == "/"


def test_login_wrong_password_returns_401(client, student):
    res = login(client, "ayse", "wrongpass1")
    assert res.status_code == 401
    assert b"Wrong username or password" in res.data


def test_after_logout_upload_page_needs_login(client, student):
    login(client)
    client.get("/auth/logout")
    res = client.get("/upload")
    assert res.status_code == 302
    assert "/auth/login" in res.headers["Location"]


def test_login_never_sends_the_user_to_another_website(client, student):
    for bad in ("//example.com", "/\\example.com", "https://example.com"):
        res = client.post("/auth/login", query_string={"next": bad},
                          data={"username": "ayse", "password": "password123"})
        assert res.headers["Location"] == "/"
        client.get("/auth/logout")


def test_login_returns_to_the_page_the_guest_wanted(client, student, course):
    res = client.get("/upload?course=MAT1071")
    res = client.post(res.headers["Location"], data={"username": "ayse", "password": "password123"})
    assert res.headers["Location"] == "/upload?course=MAT1071"
