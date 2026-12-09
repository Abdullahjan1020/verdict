from datetime import datetime, timedelta, timezone

import pytest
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
                [{"_id": "problem-1", "slug": "array-search"}]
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
    monkeypatch.setattr("routes.judge.can_access_problem", lambda user, problem: False)
    response = client.post(
        "/api/problems/array-search/run",
        json={"code": "print('safe')"},
        headers=client.auth_headers,
    )

    assert response.status_code == 403
