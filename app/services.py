"""Small helper functions with the app's rules.

The routes (blueprints) only read the form and call these functions.
Keeping the rules here means we can unit test them without a browser.
"""
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.orm import joinedload, selectinload

from . import db
from .models import Course, Material, Report, ReportStatus, Role, User, Vote


class ServiceError(Exception):
    """A problem we can show to the user as a message."""


def _commit():
    try:
        db.session.commit()
    except SQLAlchemyError:
        db.session.rollback()
        raise ServiceError("Something went wrong while saving. Please try again.")


# ---------- Accounts (US-01, US-02) ----------

def register_user(username, password):
    username = (username or "").strip()
    if not username:
        raise ServiceError("Username is required")
    if len(password or "") < 8:
        raise ServiceError("Password must be at least 8 characters")
    if User.query.filter_by(username=username).first():
        raise ServiceError("This username is already taken")
    user = User(username=username, role=Role.STUDENT)
    user.set_password(password)
    db.session.add(user)
    _commit()
    return user


def authenticate(username, password):
    """Return the user if username and password are right, otherwise None."""
    user = User.query.filter_by(username=(username or "").strip()).first()
    if user and user.check_password(password or ""):
        return user
    return None


# ---------- Search (US-13) ----------

# BUG-02 fix: SQLite's ilike only ignores case for English letters (A-Z),
# so "istatistik" did not find "İstatistik". We now compare in Python after
# turning Turkish letters into simple ones: İ/I/ı -> i, Ç -> c, Ş -> s, ...
TURKISH_TO_SIMPLE = str.maketrans("İIıÇçŞşĞğÖöÜü", "iiiccssggoouu")


def simplify(text):
    return (text or "").translate(TURKISH_TO_SIMPLE).lower()


def courses_in_order():
    """All courses from A to Z. Small and capital letters count the same (FR-6)."""
    return sorted(Course.query.all(), key=lambda course: simplify(course.name))


def course_matches(course, q):
    """True if the simplified text q is in the course name or code ("math1071" finds "MATH 1071")."""
    code = simplify(course.code).replace(" ", "")
    return q in simplify(course.name) or q.replace(" ", "") in code


def search_courses(q):
    q = simplify(q).strip()
    if not q:
        return []
    return [course for course in courses_in_order() if course_matches(course, q)]


def search_materials(q):
    q = simplify(q).strip()
    if not q:
        return []
    # BUG-05 fix: load each material's course and votes together with the
    # materials (2 queries) instead of one extra query per result (N+1 problem)
    all_materials = (Material.query
                     .options(joinedload(Material.course), selectinload(Material.votes))
                     .order_by(Material.created_at.desc()).all())
    results = []
    for material in all_materials:
        if q in simplify(material.title) or course_matches(material.course, q):
            results.append(material)
    return results


# ---------- Voting (US-14) ----------

def toggle_vote(user, material):
    """First click adds a vote, second click removes it. Returns True if the vote is now on."""
    vote = db.session.get(Vote, (user.id, material.id))
    if vote:
        db.session.delete(vote)
        _commit()
        return False
    db.session.add(Vote(user_id=user.id, material_id=material.id))
    _commit()
    return True


def has_voted(user, material):
    return db.session.get(Vote, (user.id, material.id)) is not None


# ---------- Reporting and moderation (US-16, US-17, US-18) ----------

def has_reported(user, material):
    return Report.query.filter_by(reporter_id=user.id, material_id=material.id).first() is not None


def report_material(user, material, reason):
    reason = (reason or "").strip()
    if not reason:
        raise ServiceError("Please write a short reason")
    if len(reason) > 200:
        raise ServiceError("The reason must be at most 200 characters")
    if has_reported(user, material):
        raise ServiceError("You already reported this material")
    report = Report(material_id=material.id, reporter_id=user.id, reason=reason)
    db.session.add(report)
    _commit()
    return report


def open_reports():
    return Report.query.filter_by(status=ReportStatus.OPEN).order_by(Report.created_at).all()


def dismiss_report(report):
    report.dismiss()
    _commit()


def delete_material(material, storage):
    """Remove the file first, then the record; open reports become RESOLVED (D3 sequence diagram 3)."""
    storage.delete(material.filename)
    for report in material.reports:
        if report.status == ReportStatus.OPEN:
            report.resolve()
        report.material_id = None
    db.session.delete(material)
    _commit()
