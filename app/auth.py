"""auth Blueprint - sign up, log in, log out (D3 class diagram 2)."""
from flask import Blueprint, flash, redirect, render_template, request, url_for
from flask_login import login_required, login_user, logout_user

from .services import ServiceError, authenticate, register_user

auth_bp = Blueprint("auth", __name__, url_prefix="/auth")


def is_our_page(path):
    """Only go to a page of our own site after log in: "//other.com" is another website."""
    return bool(path) and path.startswith("/") and not path.startswith(("//", "/\\"))


@auth_bp.route("/signup", methods=["GET", "POST"])
def signup():
    if request.method == "POST":
        try:
            user = register_user(request.form.get("username"), request.form.get("password"))
        except ServiceError as e:
            return render_template("signup.html", error=str(e)), 400
        login_user(user)
        flash("Welcome to CampusNotes!")
        return redirect(url_for("materials.index"))
    return render_template("signup.html")


@auth_bp.route("/login", methods=["GET", "POST"])
def login():
    if request.method == "POST":
        user = authenticate(request.form.get("username"), request.form.get("password"))
        if user is None:
            return render_template("login.html", error="Wrong username or password"), 401
        login_user(user)
        next_page = request.args.get("next")
        if is_our_page(next_page):
            return redirect(next_page)
        return redirect(url_for("materials.index"))
    return render_template("login.html")


@auth_bp.route("/logout")
@login_required
def logout():
    logout_user()
    return redirect(url_for("materials.index"))
