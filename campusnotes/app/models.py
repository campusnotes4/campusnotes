"""Database models - the five classes from D3 class diagram 1."""
import enum
import os
from datetime import datetime

from flask import current_app
from flask_login import UserMixin
from werkzeug.security import check_password_hash, generate_password_hash

from . import db, login_manager


class Role(enum.Enum):
    STUDENT = "STUDENT"
    ADMIN = "ADMIN"


class MaterialType(enum.Enum):
    NOTES = "NOTES"
    PAST_EXAM = "PAST_EXAM"
    SOLUTION = "SOLUTION"


class ReportStatus(enum.Enum):
    OPEN = "OPEN"
    DISMISSED = "DISMISSED"
    RESOLVED = "RESOLVED"


class User(UserMixin, db.Model):
    id = db.Column(db.Integer, primary_key=True)
    username = db.Column(db.String(50), unique=True, nullable=False)
    password_hash = db.Column(db.String(255), nullable=False)
    role = db.Column(db.Enum(Role), nullable=False, default=Role.STUDENT)

    def set_password(self, pw):
        # Werkzeug makes a salted hash; the plain password is never stored (NFR-6)
        self.password_hash = generate_password_hash(pw)

    def check_password(self, pw):
        return check_password_hash(self.password_hash, pw)

    def is_admin(self):
        return self.role == Role.ADMIN


@login_manager.user_loader
def load_user(user_id):
    return db.session.get(User, int(user_id))


class Course(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    code = db.Column(db.String(20), unique=True, nullable=False)
    name = db.Column(db.String(120), nullable=False)
    materials = db.relationship("Material", backref="course", lazy=True)

    def top_materials(self):
        return sorted(self.materials, key=lambda m: m.vote_count(), reverse=True)


class Material(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    title = db.Column(db.String(150), nullable=False)
    type = db.Column(db.Enum(MaterialType), nullable=False)
    filename = db.Column(db.String(100), nullable=False)  # generated name on disk
    created_at = db.Column(db.DateTime, default=datetime.now)
    course_id = db.Column(db.Integer, db.ForeignKey("course.id"), nullable=False)
    uploader_id = db.Column(db.Integer, db.ForeignKey("user.id"), nullable=False)

    uploader = db.relationship("User", backref="materials")
    votes = db.relationship("Vote", backref="material", lazy=True, cascade="all, delete-orphan")

    def vote_count(self):
        return len(self.votes)

    def file_path(self):
        return os.path.join(current_app.config["UPLOAD_FOLDER"], self.filename)


class Vote(db.Model):
    user_id = db.Column(db.Integer, db.ForeignKey("user.id"), primary_key=True)
    material_id = db.Column(db.Integer, db.ForeignKey("material.id"), primary_key=True)
    created_at = db.Column(db.DateTime, default=datetime.now)
    # user_id + material_id together are the primary key, so one vote per student per material


class Report(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    material_id = db.Column(db.Integer, db.ForeignKey("material.id"), nullable=True)
    reporter_id = db.Column(db.Integer, db.ForeignKey("user.id"), nullable=False)
    reason = db.Column(db.String(200), nullable=False)
    status = db.Column(db.Enum(ReportStatus), nullable=False, default=ReportStatus.OPEN)
    created_at = db.Column(db.DateTime, default=datetime.now)

    material = db.relationship("Material", backref="reports")

    def dismiss(self):
        self.status = ReportStatus.DISMISSED

    def resolve(self):
        self.status = ReportStatus.RESOLVED
