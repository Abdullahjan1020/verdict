import re

from db import get_db
from flask import Blueprint, jsonify, request
from flask_jwt_extended import (
    create_access_token,
    get_jwt_identity,
    jwt_required,
    set_access_cookies,
    unset_jwt_cookies,
)
from pymongo.errors import DuplicateKeyError
from services.gamification import default_gamification_fields
from werkzeug.security import check_password_hash, generate_password_hash

auth = Blueprint("auth", __name__, url_prefix="/api")
USERNAME_PATTERN = re.compile(r"^[A-Za-z0-9_]{3,20}$")
EMAIL_PATTERN = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")


def _json_body():
    if not request.is_json:
        return None
    body = request.get_json(silent=True)
    if not isinstance(body, dict):
        return None
    return body


@auth.post("/auth/register")
def register():
    body = _json_body()
    if body is None:
        return jsonify(error="A JSON object is required."), 400

    username = body.get("username")
    email = body.get("email")
    password = body.get("password")
    if not isinstance(username, str) or not USERNAME_PATTERN.fullmatch(username):
        return jsonify(error="Username must be 3-20 letters, digits, or underscores."), 400
    if not isinstance(email, str) or not EMAIL_PATTERN.fullmatch(email.strip()):
        return jsonify(error="Enter a valid email address."), 400
    if not isinstance(password, str) or len(password) < 8:
        return jsonify(error="Password must be at least 8 characters."), 400

    user = default_gamification_fields()
    user.update({
        "username": username,
        "email": email.strip().lower(),
        "password_hash": generate_password_hash(password),
        "role": "student",
    })
    try:
        get_db()["users"].insert_one(user)
    except DuplicateKeyError:
        return jsonify(error="Username or email is already registered."), 409

    return jsonify(message="Account created. You can now log in."), 201


@auth.post("/auth/login")
def login():
    body = _json_body()
    if body is None:
        return jsonify(error="A JSON object is required."), 400

    identifier = body.get("identifier")
    password = body.get("password")
    if not isinstance(identifier, str) or not identifier.strip():
        return jsonify(error="Username or email is required."), 400
    if not isinstance(password, str) or not password:
        return jsonify(error="Password is required."), 400

    identifier = identifier.strip()
    user = get_db()["users"].find_one(
        {
            "$or": [
                {"username": identifier},
                {"email": identifier.lower()},
            ]
        }
    )
    if user is None or not check_password_hash(user["password_hash"], password):
        return jsonify(error="Invalid username/email or password."), 401

    response = jsonify(
        message="Logged in.",
        user={"username": user["username"], "role": user["role"]},
    )
    access_token = create_access_token(identity=user["username"])
    set_access_cookies(response, access_token)
    return response


@auth.post("/auth/logout")
@jwt_required()
def logout():
    response = jsonify(message="Logged out.")
    unset_jwt_cookies(response)
    return response


@auth.get("/me")
@jwt_required()
def me():
    username = get_jwt_identity()
    user = get_db()["users"].find_one(
        {"username": username},
        {"_id": 0, "username": 1, "email": 1, "role": 1},
    )
    if user is None:
        return jsonify(error="Account not found."), 401
    return jsonify(user=user)
