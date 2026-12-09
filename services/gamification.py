from datetime import timezone

from pymongo import ReturnDocument
from pymongo.errors import DuplicateKeyError


# Keep every scoring and progression threshold in this one rules table.
LEVEL_RULES = {
    "easy": {
        "points": 10,
        "required_level": 1,
        "clean_max_attempts": 2,
        "clean_max_minutes": 15,
        "gold_clean": 3,
        "bronze_total": 6,
        "unlocks_level": 2,
    },
    "medium": {
        "points": 20,
        "required_level": 2,
        "clean_max_attempts": 3,
        "clean_max_minutes": 30,
        "gold_clean": 5,
        "bronze_total": 10,
        "unlocks_level": 3,
    },
    "hard": {
        "points": 40,
        "required_level": 3,
        "clean_max_attempts": 4,
        "clean_max_minutes": 60,
        "gold_clean": 3,
        "bronze_total": 5,
        "unlocks_level": None,
    },
}

DIFFICULTIES = ("easy", "medium", "hard")


def default_gamification_fields():
    # Build nested values on every call so users never share mutable defaults.
    stats = {}
    medals = {}
    for difficulty in DIFFICULTIES:
        stats[difficulty] = {"solved": 0, "clean": 0}
        medals[difficulty] = None

    return {
        "score": 0,
        "level": 1,
        "stats": stats,
        "medals": medals,
        "streak_current": 0,
        "streak_best": 0,
        "last_active_date": None,
    }


def normalize_difficulty(value):
    if not isinstance(value, str):
        raise ValueError("Unknown difficulty.")

    difficulty = value.strip().lower()
    if difficulty not in DIFFICULTIES:
        raise ValueError("Unknown difficulty.")
    return difficulty


def can_access_difficulty(user, difficulty):
    # Staff roles bypass the student level gate.
    if user.get("role") in ("instructor", "admin"):
        return True

    difficulty = normalize_difficulty(difficulty)
    return user.get("level", 1) >= LEVEL_RULES[difficulty]["required_level"]


def _utc_datetime(value):
    # MongoDB's default naive datetime values represent UTC.
    if value.tzinfo is None:
        return value.replace(tzinfo=timezone.utc)
    return value.astimezone(timezone.utc)


def check_level_up_and_medal(db, user_id, difficulty):
    difficulty = normalize_difficulty(difficulty)
    rules = LEVEL_RULES[difficulty]

    # Read the counters after scoring has incremented them.
    user = db["users"].find_one({"_id": user_id})
    if user is None:
        return {"medal": None, "level_unlocked": None}

    stats = user.get("stats", {}).get(difficulty, {})
    solved = stats.get("solved", 0)
    clean = stats.get("clean", 0)
    gold_reached = clean >= rules["gold_clean"]
    bronze_reached = solved >= rules["bronze_total"]

    medal = None
    medal_to_award = None
    if gold_reached:
        medal_to_award = "gold"
    elif bronze_reached:
        medal_to_award = "bronze"

    if medal_to_award is not None:
        # The filter makes medals one-time awards, with no later upgrades.
        update = db["users"].update_one(
            {"_id": user_id, "medals." + difficulty: None},
            {"$set": {"medals." + difficulty: medal_to_award}},
        )
        if update.modified_count == 1:
            medal = medal_to_award

    level_unlocked = None
    unlocks_level = rules["unlocks_level"]
    if (
        (gold_reached or bronze_reached)
        and unlocks_level is not None
    ):
        # Only raise a lower level; never lower a user's existing level.
        update = db["users"].update_one(
            {"_id": user_id, "level": {"$lt": unlocks_level}},
            {"$set": {"level": unlocks_level}},
        )
        if update.modified_count == 1:
            level_unlocked = unlocks_level

    return {"medal": medal, "level_unlocked": level_unlocked}


def record_submit_result(db, submission, verdict_data):
    no_rewards = {
        "first_accepted": False,
        "clean": False,
        "points": 0,
        "medal": None,
        "level_unlocked": None,
    }

    # Claim once so stale-job recovery cannot apply this submission twice.
    claim = db["submissions"].update_one(
        {
            "_id": submission["_id"],
            "progress_applied": {"$ne": True},
        },
        {"$set": {"progress_applied": True}},
    )
    if claim.modified_count == 0:
        return no_rewards

    user = db["users"].find_one({"_id": submission["user_id"]})
    if user is None or user.get("role") in ("instructor", "admin"):
        return no_rewards
    if verdict_data.get("verdict") == "Internal Error":
        return no_rewards

    problem = db["problems"].find_one({"_id": submission["problem_id"]})
    if problem is None:
        raise ValueError("Problem not found for submit result.")
    difficulty = normalize_difficulty(problem["difficulty"])
    rules = LEVEL_RULES[difficulty]
    progress_key = {
        "user_id": submission["user_id"],
        "problem_id": submission["problem_id"],
    }

    try:
        db["progress"].update_one(
            dict(progress_key, first_solved_at=None),
            {
                "$inc": {"attempts": 1},
                "$setOnInsert": {
                    "difficulty": difficulty,
                    "started_at": submission["created_at"],
                    "first_solved_at": None,
                    "time_taken_sec": None,
                    "clean": False,
                },
            },
            upsert=True,
        )
    except DuplicateKeyError:
        # A unique progress row with a solved date means this problem is solved.
        return no_rewards

    if verdict_data.get("verdict") != "Accepted":
        return no_rewards

    solved_at = _utc_datetime(submission["created_at"])
    progress = db["progress"].find_one_and_update(
        dict(progress_key, first_solved_at=None),
        {"$set": {"first_solved_at": solved_at}},
        return_document=ReturnDocument.AFTER,
    )
    if progress is None:
        return no_rewards

    started_at = _utc_datetime(progress["started_at"])
    time_taken_sec = max(0, int((solved_at - started_at).total_seconds()))
    clean = (
        progress["attempts"] <= rules["clean_max_attempts"]
        and time_taken_sec <= rules["clean_max_minutes"] * 60
    )
    db["progress"].update_one(
        {"_id": progress["_id"]},
        {"$set": {"time_taken_sec": time_taken_sec, "clean": clean}},
    )

    points = rules["points"]
    db["users"].update_one(
        {"_id": user["_id"]},
        {
            "$inc": {
                "score": points,
                "stats." + difficulty + ".solved": 1,
                "stats." + difficulty + ".clean": 1 if clean else 0,
            }
        },
    )
    rewards = check_level_up_and_medal(db, user["_id"], difficulty)
    result = {
        "first_accepted": True,
        "clean": clean,
        "points": points,
        "medal": rewards["medal"],
        "level_unlocked": rewards["level_unlocked"],
    }
    db["submissions"].update_one(
        {"_id": submission["_id"]},
        {
            "$set": {
                "rewards": {
                    "points": points,
                    "clean": clean,
                    "medal": rewards["medal"],
                    "level_unlocked": rewards["level_unlocked"],
                }
            }
        },
    )
    return result
