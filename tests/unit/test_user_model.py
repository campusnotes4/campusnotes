"""Unit tests - Component 1: User model (password hashing and roles)."""
from app.models import Role, User


def test_set_password_does_not_store_plain_text(app):
    # Arrange
    user = User(username="ayse")
    # Act
    user.set_password("password123")
    # Assert
    assert user.password_hash != "password123"
    assert "password123" not in user.password_hash


def test_check_password_accepts_the_right_password(app):
    user = User(username="ayse")
    user.set_password("password123")
    assert user.check_password("password123") is True


def test_check_password_rejects_a_wrong_password(app):
    user = User(username="ayse")
    user.set_password("password123")
    assert user.check_password("Password123") is False
    assert user.check_password("") is False


def test_same_password_gives_different_hashes_because_of_salt(app):
    a, b = User(username="a"), User(username="b")
    a.set_password("password123")
    b.set_password("password123")
    assert a.password_hash != b.password_hash


def test_is_admin_depends_on_role(app):
    assert User(username="s", role=Role.STUDENT).is_admin() is False
    assert User(username="a", role=Role.ADMIN).is_admin() is True
