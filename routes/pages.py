from flask import Blueprint, jsonify, render_template
from flask_jwt_extended import get_jwt_identity, jwt_required


pages = Blueprint("pages", __name__)


@pages.get("/")
@jwt_required(optional=True)
def home():
    return render_template("base.html", current_user=get_jwt_identity())


@pages.get("/login")
@jwt_required(optional=True)
def login_page():
    return render_template("login.html", current_user=get_jwt_identity())


@pages.get("/register")
@jwt_required(optional=True)
def register_page():
    return render_template("register.html", current_user=get_jwt_identity())


@pages.get("/health")
def health():
    return jsonify(status="ok")
