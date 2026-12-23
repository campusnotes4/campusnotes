"""API tests - Endpoint: POST /upload (+ GET /courses/<code> to see the result)."""
import os

from app.models import Material
from tests.conftest import login, pdf_file


def upload(client, title="Week 1 notes", course="MAT1071", type="NOTES", file=None):
    data = {"title": title, "course": course, "type": type,
            "file": file if file is not None else pdf_file()}
    return client.post("/upload", data=data, content_type="multipart/form-data")


def test_upload_valid_pdf_is_saved_and_listed(client, app, student, course):
    login(client)
    res = upload(client)
    assert res.status_code == 302
    assert res.headers["Location"] == "/courses/MAT1071"
    material = Material.query.one()
    assert os.path.exists(os.path.join(app.config["UPLOAD_FOLDER"], material.filename))
    page = client.get("/courses/MAT1071")
    assert b"Week 1 notes" in page.data


def test_upload_without_title_returns_400(client, student, course):
    login(client)
    res = upload(client, title="")
    assert res.status_code == 400
    assert b"Title is required" in res.data
    assert Material.query.count() == 0


def test_upload_docx_returns_400(client, student, course):
    login(client)
    res = upload(client, file=pdf_file("homework.docx"))
    assert res.status_code == 400
    assert b"Only PDF, JPG and PNG files are allowed" in res.data


def test_upload_file_over_10_mb_shows_message(client, student, course):
    login(client)
    big = pdf_file("big.pdf", data=b"x" * (10 * 1024 * 1024 + 1))
    res = upload(client, file=big)
    assert res.status_code == 400
    assert b"The file must be smaller than 10 MB" in res.data
    assert Material.query.count() == 0


def test_upload_as_guest_redirects_to_login(client, course):
    res = upload(client)
    assert res.status_code == 302
    assert "/auth/login" in res.headers["Location"]
    assert Material.query.count() == 0


def test_course_page_of_unknown_course_returns_404(client):
    assert client.get("/courses/NOPE999").status_code == 404


def test_upload_file_of_exactly_10_mb_is_accepted(client, student, course):
    # Boundary value: SRS says "under/at most 10 MB", so exactly 10 MB must work
    login(client)
    res = upload(client, file=pdf_file("big.pdf", data=b"x" * (10 * 1024 * 1024)))
    assert res.status_code == 302
    assert Material.query.count() == 1


def test_upload_far_over_the_limit_still_gets_friendly_message(client, student, course):
    # 12 MB is stopped by Flask itself (413); our error handler turns it into a message
    login(client)
    res = upload(client, file=pdf_file("huge.pdf", data=b"x" * (12 * 1024 * 1024)))
    assert res.status_code == 400
    assert b"The file must be smaller than 10 MB" in res.data
