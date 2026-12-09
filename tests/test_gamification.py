import pytest
from flask import Flask
from werkzeug.security import check_password_hash

from routes.auth import auth
from services.gamification import (
    DIFFICULTIES,
    LEVEL_RULES,
    can_access_difficulty,
    default_gamification_fields,
    normalize_difficulty,
)


class FakeUsers:
    def __init__(self):
        self.documents = []

    def insert_one(self, document):
        self.documents.append(dict(document))


class FakeDatabase:
    def __init__(self):
        self.users = FakeUsers()

    def __getitem__(self, collection):
        if collection != "users":
            raise KeyError(collection)
        return self.users


class FakeUpdateResult:
    def __init__(self, modified_count):
        self.modified_count = modified_count


class FakeBackfillUsers:
    def __init__(self, documents):
        self.documents = documents

    def update_many(self, query, update):
        field = next(iter(query))
        default = update["$set"][field]
        modified_count = 0
        for document in self.documents:
            if field not in document:
                document[field] = default
                modified_count += 1
        return FakeUpdateResult(modified_count)


class FakeBackfillDatabase:
    def __init__(self, documents):
        self.users = FakeBackfillUsers(documents)

    def __getitem__(self, collection):
        if collection != "users":
            raise KeyError(collection)
        return self.users


def test_level_rules_match_gamification_requirements():
    assert DIFFICULTIES == ("easy", "medium", "hard")
    assert LEVEL_RULES == {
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


def test_default_fields_are_complete_and_independent():
    first = default_gamification_fields()
    second = default_gamification_fields()

    assert first == {
        "score": 0,
        "level": 1,
        "stats": {
            difficulty: {"solved": 0, "clean": 0}
            for difficulty in DIFFICULTIES
        },
        "medals": {difficulty: None for difficulty in DIFFICULTIES},
        "streak_current": 0,
        "streak_best": 0,
        "last_active_date": None,
    }
    first["stats"]["easy"]["solved"] = 1
    first["medals"]["easy"] = "gold"
    assert second["stats"]["easy"]["solved"] == 0
    assert second["medals"]["easy"] is None


@pytest.mark.parametrize(
    ("value", "expected"),
    [("easy", "easy"), ("Easy", "easy"), (" MEDIUM ", "medium"), ("Hard", "hard")],
)
def test_normalize_difficulty_accepts_seed_and_mixed_casing(value, expected):
    assert normalize_difficulty(value) == expected


@pytest.mark.parametrize("value", ["", "expert", None, 1])
def test_normalize_difficulty_rejects_unknown_values(value):
    with pytest.raises(ValueError):
        normalize_difficulty(value)


@pytest.mark.parametrize(
    ("user", "difficulty", "expected"),
    [
        ({"role": "student"}, "easy", True),
        ({"role": "student"}, "medium", False),
        ({"role": "student", "level": 2}, "Medium", True),
        ({"role": "student", "level": 2}, "hard", False),
        ({"role": "student", "level": 3}, "hard", True),
        ({"role": "instructor"}, "hard", True),
        ({"role": "admin"}, "hard", True),
    ],
)
def test_access_uses_level_and_bypasses_staff_roles(user, difficulty, expected):
    assert can_access_difficulty(user, difficulty) is expected


def test_registration_includes_fresh_gamification_defaults(monkeypatch):
    database = FakeDatabase()
    monkeypatch.setattr("routes.auth.get_db", lambda: database)
    app = Flask(__name__)
    app.register_blueprint(auth)

    response = app.test_client().post(
        "/api/auth/register",
        json={
            "username": "student_1",
            "email": "STUDENT@example.com",
            "password": "password123",
        },
    )

    assert response.status_code == 201
    stored = database.users.documents[0]
    assert stored["email"] == "student@example.com"
    assert stored["role"] == "student"
    assert check_password_hash(stored["password_hash"], "password123")
    for field, default in default_gamification_fields().items():
        assert stored[field] == default


def test_backfill_only_adds_missing_fields_and_is_idempotent(capsys):
    from scripts.backfill_users import backfill_users

    existing = {"username": "existing", "score": 40}
    database = FakeBackfillDatabase([existing])

    backfill_users(database)
    first_output = capsys.readouterr().out
    backfill_users(database)
    second_output = capsys.readouterr().out

    assert existing["score"] == 40
    assert existing["level"] == 1
    assert existing["stats"]["easy"] == {"solved": 0, "clean": 0}
    assert "score: 0 users updated" in first_output
    assert "level: 1 users updated" in first_output
    assert "level: 0 users updated" in second_output
