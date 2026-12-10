from datetime import datetime, timedelta, timezone

import pytest
from bson import ObjectId
from flask import Flask
from flask_jwt_extended import JWTManager, create_access_token

from routes.judge import COOLDOWN_SEC, judge


class FakeCursor:
    def __init__(self, documents):
        self.documents = list(documents)

    def sort(self, field, direction):
        self.documents.sort(
            key=lambda document: document.get(field),
            reverse=direction < 0,
        )
        return self

    def limit(self, count):
        self.documents = self.documents[:count]
        return self

    def __iter__(self):
        return iter(self.documents)


class FakeInsertResult:
    def __init__(self, inserted_id):
        self.inserted_id = inserted_id


class FakeCollection:
    def __init__(self, documents=None):
        self.documents = list(documents or [])
        self.next_id = 1

    def find_one(self, query, projection=None, sort=None):
        matching = []
        for document in self.documents:
            matched = True
            for field, expected in query.items():
                if document.get(field) != expected:
                    matched = False
                    break
            if matched:
                matching.append(document)
        if sort:
            for field, direction in reversed(sort):
                matching.sort(
                    key=lambda document: document.get(field),
                    reverse=direction < 0,
                )
        if not matching:
            return None
        return dict(matching[0])

    def insert_one(self, document):
        stored = dict(document)
        stored["_id"] = "submission-" + str(self.next_id)
        self.next_id += 1
        self.documents.append(stored)
        return FakeInsertResult(stored["_id"])


class FakeDatabase:
    def __init__(self):
        self.collections = {
            "users": FakeCollection([{"_id": "user-1", "username": "student"}]),
            "problems": FakeCollection(
                [
                    {
                        "_id": "problem-1",
                        "slug": "array-search",
                        "difficulty": "easy",
                    }
                ]
            ),
            "testcases": FakeCollection(
                [{"input": "hidden-input", "expected_output": "hidden-output"}]
            ),
            "submissions": FakeCollection(),
        }

    def __getitem__(self, name):
        return self.collections[name]


@pytest.fixture
def client(monkeypatch):
    database = FakeDatabase()
    monkeypatch.setattr("routes.judge.get_db", lambda: database)

    app = Flask(__name__)
    app.config.update(
        JWT_SECRET_KEY="test-secret-for-jwt-signature-32",
        TESTING=True,
    )
    JWTManager(app)
    app.register_blueprint(judge)
    with app.app_context():
        token = create_access_token(identity="student")

    test_client = app.test_client()
    test_client.auth_headers = {"Authorization": "Bearer " + token}
    test_client.database = database
    return test_client


def add_submission(client, mode="submit", status="pending", user_id="user-1"):
    submission_id = ObjectId()
    submission = {
        "_id": submission_id,
        "user_id": user_id,
        "problem_id": "problem-1",
        "problem_slug": "array-search",
        "code": "private-user-code",
        "mode": mode,
        "status": status,
        "verdict": None,
        "passed": None,
        "total": None,
        "created_at": datetime.now(timezone.utc),
        "started_at": datetime.now(timezone.utc),
    }
    if status == "done":
        submission.update(
            {
                "verdict": "Accepted",
                "passed": 2,
                "total": 2,
                "time_ms": 12,
                "failed_index": None,
                "finished_at": datetime.now(timezone.utc),
            }
        )
    client.database["submissions"].documents.append(submission)
    return submission_id


@pytest.mark.parametrize(
    ("endpoint", "mode"),
    [
        ("run", "run"),
        ("submit", "submit"),
    ],
)
def test_run_and_submit_create_pending_submissions(client, endpoint, mode):
    response = client.post(
        "/api/problems/array-search/" + endpoint,
        json={"code": "print('safe')"},
        headers=client.auth_headers,
    )

    assert response.status_code == 202
    result = response.get_json()
    assert result["status"] == "pending"
    stored = client.database["submissions"].documents[0]
    assert stored["mode"] == mode
    assert stored["status"] == "pending"
    assert stored["code"] == "print('safe')"
    assert stored["language"] == "python"
    assert stored["verdict"] is None
    assert stored["passed"] is None
    assert stored["total"] is None


def test_judge_routes_require_login(client):
    response = client.post(
        "/api/problems/array-search/run",
        json={"code": "print('safe')"},
    )

    assert response.status_code == 401


def test_unknown_problem_returns_404(client):
    response = client.post(
        "/api/problems/missing/submit",
        json={"code": "print('safe')"},
        headers=client.auth_headers,
    )

    assert response.status_code == 404


@pytest.mark.parametrize(
    "body",
    [
        {"code": ""},
        {"code": 5},
        {"code": "x" * 20001},
    ],
)
def test_invalid_code_returns_400(client, body):
    response = client.post(
        "/api/problems/array-search/submit",
        json=body,
        headers=client.auth_headers,
    )

    assert response.status_code == 400
    assert response.get_json()["error"]


def test_unknown_language_returns_400(client):
    response = client.post(
        "/api/problems/array-search/run",
        json={"code": "print('safe')", "language": "ruby"},
        headers=client.auth_headers,
    )

    assert response.status_code == 400


def test_cooldown_expires_without_waiting(client):
    url = "/api/problems/array-search/submit"
    first = client.post(
        url,
        json={"code": "print('safe')"},
        headers=client.auth_headers,
    )
    limited = client.post(
        "/api/problems/array-search/run",
        json={"code": "print('safe')"},
        headers=client.auth_headers,
    )

    assert first.status_code == 202
    assert limited.status_code == 429
    assert 1 <= limited.get_json()["retry_after"] <= COOLDOWN_SEC

    client.database["submissions"].documents[0]["created_at"] = (
        datetime.now(timezone.utc) - timedelta(seconds=COOLDOWN_SEC + 1)
    )
    after_cooldown = client.post(
        url,
        json={"code": "print('safe')"},
        headers=client.auth_headers,
    )

    assert after_cooldown.status_code == 202


def test_response_does_not_expose_code_or_testcase_data(client):
    response = client.post(
        "/api/problems/array-search/submit",
        json={"code": "private-user-code"},
        headers=client.auth_headers,
    )
    body = response.get_data(as_text=True)

    assert response.status_code == 202
    assert "code" not in response.get_json()
    assert "private-user-code" not in body
    assert "hidden-input" not in body
    assert "hidden-output" not in body
    assert "testcases" not in body


def test_level_lock_returns_403(client, monkeypatch):
    client.database["problems"].documents[0]["difficulty"] = "medium"
    monkeypatch.setattr("routes.judge.can_access_problem", lambda user, problem: False)
    response = client.post(
        "/api/problems/array-search/run",
        json={"code": "print('safe')"},
        headers=client.auth_headers,
    )

    assert response.status_code == 403
    assert response.get_json() == {"error": "Locked: reach Level 2."}
    assert client.database["submissions"].documents == []


def test_locked_submission_validates_before_problem_and_lock_checks(client):
    client.database["problems"].documents[0]["difficulty"] = "medium"
    response = client.post(
        "/api/problems/array-search/submit",
        json={"code": ""},
        headers=client.auth_headers,
    )

    assert response.status_code == 400
    assert client.database["submissions"].documents == []


def test_locked_problem_is_checked_before_submission_cooldown(client):
    client.database["problems"].documents[0]["difficulty"] = "medium"
    client.database["submissions"].documents.append(
        {
            "user_id": "user-1",
            "created_at": datetime.now(timezone.utc),
        }
    )

    response = client.post(
        "/api/problems/array-search/run",
        json={"code": "print('safe')"},
        headers=client.auth_headers,
    )

    assert response.status_code == 403
    assert response.get_json()["error"] == "Locked: reach Level 2."
    assert len(client.database["submissions"].documents) == 1


def test_submission_uses_the_current_database_level(client):
    client.database["problems"].documents[0]["difficulty"] = "medium"
    client.database["users"].documents[0]["level"] = 2

    response = client.post(
        "/api/problems/array-search/submit",
        json={"code": "print('safe')"},
        headers=client.auth_headers,
    )

    assert response.status_code == 202
    assert client.database["submissions"].documents[0]["user_id"] == "user-1"


@pytest.mark.parametrize("status", ["pending", "done"])
def test_owner_can_read_own_submission(client, status):
    submission_id = add_submission(client, status=status)

    response = client.get(
        "/api/submissions/" + str(submission_id),
        headers=client.auth_headers,
    )

    assert response.status_code == 200
    result = response.get_json()
    assert result["id"] == str(submission_id)
    assert result["status"] == status
    assert result["mode"] == "submit"
    if status == "pending":
        assert result["verdict"] is None
        assert result["passed"] is None
        assert result["total"] is None
        assert result["time_ms"] is None
    else:
        assert result["verdict"] == "Accepted"
        assert result["passed"] == 2
        assert result["total"] == 2
        assert result["time_ms"] == 12


def test_done_submit_poll_includes_only_reward_fields(client):
    submission_id = add_submission(client, mode="submit", status="done")
    submission = next(
        document
        for document in client.database["submissions"].documents
        if document["_id"] == submission_id
    )
    submission["rewards"] = {
        "points": 20,
        "clean": True,
        "medal": "gold",
        "level_unlocked": 3,
        "streak_current": 4,
        "private": "do not return",
    }
    original_submission = dict(submission)

    response = client.get(
        "/api/submissions/" + str(submission_id),
        headers=client.auth_headers,
    )

    assert response.status_code == 200
    assert response.get_json()["rewards"] == {
        "points": 20,
        "clean": True,
        "medal": "gold",
        "level_unlocked": 3,
        "streak_current": 4,
    }
    assert "private" not in response.get_data(as_text=True)
    assert "testcases" not in response.get_json()
    assert submission == original_submission


@pytest.mark.parametrize(
    ("mode", "status"),
    [("submit", "pending"), ("run", "done")],
)
def test_poll_omits_rewards_before_done_or_for_run(client, mode, status):
    submission_id = add_submission(client, mode=mode, status=status)
    submission = next(
        document
        for document in client.database["submissions"].documents
        if document["_id"] == submission_id
    )
    submission["rewards"] = {"points": 10}

    response = client.get(
        "/api/submissions/" + str(submission_id),
        headers=client.auth_headers,
    )

    assert response.status_code == 200
    assert "rewards" not in response.get_json()


def test_other_users_submission_returns_404(client):
    submission_id = add_submission(client, user_id="another-user")
    submission = client.database["submissions"].documents[-1]
    submission["status"] = "done"
    submission["rewards"] = {"points": 100}

    response = client.get(
        "/api/submissions/" + str(submission_id),
        headers=client.auth_headers,
    )

    assert response.status_code == 404
    assert response.get_json()["error"] == "Submission not found."
    assert "rewards" not in response.get_json()


def test_invalid_submission_id_returns_404(client):
    response = client.get(
        "/api/submissions/not-an-object-id",
        headers=client.auth_headers,
    )

    assert response.status_code == 404


def test_missing_submission_returns_404(client):
    response = client.get(
        "/api/submissions/" + str(ObjectId()),
        headers=client.auth_headers,
    )

    assert response.status_code == 404
    assert response.get_json()["error"] == "Submission not found."


def test_polling_requires_login(client):
    submission_id = add_submission(client)

    response = client.get("/api/submissions/" + str(submission_id))

    assert response.status_code == 401


def test_submit_poll_response_omits_failed_index(client):
    submission_id = add_submission(client, mode="submit", status="done")

    response = client.get(
        "/api/submissions/" + str(submission_id),
        headers=client.auth_headers,
    )

    assert response.status_code == 200
    assert "failed_index" not in response.get_json()
    assert set(response.get_json()) == {
        "id", "status", "mode", "verdict", "passed", "total", "time_ms"
    }


def test_run_poll_response_includes_failed_index(client):
    submission_id = add_submission(client, mode="run", status="done")

    response = client.get(
        "/api/submissions/" + str(submission_id),
        headers=client.auth_headers,
    )

    assert response.status_code == 200
    assert response.get_json()["failed_index"] is None
    assert set(response.get_json()) == {
        "id", "status", "mode", "verdict", "passed", "total", "time_ms",
        "failed_index",
    }


def test_poll_response_never_contains_code_or_internal_fields(client):
    submission_id = add_submission(client, status="done")

    response = client.get(
        "/api/submissions/" + str(submission_id),
        headers=client.auth_headers,
    )
    result = response.get_json()

    assert response.status_code == 200
    assert "code" not in result
    assert "private-user-code" not in response.get_data(as_text=True)
    assert "user_id" not in result
    assert "started_at" not in result
    assert "finished_at" not in result
