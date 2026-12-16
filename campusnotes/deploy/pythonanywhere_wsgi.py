# Copy everything below into the WSGI configuration file on PythonAnywhere
# (Web tab -> "WSGI configuration file" link) and put your username in it.
# The secret key is made automatically the first time and kept in
# ~/campusnotes/instance/secret_key.txt, which is not in GitHub (NFR-11).
import sys

project_folder = "/home/YOURUSERNAME/campusnotes"
if project_folder not in sys.path:
    sys.path.insert(0, project_folder)

from app import create_app  # noqa: E402

application = create_app()
