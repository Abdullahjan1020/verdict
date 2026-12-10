from db import get_db
from flask import Blueprint, jsonify, request
from flask_jwt_extended import jwt_required
from routes.helpers import get_user_or_401
from services.leaderboard import rank_entries


leaderboard = Blueprint("leaderboard", __name__, url_prefix="/api")
DEFAULT_PAGE_SIZE = 20
MAX_PAGE_SIZE = 50


def _integer_query_value(name, default):
    raw_value = request.args.get(name)
    if raw_value is None:
        return default
    try:
        return int(raw_value)
    except ValueError:
        return None


@leaderboard.get("/leaderboard")
@jwt_required()
def get_leaderboard():
    page = _integer_query_value("page", 1)
    limit = _integer_query_value("limit", DEFAULT_PAGE_SIZE)
    if page is None or page < 1:
        return jsonify(error="Page must be an integer greater than or equal to 1."), 400
    if limit is None or limit < 1 or limit > MAX_PAGE_SIZE:
        return jsonify(error="Limit must be an integer between 1 and 50."), 400

    database = get_db()
    user, error = get_user_or_401(database)
    if error is not None:
        return error

    users = database["users"]
    query = {"role": "student", "score": {"$gt": 0}}
    skip = (page - 1) * limit
    rows = list(
        users.find(
            query,
            {"_id": 0, "username": 1, "score": 1, "level": 1},
        )
        .sort([("score", -1), ("username", 1)])
        .skip(skip)
        .limit(limit + 1)
    )
    has_more = len(rows) > limit
    rows = rows[:limit]

    first_rank = 1
    if rows:
        first_rank = users.count_documents(
            {"role": "student", "score": {"$gt": rows[0]["score"]}}
        ) + 1

    entries = rank_entries(rows, skip, first_rank)

    score = user.get("score", 0)
    my_rank = None
    if user.get("role") == "student" and score > 0:
        my_rank = users.count_documents(
            {"role": "student", "score": {"$gt": score}}
        ) + 1
    me = {
        "rank": my_rank,
        "username": user["username"],
        "score": score,
        "level": user.get("level", 1),
    }

    return jsonify(
        entries=entries,
        page=page,
        limit=limit,
        has_more=has_more,
        me=me,
    )
