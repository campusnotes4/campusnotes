"""admin Blueprint - reports, delete any material, add courses (D3 class diagram 3)."""
from functools import wraps

from flask import Blueprint, abort, flash, redirect, render_template, request, url_for
from flask_login import current_user, login_required

from . import db
from .materials import get_material_or_404, get_storage
from .models import Course, Report
from .services import ServiceError, _commit, delete_material, dismiss_report, open_reports

admin_bp = Blueprint("admin", __name__, url_prefix="/admin")


def admin_required(view):
    """Only users with the ADMIN role may open these pages (FR-25)."""
    @wraps(view)
    @login_required
    def wrapper(*args, **kwargs):
        if not current_user.is_admin():
            abort(403)
        return view(*args, **kwargs)
    return wrapper


@admin_bp.route("/reports")
@admin_required
def reports():
    # group open reports by material: reasons + report count (FR-21)
    grouped = {}
    for r in open_reports():
        grouped.setdefault(r.material, []).append(r)
    return render_template("reports.html", grouped=grouped)


@admin_bp.route("/materials/<int:material_id>/delete", methods=["POST"])
@admin_required
def delete_material_route(material_id):
    material = get_material_or_404(material_id)
    delete_material(material, get_storage())
    flash("The material was deleted.")
    return redirect(url_for("admin.reports"))


@admin_bp.route("/reports/<int:report_id>/dismiss", methods=["POST"])
@admin_required
def dismiss_report_route(report_id):
    report = db.session.get(Report, report_id)
    if report is None:
        abort(404, description="Report not found")
    dismiss_report(report)
    flash("The report was dismissed.")
    return redirect(url_for("admin.reports"))


@admin_bp.route("/courses/new", methods=["GET", "POST"])
@admin_required
def add_course():
    if request.method == "POST":
        code = request.form.get("code", "").strip().upper()
        name = request.form.get("name", "").strip()
        if not code or not name:
            return render_template("add_course.html", error="Code and name are required"), 400
        if Course.query.filter_by(code=code).first():
            return render_template("add_course.html", error="This course already exists"), 400
        db.session.add(Course(code=code, name=name))
        try:
            _commit()
        except ServiceError as e:
            return render_template("add_course.html", error=str(e)), 500
        flash("Course added.")
        return redirect(url_for("materials.index"))
    return render_template("add_course.html")
