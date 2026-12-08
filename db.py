from flask import current_app
from pymongo import MongoClient


def create_mongo_client(uri):
    return MongoClient(uri)


def init_app(app):
    client = create_mongo_client(app.config["MONGO_URI"])
    app.extensions["mongo_client"] = client
    users = client[app.config["MONGO_DB_NAME"]]["users"]
    users.create_index("username", unique=True, name="unique_users_username")
    users.create_index("email", unique=True, name="unique_users_email")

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


def get_db():
    client = current_app.extensions["mongo_client"]
    return client[current_app.config["MONGO_DB_NAME"]]
