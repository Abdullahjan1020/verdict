from copy import deepcopy
from datetime import datetime, timedelta, timezone

import pytest
from pymongo import ReturnDocument
from pymongo.errors import DuplicateKeyError

from services.gamification import (
    LEVEL_RULES,
    check_level_up_and_medal,
    default_gamification_fields,
    get_streak_for_display,
    next_streak,
    pk_date_string,
    record_submit_result,
    update_streak,
)
from services import gamification


class FakeUpdateResult:
    def __init__(self, modified_count):
        self.modified_count = modified_count


class FakeCollection:
    def __init__(self, documents=None, unique_progress=False):
        self.documents = list(documents or [])
        self.unique_progress = unique_progress
        self.next_id = 1

    def _matches(self, document, query):
        for field, expected in query.items():
            actual = self._get_field(document, field)
            if isinstance(expected, dict) and "$ne" in expected:
                if actual == expected["$ne"]:
                    return False
            elif isinstance(expected, dict) and "$lt" in expected:
                if actual is None or actual >= expected["$lt"]:
                    return False
            elif actual != expected:
                return False
        return True

    def _get_field(self, document, field):
        value = document
        for part in field.split("."):
            if not isinstance(value, dict):
                return None
            value = value.get(part)
        return value

    def _set_fields(self, document, fields):
        for field, value in fields.items():
            parts = field.split(".")
            target = document
            for part in parts[:-1]:
                if part not in target:
                    target[part] = {}
                target = target[part]
            target[parts[-1]] = deepcopy(value)

    def _increment_fields(self, document, fields):
        for field, amount in fields.items():
            parts = field.split(".")
            target = document
            for part in parts[:-1]:
                if part not in target:
                    target[part] = {}
                target = target[part]
            target[parts[-1]] = target.get(parts[-1], 0) + amount

    def find_one(self, query):
        for document in self.documents:
            if self._matches(document, query):
                return document
        return None

    def update_one(self, query, update, upsert=False):
        for document in self.documents:
            if self._matches(document, query):
                before = deepcopy(document)
                self._increment_fields(document, update.get("$inc", {}))
                self._set_fields(document, update.get("$set", {}))
                return FakeUpdateResult(int(document != before))

        if not upsert:
            return FakeUpdateResult(0)
        if self.unique_progress:
            for document in self.documents:
                if (
                    document.get("user_id") == query.get("user_id")
                    and document.get("problem_id") == query.get("problem_id")
                ):
                    raise DuplicateKeyError("unique progress row already exists")

        document = {}
        for field, value in query.items():
            if not isinstance(value, dict):
                document[field] = value
        self._set_fields(document, update.get("$setOnInsert", {}))
        self._increment_fields(document, update.get("$inc", {}))
        self._set_fields(document, update.get("$set", {}))
        document["_id"] = "progress-" + str(self.next_id)
        self.next_id += 1
        self.documents.append(document)
        return FakeUpdateResult(1)

    def find_one_and_update(self, query, update, return_document):
        for document in self.documents:
            if self._matches(document, query):
                self._set_fields(document, update.get("$set", {}))
                if return_document == ReturnDocument.AFTER:
                    return document
                return None
        return None


class FakeDatabase:
    def __init__(self, difficulty="easy", role="student"):
        user = default_gamification_fields()
        user.update({"_id": "user-1", "role": role})
        self.collections = {
            "submissions": FakeCollection([{"_id": "submission-1"}]),
            "users": FakeCollection([user]),
            "problems": FakeCollection(
                [{"_id": "problem-1", "difficulty": difficulty}]
            ),
            "progress": FakeCollection(unique_progress=True),
        }

    def __getitem__(self, name):
        return self.collections[name]


def make_submission(submission_id, created_at):
    return {
        "_id": submission_id,
        "user_id": "user-1",
        "problem_id": "problem-1",
        "created_at": created_at,
    }


def submit(db, submission_id, created_at, verdict):
    submission = make_submission(submission_id, created_at)
    db["submissions"].documents.append({"_id": submission_id})
    return record_submit_result(db, submission, {"verdict": verdict})


def test_wrong_answer_counts_attempt_but_does_not_score():
    db = FakeDatabase()
    submitted_at = datetime(2026, 12, 9, 8, tzinfo=timezone.utc)

    result = submit(db, "wrong", submitted_at, "Wrong Answer")

    progress = db["progress"].documents[0]
    assert result == {
        "first_accepted": False,
        "clean": False,
        "points": 0,
        "medal": None,
        "level_unlocked": None,
    }
    assert result["medal"] is None
    assert result["level_unlocked"] is None
    assert progress["attempts"] == 1
    assert progress["started_at"] == submitted_at
    assert db["users"].documents[0]["score"] == 0


def test_first_accepted_scores_once_even_if_recorded_again():
    db = FakeDatabase()
    submitted_at = datetime(2026, 12, 9, 8, tzinfo=timezone.utc)
    submission = make_submission("accepted", submitted_at)
    db["submissions"].documents.append({"_id": "accepted"})

    first = record_submit_result(db, submission, {"verdict": "Accepted"})
    replay = record_submit_result(db, submission, {"verdict": "Accepted"})

    assert first == {
        "first_accepted": True,
        "clean": True,
        "points": 10,
        "medal": None,
        "level_unlocked": None,
        "streak_current": 1,
    }
    assert replay == {
        "first_accepted": False,
        "clean": False,
        "points": 0,
        "medal": None,
        "level_unlocked": None,
    }
    assert db["progress"].documents[0]["attempts"] == 1
    assert db["progress"].documents[0]["time_taken_sec"] == 0
    assert db["users"].documents[0]["score"] == 10
    assert db["users"].documents[0]["stats"]["easy"] == {"solved": 1, "clean": 1}
    assert db["submissions"].documents[-1]["rewards"] == {
        "points": 10,
        "clean": True,
        "medal": None,
        "level_unlocked": None,
        "streak_current": 1,
    }


def test_failed_attempt_then_accepted_uses_attempt_count_and_submit_time():
    db = FakeDatabase()
    started_at = datetime(2026, 12, 9, 8, tzinfo=timezone.utc)
    accepted_at = started_at + timedelta(minutes=14)

    submit(db, "wrong", started_at, "Wrong Answer")
    result = submit(db, "accepted", accepted_at, "Accepted")

    progress = db["progress"].documents[0]
    assert result == {
        "first_accepted": True,
        "clean": True,
        "points": 10,
        "medal": None,
        "level_unlocked": None,
        "streak_current": 1,
    }
    assert progress["attempts"] == 2
    assert progress["first_solved_at"] == accepted_at
    assert progress["time_taken_sec"] == 14 * 60


@pytest.mark.parametrize(
    ("difficulty", "elapsed", "prior_attempts", "expected_clean", "points"),
    [
        ("easy", 15 * 60 + 1, 0, False, 10),
        ("medium", 30 * 60, 2, True, 20),
        ("medium", 0, 3, False, 20),
        ("hard", 60 * 60, 3, True, 40),
        ("hard", 0, 4, False, 40),
    ],
)
def test_clean_uses_difficulty_threshold_boundaries(
    difficulty,
    elapsed,
    prior_attempts,
    expected_clean,
    points,
):
    db = FakeDatabase(difficulty=difficulty)
    started_at = datetime(2026, 12, 9, 8, tzinfo=timezone.utc)
    db["progress"].documents.append(
        {
            "_id": "existing-progress",
            "user_id": "user-1",
            "problem_id": "problem-1",
            "difficulty": difficulty,
            "started_at": started_at,
            "attempts": prior_attempts,
            "first_solved_at": None,
            "time_taken_sec": None,
            "clean": False,
        }
    )

    result = submit(
        db,
        "accepted",
        started_at + timedelta(seconds=elapsed),
        "Accepted",
    )

    progress = db["progress"].documents[0]
    assert result == {
        "first_accepted": True,
        "clean": expected_clean,
        "points": points,
        "medal": None,
        "level_unlocked": None,
        "streak_current": 1,
    }
    assert progress["clean"] is expected_clean
    assert db["users"].documents[0]["score"] == points
    assert db["users"].documents[0]["stats"][difficulty] == {
        "solved": 1,
        "clean": 1 if expected_clean else 0,
    }


def test_naive_and_aware_datetimes_are_compared_as_utc_and_negative_time_is_zero():
    db = FakeDatabase()
    naive_start = datetime(2026, 12, 9, 8)
    submit(db, "wrong", naive_start, "Wrong Answer")

    result = submit(
        db,
        "accepted",
        datetime(2026, 12, 9, 7, 59, 59, tzinfo=timezone.utc),
        "Accepted",
    )

    assert result["clean"] is True
    assert db["progress"].documents[0]["time_taken_sec"] == 0
    assert db["progress"].documents[0]["first_solved_at"].tzinfo == timezone.utc


def test_internal_error_does_not_create_attempt_or_score():
    db = FakeDatabase()
    submitted_at = datetime(2026, 12, 9, 8, tzinfo=timezone.utc)

    result = submit(db, "internal", submitted_at, "Internal Error")

    assert result == {
        "first_accepted": False,
        "clean": False,
        "points": 0,
        "medal": None,
        "level_unlocked": None,
    }
    assert db["progress"].documents == []
    assert db["users"].documents[0]["score"] == 0
    assert db["submissions"].documents[-1]["progress_applied"] is True


@pytest.mark.parametrize("role", ["instructor", "admin"])
def test_staff_submit_does_not_create_progress_or_score(role):
    db = FakeDatabase(role=role)
    submitted_at = datetime(2026, 12, 9, 8, tzinfo=timezone.utc)

    result = submit(db, "accepted", submitted_at, "Accepted")

    assert result == {
        "first_accepted": False,
        "clean": False,
        "points": 0,
        "medal": None,
        "level_unlocked": None,
    }
    assert db["progress"].documents == []
    assert db["users"].documents[0]["score"] == 0


def test_solved_progress_unique_race_does_not_count_an_attempt():
    db = FakeDatabase()
    db["progress"].documents.append(
        {
            "_id": "solved-progress",
            "user_id": "user-1",
            "problem_id": "problem-1",
            "first_solved_at": datetime(2026, 12, 8, tzinfo=timezone.utc),
            "attempts": 2,
        }
    )

    result = submit(
        db,
        "later-attempt",
        datetime(2026, 12, 9, 8, tzinfo=timezone.utc),
        "Wrong Answer",
    )

    assert result == {
        "first_accepted": False,
        "clean": False,
        "points": 0,
        "medal": None,
        "level_unlocked": None,
    }
    assert db["progress"].documents[0]["attempts"] == 2
    assert db["users"].documents[0]["score"] == 0


@pytest.mark.parametrize(
    ("difficulty", "solved", "clean", "medal", "unlocked"),
    [
        ("easy", 6, 3, "gold", 2),
        ("medium", 10, 4, "bronze", 3),
        ("hard", 5, 3, "gold", None),
    ],
)
def test_gate_tracks_award_medal_and_unlock_from_rules(
    difficulty,
    solved,
    clean,
    medal,
    unlocked,
):
    db = FakeDatabase(difficulty=difficulty)
    user = db["users"].documents[0]
    user["stats"][difficulty] = {"solved": solved, "clean": clean}
    user["level"] = {"easy": 1, "medium": 2, "hard": 3}[difficulty]

    rewards = check_level_up_and_medal(db, user["_id"], difficulty)

    assert rewards == {"medal": medal, "level_unlocked": unlocked}
    assert user["medals"][difficulty] == medal
    assert user["level"] == (unlocked if unlocked is not None else 3)


def test_gold_threshold_wins_when_both_medal_tracks_are_met():
    db = FakeDatabase()
    user = db["users"].documents[0]
    user["stats"]["easy"] = {"solved": 6, "clean": 3}

    rewards = check_level_up_and_medal(db, user["_id"], "easy")

    assert rewards == {"medal": "gold", "level_unlocked": 2}
    assert user["medals"]["easy"] == "gold"


def test_existing_bronze_is_not_upgraded_but_level_can_still_unlock():
    db = FakeDatabase()
    user = db["users"].documents[0]
    user["medals"]["easy"] = "bronze"
    user["stats"]["easy"] = {"solved": 6, "clean": 3}

    rewards = check_level_up_and_medal(db, user["_id"], "easy")

    assert rewards == {"medal": None, "level_unlocked": 2}
    assert user["medals"]["easy"] == "bronze"
    assert user["level"] == 2


def test_level_update_never_lowers_existing_level():
    db = FakeDatabase()
    user = db["users"].documents[0]
    user["level"] = 3
    user["stats"]["easy"] = {"solved": 6, "clean": 3}

    rewards = check_level_up_and_medal(db, user["_id"], "easy")

    assert rewards == {"medal": "gold", "level_unlocked": None}
    assert user["level"] == 3


def test_gate_uses_post_increment_stats_and_persists_rewards():
    db = FakeDatabase()
    user = db["users"].documents[0]
    user["stats"]["easy"] = {"solved": 5, "clean": 2}
    submitted_at = datetime(2026, 12, 9, 8, tzinfo=timezone.utc)
    submission = make_submission("gate-submission", submitted_at)
    db["submissions"].documents.append({"_id": "gate-submission"})

    result = record_submit_result(db, submission, {"verdict": "Accepted"})

    assert user["stats"]["easy"] == {"solved": 6, "clean": 3}
    assert result == {
        "first_accepted": True,
        "clean": True,
        "points": 10,
        "medal": "gold",
        "level_unlocked": 2,
        "streak_current": 1,
    }
    assert db["submissions"].documents[-1]["rewards"] == {
        "points": 10,
        "clean": True,
        "medal": "gold",
        "level_unlocked": 2,
        "streak_current": 1,
    }


def test_monkeypatched_level_rule_changes_medal_and_unlock(monkeypatch):
    db = FakeDatabase()
    user = db["users"].documents[0]
    user["stats"]["easy"] = {"solved": 1, "clean": 1}
    monkeypatch.setitem(LEVEL_RULES["easy"], "gold_clean", 1)

    rewards = check_level_up_and_medal(db, user["_id"], "easy")

    assert rewards == {"medal": "gold", "level_unlocked": 2}


def test_non_first_accepted_does_not_run_level_check(monkeypatch):
    db = FakeDatabase()
    db["progress"].documents.append(
        {
            "_id": "solved-progress",
            "user_id": "user-1",
            "problem_id": "problem-1",
            "first_solved_at": datetime(2026, 12, 8, tzinfo=timezone.utc),
            "attempts": 1,
        }
    )
    calls = []
    monkeypatch.setattr(
        gamification,
        "check_level_up_and_medal",
        lambda *args: calls.append(args),
    )

    result = submit(
        db,
        "repeat-accepted",
        datetime(2026, 12, 9, 8, tzinfo=timezone.utc),
        "Accepted",
    )

    assert result["first_accepted"] is False
    assert result["streak_current"] == 1
    assert calls == []
    assert db["submissions"].documents[-1]["rewards"]["streak_current"] == 1


def test_pk_date_string_applies_pk_offset_to_naive_and_aware_datetimes():
    assert pk_date_string(datetime(2026, 12, 9, 20, 30)) == "2026-12-10"
    assert pk_date_string(
        datetime(2026, 12, 9, 1, tzinfo=timezone(timedelta(hours=5)))
    ) == "2026-12-09"


@pytest.mark.parametrize(
    ("last_active", "today", "current", "best", "expected"),
    [
        ("2026-12-09", "2026-12-09", 4, 6, (4, 6)),
        ("2026-12-08", "2026-12-09", 4, 4, (5, 5)),
        ("2026-12-07", "2026-12-09", 8, 8, (1, 8)),
        (None, "2026-12-09", 0, 0, (1, 1)),
    ],
)
def test_next_streak_dates(last_active, today, current, best, expected):
    assert next_streak(last_active, today, current, best) == expected


def test_update_streak_compare_and_set_increments_yesterday():
    db = FakeDatabase()
    user = db["users"].documents[0]
    user.update(
        {
            "last_active_date": "2026-12-08",
            "streak_current": 2,
            "streak_best": 4,
        }
    )

    streak = update_streak(
        db,
        user["_id"],
        datetime(2026, 12, 9, 8, tzinfo=timezone.utc),
    )

    assert streak == {"streak_current": 3, "streak_best": 4}
    assert user["last_active_date"] == "2026-12-09"


def test_update_streak_retries_once_after_compare_and_set_race(monkeypatch):
    db = FakeDatabase()
    users = db["users"]
    user = users.documents[0]
    user.update(
        {
            "last_active_date": "2026-12-08",
            "streak_current": 2,
            "streak_best": 2,
        }
    )
    original_update = users.update_one
    calls = []

    def race_then_update(query, update, upsert=False):
        calls.append(query)
        if len(calls) == 1:
            user.update(
                {
                    "last_active_date": "2026-12-09",
                    "streak_current": 5,
                    "streak_best": 5,
                }
            )
        return original_update(query, update, upsert)

    monkeypatch.setattr(users, "update_one", race_then_update)

    streak = update_streak(
        db,
        user["_id"],
        datetime(2026, 12, 9, 8, tzinfo=timezone.utc),
    )

    assert len(calls) == 2
    assert streak == {"streak_current": 5, "streak_best": 5}


def test_update_streak_gives_up_after_second_compare_and_set_conflict(monkeypatch):
    db = FakeDatabase()
    users = db["users"]
    user = users.documents[0]
    user.update({"last_active_date": "2026-12-08", "streak_current": 2})
    original_update = users.update_one
    calls = []

    def always_race(query, update, upsert=False):
        calls.append(query)
        user["last_active_date"] = "2026-12-" + str(8 - len(calls))
        return original_update(query, update, upsert)

    monkeypatch.setattr(users, "update_one", always_race)

    streak = update_streak(
        db,
        user["_id"],
        datetime(2026, 12, 9, 8, tzinfo=timezone.utc),
    )

    assert len(calls) == 2
    assert streak == {"streak_current": 2, "streak_best": 0}


@pytest.mark.parametrize(
    ("last_active", "expected"),
    [
        ("2026-12-10", 3),
        ("2026-12-09", 3),
        ("2026-12-08", 0),
        (None, 0),
    ],
)
def test_get_streak_for_display_does_not_show_stale_streak(last_active, expected):
    user = {"last_active_date": last_active, "streak_current": 3}
    now = datetime(2026, 12, 10, 8, tzinfo=timezone.utc)

    assert get_streak_for_display(user, now) == expected


def test_wrong_answer_and_staff_accepted_do_not_update_streak():
    db = FakeDatabase()
    submit(db, "wrong", datetime(2026, 12, 9, 8, tzinfo=timezone.utc), "Wrong Answer")
    assert db["users"].documents[0]["last_active_date"] is None

    staff_db = FakeDatabase(role="admin")
    submit(
        staff_db,
        "staff-accepted",
        datetime(2026, 12, 9, 8, tzinfo=timezone.utc),
        "Accepted",
    )
    assert staff_db["users"].documents[0]["last_active_date"] is None
