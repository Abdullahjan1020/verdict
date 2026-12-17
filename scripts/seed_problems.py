from datetime import datetime, timezone
import os
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from config import Config
from db import create_mongo_client
from scripts.problem_data import PROBLEMS
from services.gamification import default_gamification_fields
from werkzeug.security import generate_password_hash


def seed_problems(database):
    problem_collection = database["problems"]
    testcase_collection = database["testcases"]
    now = datetime.now(timezone.utc)

    for definition in PROBLEMS:
        problem = {}
        for field in (
            "slug",
            "title",
            "difficulty",
            "tags",
            "statement",
            "input_format",
            "output_format",
            "constraints",
            "time_limit_sec",
        ):
            problem[field] = definition[field]

        problem_collection.update_one(
            {"slug": definition["slug"]},
            {
                "$set": problem,
                "$setOnInsert": {"created_at": now},
            },
            upsert=True,
        )
        stored_problem = problem_collection.find_one(
            {"slug": definition["slug"]},
            {"_id": 1},
        )
        testcase_collection.delete_many({"problem_id": stored_problem["_id"]})
        for testcase in definition["testcases"]:
            testcase_document = {
                "problem_id": stored_problem["_id"],
                "input": testcase["input"],
                "expected_output": testcase["expected_output"],
                "is_sample": testcase["is_sample"],
            }
            testcase_collection.insert_one(testcase_document)


def seed_demo_account(database, demo_password):
    if not demo_password:
        print("Skipping demo account: DEMO_PASSWORD is not set.")
        return False

    defaults = default_gamification_fields()
    defaults.pop("level")
    defaults["username"] = "demo"
    database["users"].update_one(
        {"username": "demo"},
        {
            "$set": {
                "role": "student",
                "level": 3,
                "password_hash": generate_password_hash(demo_password),
            },
            "$setOnInsert": defaults,
        },
        upsert=True,
    )
    print("Seeded demo account.")
    return True


def main():
    if not Config.MONGO_URI or not Config.MONGO_DB_NAME:
        raise RuntimeError("MONGO_URI and MONGO_DB_NAME must be set before seeding.")

    client = create_mongo_client(Config.MONGO_URI)
    try:
        database = client[Config.MONGO_DB_NAME]
        seed_problems(database)
        seed_demo_account(database, os.getenv("DEMO_PASSWORD"))
    finally:
        client.close()
    print("Seeded " + str(len(PROBLEMS)) + " problems and their test cases.")


if __name__ == "__main__":
    main()
