"""API tests - Endpoints: GET / (course list) and GET /courses/<code> (filter and sort)."""
from app.models import MaterialType
from app.services import toggle_vote
from tests.conftest import make_course, make_material, make_user


def test_home_lists_courses_in_alphabetical_order(client):
    make_course("FIZ1001", "Physics I")
    make_course("MAT1071", "Calculus I")
    page = client.get("/").get_data(as_text=True)
    assert page.index("Calculus I") < page.index("Physics I")


def test_home_without_courses_says_no_courses_yet(client):
    assert b"No courses yet" in client.get("/").data


def test_course_without_materials_says_no_materials_yet(client, course):
    res = client.get("/courses/MAT1071")
    assert res.status_code == 200
    assert b"No materials yet" in res.data
    assert b"Upload" in res.data


def test_filter_by_type_shows_only_past_exams(client, app, student, course):
    make_material(course, student, "Week 1 notes", MaterialType.NOTES, app=app)
    make_material(course, student, "Midterm 2025", MaterialType.PAST_EXAM, app=app)
    page = client.get("/courses/MAT1071?type=PAST_EXAM").data
    assert b"Midterm 2025" in page
    assert b"Week 1 notes" not in page
    all_page = client.get("/courses/MAT1071?type=ALL").data
    assert b"Week 1 notes" in all_page and b"Midterm 2025" in all_page


def test_sort_by_votes_puts_most_voted_first(client, app, course):
    a, b = make_user("a"), make_user("b")
    make_material(course, a, "Few votes", app=app)
    popular = make_material(course, a, "Many votes", app=app)
    toggle_vote(a, popular)
    toggle_vote(b, popular)
    page = client.get("/courses/MAT1071?sort=votes").get_data(as_text=True)
    assert page.index("Many votes") < page.index("Few votes")
