from urllib.parse import urlparse
from flask import render_template, request, redirect, url_for, flash
from flask_login import login_user, logout_user, login_required, current_user
from . import auth_bp
from .service import register_user, authenticate_user
from app.exceptions import AppError


@auth_bp.route("/login", methods=["GET", "POST"])
def login():
    if current_user.is_authenticated:
        return redirect(url_for("main.landing"))

    error = None
    if request.method == "POST":
        email = request.form.get("email", "").strip()
        password = request.form.get("password", "")

        if not email or not password:
            error = "Please enter your email and password."
        else:
            try:
                user = authenticate_user(email, password)
                login_user(user)
                next_page = request.args.get("next", "")
                parsed = urlparse(next_page)
                if next_page and not parsed.scheme and not parsed.netloc:
                    return redirect(next_page)
                return redirect(url_for("main.landing"))
            except AppError as e:
                error = e.message

    return render_template("auth/login.html", error=error)


@auth_bp.route("/register", methods=["GET", "POST"])
def register():
    if current_user.is_authenticated:
        return redirect(url_for("main.landing"))

    error = None
    if request.method == "POST":
        email = request.form.get("email", "").strip()
        password = request.form.get("password", "")
        confirm = request.form.get("confirm_password", "")

        if not email or not password:
            error = "Please fill in all fields."
        elif len(password) < 8:
            error = "Password must be at least 8 characters."
        elif password != confirm:
            error = "Passwords do not match."
        else:
            try:
                user = register_user(email, password)
                login_user(user)
                flash("Welcome to Wanderly! Your account has been created.", "success")
                return redirect(url_for("main.landing"))
            except AppError as e:
                error = e.message

    return render_template("auth/register.html", error=error)


@auth_bp.route("/logout")
@login_required
def logout():
    logout_user()
    flash("You've been logged out.", "info")
    return redirect(url_for("main.landing"))
