"""Unit tests - Component 3: account service (register_user, authenticate)."""
from unittest.mock import patch

import pytest
from sqlalchemy.exc import SQLAlchemyError

from app import db
from app.models import Role, User
from app.services import ServiceError, authenticate, register_user
from tests.conftest import make_user


def test_register_user_creates_a_student(app):
    user = register_user("ayse", "password123")
    assert user.id is not None
    assert user.role == Role.STUDENT
    assert User.query.count() == 1


def test_register_user_fails_if_username_is_taken(app):
    # Arrange: a user with this name already exists
    make_user("ayse")
    # Act + Assert
    with pytest.raises(ServiceError, match="This username is already taken"):
        register_user("ayse", "anotherpass1")
    assert User.query.count() == 1


def test_register_user_rejects_short_password(app):
    with pytest.raises(ServiceError, match="at least 8 characters"):
        register_user("ayse", "short")
    assert User.query.count() == 0


def test_register_user_accepts_exactly_8_characters(app):
    assert register_user("ayse", "12345678").id is not None


def test_register_user_rejects_empty_username(app):
    with pytest.raises(ServiceError, match="Username is required"):
        register_user("   ", "password123")


def test_register_user_database_error_is_handled(app):
    # Mock: make the database commit fail, like a locked or broken database file
    with patch.object(db.session, "commit", side_effect=SQLAlchemyError("disk I/O error")):
        with pytest.raises(ServiceError, match="Something went wrong"):
            register_user("ayse", "password123")
    assert User.query.count() == 0  # nothing half-saved (rollback worked)


def test_authenticate_with_right_password_returns_user(app):
    make_user("ayse", "password123")
    assert authenticate("ayse", "password123").username == "ayse"


def test_authenticate_with_wrong_password_returns_none(app):
    make_user("ayse", "password123")
    assert authenticate("ayse", "wrongpass1") is None
    assert authenticate("nobody", "password123") is None
