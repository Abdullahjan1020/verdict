import logging

from flask import current_app
from pymongo import MongoClient
from pymongo.errors import PyMongoError

logger = logging.getLogger(__name__)


def create_mongo_client(uri):
    return MongoClient(uri)


def init_app(app):
    client = create_mongo_client(app.config["MONGO_URI"])
    app.extensions["mongo_client"] = client
    try:
        users = client[app.config["MONGO_DB_NAME"]]["users"]
        users.create_index("username", unique=True, name="unique_users_username")
        users.create_index("email", unique=True, name="unique_users_email")
        # Supports ordering the global leaderboard by score.
        users.create_index([("score", -1)], name="users_score_desc")

        # TODO (owner writes these)
        problems = client[app.config["MONGO_DB_NAME"]]["problems"]
        # Speeds up problem lookup by slug.
        problems.create_index("slug", unique=True, name="unique_problems_slug")
        # Speeds up difficulty-filtered tag searches.
        problems.create_index(
            [("difficulty", 1), ("tags", 1)],
            name="problems_difficulty_tags",
        )
        testcases = client[app.config["MONGO_DB_NAME"]]["testcases"]
        # Speeds up fetching test cases for a problem.
        testcases.create_index("problem_id", name="testcases_problem_id")
        submissions = client[app.config["MONGO_DB_NAME"]]["submissions"]
        # Supports the per-user cooldown lookup.
        submissions.create_index(
            [("user_id", 1), ("created_at", -1)],
            name="submissions_user_created_at",
        )
        # Supports worker claims ordered by creation time.
        submissions.create_index(
            [("status", 1), ("created_at", 1)],
            name="submissions_status_created_at",
        )
        # Run-only submissions expire; submit documents are excluded by the partial filter.
        submissions.create_index(
            "created_at",
            expireAfterSeconds=86400,
            partialFilterExpression={"mode": "run"},
            name="submissions_run_ttl",
        )
        groups = client[app.config["MONGO_DB_NAME"]]["groups"]
        groups.create_index("invite_code", unique=True, name="unique_groups_invite_code")
        # Supports membership lookups; MongoDB treats this array index as multikey.
        groups.create_index("members", name="groups_members")
    except PyMongoError:
        # Atlas may be temporarily offline during deploy; the next startup retries indexes.
        logger.warning("Could not create MongoDB indexes; continuing startup.")


def get_db():
    client = current_app.extensions["mongo_client"]
    return client[current_app.config["MONGO_DB_NAME"]]


def get_groups():
    return get_db()["groups"]
