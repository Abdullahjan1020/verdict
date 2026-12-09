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
