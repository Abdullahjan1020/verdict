from datetime import datetime, timezone
from math import ceil

from bson import ObjectId
from bson.errors import InvalidId
from db import get_db
from flask import Blueprint, jsonify, request
from flask_jwt_extended import get_jwt_identity, jwt_required
from services.judge_runner import LANGUAGES


judge = Blueprint("judge", __name__, url_prefix="/api")
COOLDOWN_SEC = 5
SUBMISSION_NOT_FOUND = "Submission not found."


def can_access_problem(user, problem):
    # Day 4: return False when problem level > user level (instructor/admin bypass) -> route returns 403
    return True


def create_submission(user, problem, mode, code, language):
    submissions = get_db()["submissions"]
    now = datetime.now(timezone.utc)
    latest = submissions.find_one(
        {"user_id": user["_id"]},
        sort=[("created_at", -1)],
    )
    if latest is not None:
        created_at = latest["created_at"]
        if created_at.tzinfo is None:
            created_at = created_at.replace(tzinfo=timezone.utc)
        remaining = COOLDOWN_SEC - (now - created_at).total_seconds()
        if remaining > 0:
            return jsonify(
                error="Please wait before creating another submission.",
                retry_after=ceil(remaining),
            ), 429

    submission = {
        "user_id": user["_id"],
        "problem_id": problem["_id"],
        "problem_slug": problem["slug"],
        "language": language,
        "code": code,
        "mode": mode,
        "status": "pending",
        "verdict": None,
        "passed": None,
        "total": None,
        "created_at": now,
    }
    inserted = submissions.insert_one(submission)
    # The background worker executes queued submissions after this response.
    return jsonify(
        submission_id=str(inserted.inserted_id),
        status="pending",
    ), 202


def _create_submission_response(slug, mode):
    database = get_db()
    problem = database["problems"].find_one({"slug": slug})
    if problem is None:
        return jsonify(error="Problem not found."), 404

    username = get_jwt_identity()
    user = database["users"].find_one({"username": username})
    if user is None:
        return jsonify(error="Account not found."), 401
    if not can_access_problem(user, problem):
        return jsonify(error="You cannot access this problem."), 403

    body = request.get_json(silent=True) if request.is_json else None
    if not isinstance(body, dict):
        return jsonify(error="A JSON object is required."), 400

    code = body.get("code")
    if not isinstance(code, str) or not code.strip():
        return jsonify(error="Code must be a non-empty string."), 400
    if len(code) > 20000:
        return jsonify(error="Code must be at most 20000 characters."), 400

    language = body.get("language", "python")
    if not isinstance(language, str) or language not in LANGUAGES:
        return jsonify(error="Unsupported language."), 400

    return create_submission(user, problem, mode, code, language)


@judge.post("/problems/<slug>/run")
@jwt_required()
def run_problem(slug):
    return _create_submission_response(slug, "run")


@judge.post("/problems/<slug>/submit")
@jwt_required()
def submit_problem(slug):
    return _create_submission_response(slug, "submit")


@judge.get("/submissions/<submission_id>")
@jwt_required()
def submission_status(submission_id):
    try:
        object_id = ObjectId(submission_id)
    except InvalidId:
        return jsonify(error=SUBMISSION_NOT_FOUND), 404

    database = get_db()
    username = get_jwt_identity()
    user = database["users"].find_one({"username": username})
    if user is None:
        return jsonify(error=SUBMISSION_NOT_FOUND), 404

    submission = database["submissions"].find_one({"_id": object_id})
    if submission is None or submission.get("user_id") != user["_id"]:
        return jsonify(error=SUBMISSION_NOT_FOUND), 404

    result = {
        "id": str(submission["_id"]),
        "status": submission.get("status"),
        "mode": submission.get("mode"),
        "verdict": submission.get("verdict"),
        "passed": submission.get("passed"),
        "total": submission.get("total"),
        "time_ms": submission.get("time_ms"),
    }
    if submission.get("mode") == "run":
        result["failed_index"] = submission.get("failed_index")
    return jsonify(result)
