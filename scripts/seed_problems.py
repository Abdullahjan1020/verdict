from datetime import datetime, timezone
import os
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from config import Config
from db import create_mongo_client
from services.gamification import default_gamification_fields
from werkzeug.security import generate_password_hash


PROBLEMS = [
    {
        "slug": "sum-two-numbers",
        "title": "Sum of Two Numbers",
        "difficulty": "easy",
        "tags": ["Math", "Implementation"],
        "statement": "Read two integers and print their sum.",
        "input_format": "One line containing two space-separated integers a and b.",
        "output_format": "Print one integer: a + b.",
        "constraints": "-10^9 <= a, b <= 10^9",
        "time_limit_sec": 2,
        "testcases": [
            {"input": "2 3\n", "expected_output": "5\n", "is_sample": True},
            {"input": "-7 4\n", "expected_output": "-3\n", "is_sample": False},
            {"input": "0 0\n", "expected_output": "0\n", "is_sample": False},
        ],
    },
    {
        "slug": "count-vowels",
        "title": "Count Vowels",
        "difficulty": "easy",
        "tags": ["Strings"],
        "statement": "Given a line of text, count its English vowels (a, e, i, o, u), ignoring letter case.",
        "input_format": "One line of text.",
        "output_format": "Print the number of vowels in the line.",
        "constraints": "The line contains at most 1000 visible ASCII characters.",
        "time_limit_sec": 2,
        "testcases": [
            {"input": "Verdict\n", "expected_output": "2\n", "is_sample": True},
            {"input": "AEIOU\n", "expected_output": "5\n", "is_sample": False},
            {"input": "rhythm\n", "expected_output": "0\n", "is_sample": False},
        ],
    },
    {
        "slug": "valid-parentheses",
        "title": "Valid Parentheses",
        "difficulty": "medium",
        "tags": ["Strings", "Stack"],
        "statement": "Given a string containing only (), [], and {}, determine whether every opening bracket is closed by the correct type in the correct order.",
        "input_format": "One line containing a bracket string.",
        "output_format": "Print YES if the brackets are balanced; otherwise print NO.",
        "constraints": "1 <= string length <= 100000",
        "time_limit_sec": 3,
        "testcases": [
            {"input": "([]{})\n", "expected_output": "YES\n", "is_sample": True},
            {"input": "([)]\n", "expected_output": "NO\n", "is_sample": False},
            {"input": "((\n", "expected_output": "NO\n", "is_sample": False},
        ],
    },
    {
        "slug": "binary-search",
        "title": "Binary Search",
        "difficulty": "medium",
        "tags": ["Arrays", "Searching"],
        "statement": "Given a sorted array of distinct integers and a target, print the target's zero-based index or -1 if it is absent.",
        "input_format": "The first line contains n. The second line contains n sorted integers. The third line contains target.",
        "output_format": "Print one integer: the target index, or -1.",
        "constraints": "1 <= n <= 200000; array values and target are in [-10^9, 10^9].",
        "time_limit_sec": 3,
        "testcases": [
            {"input": "5\n1 3 5 7 9\n7\n", "expected_output": "3\n", "is_sample": True},
            {"input": "4\n2 4 6 8\n5\n", "expected_output": "-1\n", "is_sample": False},
            {"input": "1\n-3\n-3\n", "expected_output": "0\n", "is_sample": False},
        ],
    },
    {
        "slug": "longest-unique-substring",
        "title": "Longest Unique Substring",
        "difficulty": "hard",
        "tags": ["Strings", "Sliding Window"],
        "statement": "Find the length of the longest contiguous substring that contains no repeated character.",
        "input_format": "One line containing a string.",
        "output_format": "Print one integer: the maximum substring length.",
        "constraints": "1 <= string length <= 200000; characters are visible ASCII.",
        "time_limit_sec": 5,
        "testcases": [
            {"input": "abcabcbb\n", "expected_output": "3\n", "is_sample": True},
            {"input": "bbbbb\n", "expected_output": "1\n", "is_sample": False},
            {"input": "pwwkew\n", "expected_output": "3\n", "is_sample": False},
        ],
    },
    {
        "slug": "minimum-coins",
        "title": "Minimum Coins",
        "difficulty": "hard",
        "tags": ["Dynamic Programming"],
        "statement": "Given coin denominations and a target amount, find the minimum number of coins needed to make that amount. Each denomination can be used any number of times.",
        "input_format": "The first line contains n and amount. The second line contains n positive coin denominations.",
        "output_format": "Print the minimum number of coins, or -1 if the amount cannot be made.",
        "constraints": "1 <= n <= 100; 1 <= amount <= 10000; 1 <= denomination <= 10000.",
        "time_limit_sec": 5,
        "testcases": [
            {"input": "3 11\n1 5 7\n", "expected_output": "3\n", "is_sample": True},
            {"input": "2 3\n2 4\n", "expected_output": "-1\n", "is_sample": False},
            {"input": "1 8\n2\n", "expected_output": "4\n", "is_sample": False},
        ],
    },
]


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
    print("Seeded 6 problems and their test cases.")


if __name__ == "__main__":
    main()
