"""API tests - Endpoint: GET /search?q=..."""
from tests.conftest import make_course, make_material, make_user


def add_data(app):
    user = make_user()
    make_material(make_course("MAT1071", "Calculus I"), user, "Limits cheat sheet", app=app)
    make_material(make_course("MAT2061", "Olasılık ve İstatistik"), user, "Final 2025", app=app)


def test_search_returns_matching_materials(client, app):
    add_data(app)
    res = client.get("/search?q=calculus")
    assert res.status_code == 200
    assert b"Limits cheat sheet" in res.data
    assert b"Final 2025" not in res.data


def test_search_is_case_insensitive(client, app):
    add_data(app)
    assert b"Limits cheat sheet" in client.get("/search?q=LIMITS").data


def test_search_with_turkish_letters(client, app):
    add_data(app)
    res = client.get("/search", query_string={"q": "istatistik"})
    assert "Final 2025".encode() in res.data


def test_search_without_match_says_no_results(client, app):
    add_data(app)
    res = client.get("/search?q=physics")
    assert res.status_code == 200
    assert b"No results" in res.data


def test_search_works_for_guests_and_empty_query(client):
    res = client.get("/search?q=")
    assert res.status_code == 200
    assert b"No results" in res.data
