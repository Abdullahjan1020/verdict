from flask import jsonify
from flask_jwt_extended import get_jwt_identity
from services.gamification import LEVEL_RULES, normalize_difficulty


def get_user_or_401(database):
    user = database["users"].find_one({"username": get_jwt_identity()})
    if user is None:
        return None, (jsonify(error="Account not found."), 401)
    return user, None


def required_level_for_problem(problem):
    difficulty = normalize_difficulty(problem["difficulty"])
    return LEVEL_RULES[difficulty]["required_level"]


def locked_problem_response(problem):
    required_level = required_level_for_problem(problem)
    return jsonify(error="Locked: reach Level " + str(required_level) + "."), 403
