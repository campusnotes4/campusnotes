"""Unit tests - Component 5: vote service (toggle_vote, FR-17, FR-18, FR-19)."""
from unittest.mock import patch

import pytest
from sqlalchemy.exc import SQLAlchemyError

from app import db
from app.models import Vote
from app.services import ServiceError, has_voted, toggle_vote
from tests.conftest import make_course, make_material, make_user


def test_first_click_adds_a_vote(app):
    # Arrange
    user = make_user()
    material = make_material(make_course(), user)
    # Act
    result = toggle_vote(user, material)
    # Assert
    assert result is True
    assert material.vote_count() == 1
    assert has_voted(user, material)


def test_second_click_removes_the_vote(app):
    user = make_user()
    material = make_material(make_course(), user)
    toggle_vote(user, material)
    result = toggle_vote(user, material)
    db.session.refresh(material)
    assert result is False
    assert material.vote_count() == 0


def test_one_student_can_never_have_two_votes_on_one_material(app):
    user = make_user()
    material = make_material(make_course(), user)
    for _ in range(5):
        toggle_vote(user, material)
    assert Vote.query.filter_by(user_id=user.id, material_id=material.id).count() <= 1


def test_votes_from_different_students_add_up(app):
    a, b = make_user("a"), make_user("b")
    material = make_material(make_course(), a)
    toggle_vote(a, material)
    toggle_vote(b, material)
    assert material.vote_count() == 2


def test_top_materials_are_sorted_by_votes(app):
    a, b = make_user("a"), make_user("b")
    course = make_course()
    low = make_material(course, a, "Low")
    high = make_material(course, a, "High")
    toggle_vote(a, high)
    toggle_vote(b, high)
    toggle_vote(a, low)
    db.session.refresh(course)
    assert [m.title for m in course.top_materials()] == ["High", "Low"]


def test_database_error_while_voting_is_handled(app):
    user = make_user()
    material = make_material(make_course(), user)
    with patch.object(db.session, "commit", side_effect=SQLAlchemyError("locked")):
        with pytest.raises(ServiceError):
            toggle_vote(user, material)
    assert Vote.query.count() == 0
