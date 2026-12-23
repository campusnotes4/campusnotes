"""Shared test setup (pytest fixtures).

Every test gets:
  - a new Flask app with an EMPTY in-memory SQLite database ("sqlite://"),
  - its own temporary uploads folder (pytest's tmp_path),
so tests never touch the real campusnotes.db or the real uploads folder,
and one test can never break another.
"""
import io

import pytest

from app import create_app, db
from app.models import Course, Material, MaterialType, Role, User

PDF_BYTES = b"%PDF-1.4 small test file"


@pytest.fixture
def app(tmp_path):
    app = create_app({
        "TESTING": True,
        "SQLALCHEMY_DATABASE_URI": "sqlite://",  # in-memory database
        "UPLOAD_FOLDER": str(tmp_path / "uploads"),
        "SECRET_KEY": "test",
        "WTF_CSRF_ENABLED": False,  # forms in tests have no token; tested on its own in test_security_api.py
    })
    with app.app_context():
        yield app
        db.session.remove()
        db.drop_all()
        db.engine.dispose()  # close the in-memory database


@pytest.fixture
def client(app):
    return app.test_client()


# ---------- helpers that create test data ----------

def make_user(username="ayse", password="password123", role=Role.STUDENT):
    user = User(username=username, role=role)
    user.set_password(password)
    db.session.add(user)
    db.session.commit()
    return user


def make_course(code="MAT1071", name="Calculus I"):
    course = Course(code=code, name=name)
    db.session.add(course)
    db.session.commit()
    return course


def make_material(course, uploader, title="Week 1 notes", type=MaterialType.NOTES, app=None,
                  write_file=True):
    filename = f"test-{title.replace(' ', '_')}.pdf"
    if write_file and app is not None:
        with open(f"{app.config['UPLOAD_FOLDER']}/{filename}", "wb") as f:
            f.write(PDF_BYTES)
    material = Material(title=title, type=type, filename=filename,
                        course_id=course.id, uploader_id=uploader.id)
    db.session.add(material)
    db.session.commit()
    return material


def login(client, username="ayse", password="password123"):
    return client.post("/auth/login", data={"username": username, "password": password})


def pdf_file(name="notes.pdf", data=PDF_BYTES):
    """A fake uploaded file for the test client."""
    return (io.BytesIO(data), name)


@pytest.fixture
def student(app):
    return make_user("ayse", "password123")


@pytest.fixture
def admin(app):
    return make_user("admin", "adminpass123", role=Role.ADMIN)


@pytest.fixture
def course(app):
    return make_course()
