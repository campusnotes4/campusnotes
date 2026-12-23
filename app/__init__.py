"""CampusNotes - Flask application factory.

create_app() builds a new app every time it is called. The tests use this
to get a fresh app with an empty in-memory database for every test.
"""
import os
import secrets
from urllib.parse import urlparse

from flask import Flask, flash, redirect, render_template, request, url_for
from flask_login import LoginManager
from flask_sqlalchemy import SQLAlchemy
from flask_wtf.csrf import CSRFError, CSRFProtect

db = SQLAlchemy()
login_manager = LoginManager()
csrf = CSRFProtect()  # every POST form must send a secret csrf_token

# The project folder (the folder that holds app/, tests/, run.py)
BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


class Config:
    SECRET_KEY = os.environ.get("SECRET_KEY")  # if empty, made once and kept in instance/ (NFR-11)
    SQLALCHEMY_DATABASE_URI = os.environ.get("DATABASE_URL", "sqlite:///campusnotes.db")
    # Always <project folder>/uploads, also on a server where the current folder is different
    UPLOAD_FOLDER = os.environ.get("UPLOAD_FOLDER", os.path.join(BASE_DIR, "uploads"))
    # BUG-03/04 fix: the whole request also holds the title and other form fields,
    # so Flask's own limit is 11 MB. Our FileStorage checks the 10 MB file limit
    # and shows the friendly message (NFR-10).
    MAX_CONTENT_LENGTH = 11 * 1024 * 1024
    TESTING = False


def _load_or_create_secret_key(app):
    """Make a random secret key the first time and keep it in instance/secret_key.txt.

    instance/ is not in GitHub (.gitignore), so the key never becomes public,
    and nobody has to copy it by hand on the server.
    """
    os.makedirs(app.instance_path, exist_ok=True)
    path = os.path.join(app.instance_path, "secret_key.txt")
    if not os.path.exists(path):
        with open(path, "w") as f:
            f.write(secrets.token_hex(32))
    with open(path) as f:
        return f.read().strip()


def create_app(config=None):
    app = Flask(__name__)
    app.config.from_object(Config)
    if config:
        app.config.update(config)
    if not app.config.get("SECRET_KEY"):
        app.config["SECRET_KEY"] = _load_or_create_secret_key(app)

    os.makedirs(app.config["UPLOAD_FOLDER"], exist_ok=True)

    db.init_app(app)
    login_manager.init_app(app)
    csrf.init_app(app)

    @login_manager.unauthorized_handler
    def send_guest_to_login():
        """Guests go to the log-in page first, then back to where they were (FR-12)."""
        flash("Please log in first.")
        page = request.full_path.rstrip("?")
        if request.method == "POST":
            # A vote or report button is not a page we can open again,
            # so go back to the page the button was on
            page = urlparse(request.referrer or "").path or "/"
        return redirect(url_for("auth.login", next=page))

    from .auth import auth_bp
    from .materials import materials_bp
    from .admin import admin_bp

    app.register_blueprint(auth_bp)
    app.register_blueprint(materials_bp)
    app.register_blueprint(admin_bp)

    # Friendly error pages instead of a crash (NFR-17)
    @app.errorhandler(403)
    def forbidden(error):
        return render_template("error.html", message="Access denied"), 403

    @app.errorhandler(404)
    def not_found(error):
        message = getattr(error, "description", None) or "Page not found"
        return render_template("error.html", message=message), 404

    @app.errorhandler(405)
    def wrong_method(error):
        return render_template("error.html", message="This page cannot be opened directly"), 405

    @app.errorhandler(CSRFError)
    def csrf_error(error):
        # A form sent without our secret token, e.g. from another website
        return render_template("error.html", message="The form has expired. Please go back and try again."), 400

    @app.errorhandler(413)
    def too_large(error):
        # Files far over 11 MB are stopped by Flask before our code runs
        return render_template("error.html", message="The file must be smaller than 10 MB"), 400

    @app.errorhandler(500)
    def server_error(error):
        return render_template("error.html", message="Something went wrong. Please try again."), 500

    with app.app_context():
        db.create_all()

    return app
