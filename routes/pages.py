from functools import wraps

from flask import Blueprint, jsonify, redirect, render_template, request, url_for
from flask_jwt_extended import get_jwt_identity, jwt_required, verify_jwt_in_request
from flask_jwt_extended.exceptions import JWTExtendedException
from jwt.exceptions import PyJWTError

from routes.problems import get_problem_detail


pages = Blueprint("pages", __name__)


# Redirect browser pages to login when the JWT is missing or invalid.
def page_login_required(view):
    @wraps(view)
    def wrapped(*args, **kwargs):
        try:
            verify_jwt_in_request()
        except (JWTExtendedException, PyJWTError):
            return redirect(url_for("pages.login_page", next=request.path))
        return view(*args, **kwargs)

    return wrapped


@pages.get("/")
@jwt_required(optional=True)
def home():
    return render_template("base.html", current_user=get_jwt_identity())


@pages.get("/login")
def login_page():
    return render_template("login.html", current_user=None)


@pages.get("/register")
@jwt_required(optional=True)
def register_page():
    return render_template("register.html", current_user=get_jwt_identity())


@pages.get("/health")
def health():
    return jsonify(status="ok")


@pages.get("/problems")
@page_login_required
def problem_list_page():
    return render_template(
        "problems.html",
        current_user=get_jwt_identity(),
        active_nav="problems",
    )


@pages.get("/problems/<slug>")
@page_login_required
def problem_detail_page(slug):
    problem = get_problem_detail(slug)
    if problem is None:
        return "Problem not found.", 404
    return render_template(
        "problem_detail.html",
        current_user=get_jwt_identity(),
        active_nav="problems",
        problem=problem,
    )
