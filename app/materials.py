"""materials Blueprint - the student pages (D3 class diagram 3)."""
import os

from flask import (Blueprint, abort, current_app, flash, redirect, render_template,
                   request, send_from_directory, url_for)
from flask_login import current_user, login_required
from sqlalchemy.orm import joinedload, selectinload

from . import db
from .models import Course, Material, MaterialType, Report, Vote
from .services import (ServiceError, courses_in_order, delete_material, report_material,
                       search_courses, search_materials, toggle_vote)
from .storage import FileStorage

materials_bp = Blueprint("materials", __name__)


def get_storage():
    return FileStorage(current_app.config["UPLOAD_FOLDER"])


def get_material_or_404(material_id):
    material = db.session.get(Material, material_id)
    if material is None:
        abort(404, description="Material not found")
    return material


@materials_bp.route("/")
def index():
    courses = courses_in_order()  # FR-6: alphabetical
    return render_template("index.html", courses=courses)


@materials_bp.route("/courses/<code>")
def course_page(code):
    course = Course.query.filter_by(code=code).first()
    if course is None:
        abort(404, description="Course not found")

    # BUG-05 fix: load votes and uploaders in one go, not one query per material
    materials = (Material.query.filter_by(course_id=course.id)
                 .options(selectinload(Material.votes), joinedload(Material.uploader)).all())
    chosen_type = request.args.get("type", "ALL")  # FR-9 filter
    if chosen_type in MaterialType.__members__:
        materials = [m for m in materials if m.type.name == chosen_type]

    sort = request.args.get("sort", "newest")  # FR-19 sort
    if sort == "votes":
        materials.sort(key=lambda m: m.vote_count(), reverse=True)
    else:
        materials.sort(key=lambda m: m.created_at, reverse=True)

    voted = set()
    reported = set()
    if current_user.is_authenticated:
        voted = {v.material_id for v in Vote.query.filter_by(user_id=current_user.id)}
        reported = {r.material_id for r in Report.query.filter_by(reporter_id=current_user.id)}
    return render_template("course.html", course=course, materials=materials,
                           chosen_type=chosen_type, sort=sort, voted=voted, reported=reported)


@materials_bp.route("/upload", methods=["GET", "POST"])
@login_required
def upload():
    courses = courses_in_order()
    if request.method == "GET":
        return render_template("upload.html", courses=courses,
                               chosen_course=request.args.get("course"))

    title = request.form.get("title", "").strip()
    course = Course.query.filter_by(code=request.form.get("course")).first()
    type_name = request.form.get("type", "")
    file = request.files.get("file")

    error = None
    if not title:
        error = "Title is required"
    elif course is None:
        error = "Please choose a course"
    elif type_name not in MaterialType.__members__:
        error = "Please choose a type"
    else:
        error = get_storage().check(file)  # file type and size (FR-10, FR-11)

    if error:
        return render_template("upload.html", courses=courses, error=error,
                               chosen_course=request.form.get("course"), form=request.form), 400

    filename = get_storage().save(file)  # file first, then the record (D3 sequence diagram 2)
    material = Material(title=title, type=MaterialType[type_name], filename=filename,
                        course_id=course.id, uploader_id=current_user.id)
    db.session.add(material)
    db.session.commit()
    flash("Your material was uploaded.")
    return redirect(url_for("materials.course_page", code=course.code))


@materials_bp.route("/materials/<int:material_id>/file")
def open_file(material_id):
    material = get_material_or_404(material_id)
    if not os.path.exists(material.file_path()):
        abort(404, description="This file is no longer available")
    return send_from_directory(current_app.config["UPLOAD_FOLDER"], material.filename)


@materials_bp.route("/search")
def search():
    q = request.args.get("q", "")
    return render_template("search.html", q=q, courses=search_courses(q),
                           materials=search_materials(q))


@materials_bp.route("/materials/<int:material_id>/vote", methods=["POST"])
@login_required
def upvote(material_id):
    material = get_material_or_404(material_id)
    toggle_vote(current_user, material)
    return redirect(url_for("materials.course_page", code=material.course.code))


@materials_bp.route("/materials/<int:material_id>/report", methods=["POST"])
@login_required
def report(material_id):
    material = get_material_or_404(material_id)
    try:
        report_material(current_user, material, request.form.get("reason"))
    except ServiceError as e:
        return render_template("error.html", message=str(e)), 400
    flash("Thank you, an admin will review it.")
    return redirect(url_for("materials.course_page", code=material.course.code))


@materials_bp.route("/materials/<int:material_id>/delete", methods=["POST"])
@login_required
def delete_own(material_id):
    material = get_material_or_404(material_id)
    if material.uploader_id != current_user.id:
        abort(403)
    code = material.course.code
    delete_material(material, get_storage())
    flash("Your material was deleted.")
    return redirect(url_for("materials.course_page", code=code))
