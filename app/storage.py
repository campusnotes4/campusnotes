"""FileStorage - the only class that touches the uploads folder (D3 class diagram 3)."""
import os
import uuid


class FileStorage:
    ALLOWED = {"pdf", "jpg", "png"}
    MAX_MB = 10

    def __init__(self, folder):
        self.folder = folder

    def _extension(self, filename):
        if "." not in filename:
            return ""
        # BUG-01 fix: phones save photos as .JPG, so compare in lower case
        return filename.rsplit(".", 1)[1].lower()

    def _size_in_bytes(self, file):
        file.stream.seek(0, os.SEEK_END)
        size = file.stream.tell()
        file.stream.seek(0)
        return size

    def check(self, file):
        """Return an error message, or None if the file is OK."""
        if file is None or file.filename == "":
            return "Please choose a file"
        if self._extension(file.filename) not in self.ALLOWED:
            return "Only PDF, JPG and PNG files are allowed"
        if self._size_in_bytes(file) > self.MAX_MB * 1024 * 1024:
            return "The file must be smaller than 10 MB"
        return None

    def is_allowed(self, file):
        return self.check(file) is None

    def save(self, file):
        """Save the file under a new random name and return that name (NFR-10)."""
        new_name = uuid.uuid4().hex + "." + self._extension(file.filename)
        file.save(os.path.join(self.folder, new_name))
        return new_name

    def delete(self, name):
        path = os.path.join(self.folder, name)
        if os.path.exists(path):
            os.remove(path)
