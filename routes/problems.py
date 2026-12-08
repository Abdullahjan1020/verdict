import re

from db import get_db
from flask import Blueprint, jsonify, request
from flask_jwt_extended import jwt_required


problems = Blueprint("problems", __name__, url_prefix="/api/problems")
DIFFICULTIES = ("easy", "medium", "hard")
DEFAULT_PAGE_SIZE = 10
MAX_PAGE_SIZE = 50


def _integer_query_value(name, default, minimum, maximum=None):
    raw_value = request.args.get(name)
    if raw_value is None:
        return default
    try:
        value = int(raw_value)
    except ValueError:
        return None
    if value < minimum or (maximum is not None and value > maximum):
        return None
    return value


def _problem_summary(problem):
    return {
        "slug": problem["slug"],
        "title": problem["title"],
        "difficulty": problem["difficulty"],
        "tags": problem["tags"],
    }


def get_problem_detail(slug):
    database = get_db()
    problem = database["problems"].find_one({"slug": slug}, {"created_at": 0})
    if problem is None:
        return None

    problem.pop("created_at", None)
    problem["testcases"] = []
    testcases = database["testcases"].find(
        {"problem_id": problem["_id"], "is_sample": True},
        {"_id": 0, "input": 1, "expected_output": 1, "is_sample": 1},
    )
    for testcase in testcases:
        problem["testcases"].append(testcase)
    problem.pop("_id", None)
    return problem


@problems.get("")
@jwt_required()
def list_problems():
    query = {}
    difficulty = request.args.get("difficulty", "").strip().lower()
    tag = request.args.get("tag", "").strip()
    search = request.args.get("q", "").strip()
    page = _integer_query_value("page", 1, 1)
    limit = _integer_query_value("limit", DEFAULT_PAGE_SIZE, 1, MAX_PAGE_SIZE)

    if difficulty:
        if difficulty not in DIFFICULTIES:
            return jsonify(error="Difficulty must be easy, medium, or hard."), 400
        query["difficulty"] = difficulty
    if tag:
        query["tags"] = tag
    if search:
        query["title"] = {"$regex": re.escape(search), "$options": "i"}
    if page is None or limit is None:
        return jsonify(error="Page must be positive and limit must be between 1 and 50."), 400

    collection = get_db()["problems"]
    total = collection.count_documents(query)
    cursor = (
        collection.find(query, {"_id": 0, "slug": 1, "title": 1, "difficulty": 1, "tags": 1})
        .sort("title", 1)
        .skip((page - 1) * limit)
        .limit(limit)
    )
    results = []
    for problem in cursor:
        results.append(_problem_summary(problem))
    return jsonify(
        problems=results,
        page=page,
        limit=limit,
        has_more=page * limit < total,
    )


@problems.get("/<slug>")
@jwt_required()
def problem_detail(slug):
    problem = get_problem_detail(slug)
    if problem is None:
        return jsonify(error="Problem not found."), 404
    return jsonify(problem=problem)
