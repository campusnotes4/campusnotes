"""Unit tests - Component 6: moderation service (report, dismiss, delete).

delete_material() needs FileStorage. Here we give it a MagicMock instead of
the real FileStorage, so the test does not depend on files on disk and we can
check that the file is deleted exactly once.
"""
from unittest.mock import MagicMock

import pytest

from app import db
from app.models import Material, Report, ReportStatus, Vote
from app.services import ServiceError, delete_material, dismiss_report, report_material, toggle_vote
from tests.conftest import make_course, make_material, make_user


@pytest.fixture
def data(app):
    owner = make_user("owner")
    reporter = make_user("reporter")
    material = make_material(make_course(), owner, "Leaked exam")
    return owner, reporter, material


def test_report_is_saved_as_open(data):
    _, reporter, material = data
    report = report_material(reporter, material, "This is a current exam")
    assert report.status == ReportStatus.OPEN
    assert report.reason == "This is a current exam"


def test_report_needs_a_reason(data):
    _, reporter, material = data
    with pytest.raises(ServiceError, match="short reason"):
        report_material(reporter, material, "  ")


def test_reason_longer_than_200_characters_is_rejected(data):
    _, reporter, material = data
    with pytest.raises(ServiceError, match="at most 200"):
        report_material(reporter, material, "x" * 201)


def test_same_student_cannot_report_twice(data):
    _, reporter, material = data
    report_material(reporter, material, "Wrong course")
    with pytest.raises(ServiceError, match="already reported"):
        report_material(reporter, material, "Wrong course again")
    assert Report.query.count() == 1


def test_dismiss_keeps_the_material(data):
    _, reporter, material = data
    report = report_material(reporter, material, "Not sure")
    dismiss_report(report)
    assert report.status == ReportStatus.DISMISSED
    assert db.session.get(Material, material.id) is not None


def test_delete_material_removes_file_record_votes_and_resolves_reports(data):
    # Arrange
    owner, reporter, material = data
    report = report_material(reporter, material, "Current exam")
    toggle_vote(owner, material)
    filename, material_id = material.filename, material.id
    fake_storage = MagicMock()  # stands in for FileStorage
    # Act
    delete_material(material, fake_storage)
    # Assert
    fake_storage.delete.assert_called_once_with(filename)
    assert db.session.get(Material, material_id) is None
    assert Vote.query.count() == 0
    assert report.status == ReportStatus.RESOLVED


def test_delete_does_not_change_an_already_dismissed_report(data):
    owner, reporter, material = data
    other = make_user("other")
    old = report_material(reporter, material, "Spam?")
    dismiss_report(old)
    new = report_material(other, material, "Current exam")
    delete_material(material, MagicMock())
    assert old.status == ReportStatus.DISMISSED
    assert new.status == ReportStatus.RESOLVED
