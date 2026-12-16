"""Unit tests - Component 2: FileStorage (file type, file size, save, delete).

FileStorage is tested with pytest's tmp_path, a temporary folder that is
deleted after the test, so the real uploads folder is never touched.
"""
import io
import os

import pytest
from werkzeug.datastructures import FileStorage as UploadedFile

from app.storage import FileStorage

MB = 1024 * 1024


def fake_upload(filename, size=100):
    """Build an uploaded file object like the one Flask gives us, without a browser."""
    return UploadedFile(stream=io.BytesIO(b"x" * size), filename=filename)


@pytest.fixture
def storage(tmp_path):
    return FileStorage(str(tmp_path))


@pytest.mark.parametrize("name", ["notes.pdf", "photo.jpg", "scan.png"])
def test_allowed_file_types_pass(storage, name):
    assert storage.check(fake_upload(name)) is None
    assert storage.is_allowed(fake_upload(name)) is True


@pytest.mark.parametrize("name", ["report.docx", "archive.zip", "virus.exe", "no_extension"])
def test_other_file_types_are_rejected(storage, name):
    assert storage.check(fake_upload(name)) == "Only PDF, JPG and PNG files are allowed"


@pytest.mark.parametrize("name", ["NOTES.PDF", "IMG_2041.JPG", "Scan.Png"])
def test_upper_case_extensions_are_allowed(storage, name):
    # Phones often save photos as .JPG, so upper case must also work
    assert storage.check(fake_upload(name)) is None


def test_missing_file_gives_a_message(storage):
    assert storage.check(fake_upload("")) == "Please choose a file"
    assert storage.check(None) == "Please choose a file"


def test_file_of_exactly_10_mb_is_allowed(storage):
    assert storage.check(fake_upload("big.pdf", size=10 * MB)) is None


def test_file_over_10_mb_is_rejected(storage):
    assert storage.check(fake_upload("big.pdf", size=10 * MB + 1)) == "The file must be smaller than 10 MB"


def test_save_uses_a_new_random_name_and_keeps_the_extension(storage, tmp_path):
    # Arrange
    upload = fake_upload("../../secret notes.pdf")
    # Act
    new_name = storage.save(upload)
    # Assert
    assert new_name.endswith(".pdf")
    assert "/" not in new_name and "secret" not in new_name
    assert os.path.exists(tmp_path / new_name)


def test_two_saves_never_use_the_same_name(storage):
    assert storage.save(fake_upload("a.pdf")) != storage.save(fake_upload("a.pdf"))


def test_delete_removes_the_file(storage, tmp_path):
    name = storage.save(fake_upload("a.pdf"))
    storage.delete(name)
    assert not os.path.exists(tmp_path / name)


def test_delete_of_a_missing_file_does_not_crash(storage):
    storage.delete("does-not-exist.pdf")  # should not raise
