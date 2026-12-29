import secrets
from functools import wraps

from flask import Blueprint, abort, redirect, render_template, request, session, url_for
from werkzeug.security import check_password_hash, generate_password_hash

import db

auth = Blueprint("auth", __name__)


def csrf_token():
    if "csrf_token" not in session:
        session["csrf_token"] = secrets.token_hex(32)
    return session["csrf_token"]


auth.add_app_template_global(csrf_token)


def csrf_protect():
    if request.method == "POST":
        sent = request.headers.get("X-CSRFToken") or request.form.get("csrf_token", "")
        expected = session.get("csrf_token", "")
        if not expected or not secrets.compare_digest(sent.encode(), expected.encode()):
            abort(400, "Your session expired. Refresh the page and try again.")


def login_required(view):
    @wraps(view)
    def wrapped(*args, **kwargs):
        if "user_id" not in session:
            return redirect(url_for("auth.login"))
        return view(*args, **kwargs)

    return wrapped


def log_in(user_id):
    session.clear()
    session["user_id"] = user_id
    return redirect(url_for("home"))


@auth.route("/register", methods=["GET", "POST"])
def register():
    error = None
    if request.method == "POST":
        username = request.form.get("username", "").strip().lower()
        password = request.form.get("password", "")
        if not 3 <= len(username) <= 30 or len(password) < 8:
            error = "Use a username of 3 to 30 characters and a password of at least 8."
        else:
            user_id = db.create_user(username, generate_password_hash(password))
            if user_id:
                return log_in(user_id)
            error = "That username is taken."
    return render_template("auth.html", title="Create account", error=error, register=True)


@auth.route("/login", methods=["GET", "POST"])
def login():
    error = None
    if request.method == "POST":
        user = db.find_user(request.form.get("username", "").strip().lower())
        if user and check_password_hash(user[1], request.form.get("password", "")):
            return log_in(user[0])
        error = "Wrong username or password."
    return render_template("auth.html", title="Log in", error=error, register=False)


@auth.post("/logout")
def logout():
    session.clear()
    return redirect(url_for("auth.login"))
