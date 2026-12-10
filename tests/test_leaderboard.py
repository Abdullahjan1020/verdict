import importlib

import pytest
from flask import Flask
from flask_jwt_extended import JWTManager, create_access_token

from routes.leaderboard import leaderboard
from routes.pages import pages
from services.leaderboard import rank_entries


class FakeCursor:
    def __init__(self, documents):
        self.documents = list(documents)

    def sort(self, fields):
        for field, direction in reversed(fields):
            self.documents.sort(
                key=lambda document: document.get(field),
                reverse=direction < 0,
            )
        return self

    def skip(self, count):
        self.documents = self.documents[count:]
        return self

    def limit(self, count):
        self.documents = self.documents[:count]
        return self

    def __iter__(self):
        return iter(self.documents)


class FakeUsers:
    def __init__(self, documents):
        self.documents = documents
        self.projections = []

    def _matches(self, document, query):
        for field, expected in query.items():
            actual = document.get(field)
            if isinstance(expected, dict) and "$gt" in expected:
                if actual is None or actual <= expected["$gt"]:
                    return False
            elif actual != expected:
                return False
        return True

    def find_one(self, query):
        for document in self.documents:
            if self._matches(document, query):
                return dict(document)
        return None

    def find(self, query, projection):
        self.projections.append(dict(projection))
        matching = []
        for document in self.documents:
            if self._matches(document, query):
                matching.append(
                    {
                        field: document[field]
                        for field, include in projection.items()
                        if include and field in document
                    }
                )
        return FakeCursor(matching)

    def count_documents(self, query):
        return sum(
            1 for document in self.documents if self._matches(document, query)
        )


class FakeDatabase:
    def __init__(self):
        self.users = FakeUsers(
            [
                {
                    "_id": "u-me",
                    "username": "alpha",
                    "role": "student",
                    "score": 100,
                    "level": 2,
                    "email": "private@example.com",
                    "password_hash": "private-hash",
                },
                {
                    "_id": "u-bob",
                    "username": "bob",
                    "role": "student",
                    "score": 200,
                    "level": 3,
                },
                {
                    "_id": "u-charlie",
                    "username": "charlie",
                    "role": "student",
                    "score": 200,
                    "level": 1,
                },
                {
                    "_id": "u-delta",
                    "username": "delta",
                    "role": "student",
                    "score": 50,
                    "level": 1,
                },
                {
                    "_id": "u-zero",
                    "username": "zero",
                    "role": "student",
                    "score": 0,
                    "level": 1,
                },
                {
                    "_id": "u-admin",
                    "username": "admin",
                    "role": "admin",
                    "score": 999,
                    "level": 3,
                },
                {
                    "_id": "u-teacher",
                    "username": "teacher",
                    "role": "instructor",
                    "score": 500,
                    "level": 3,
                },
            ]
        )

    def __getitem__(self, name):
        if name != "users":
            raise KeyError(name)
        return self.users


@pytest.fixture
def client(monkeypatch):
    database = FakeDatabase()
    monkeypatch.setattr("routes.leaderboard.get_db", lambda: database)

    app = Flask(
        __name__,
        template_folder="../templates",
        static_folder="../static",
    )
    app.config.update(
        JWT_SECRET_KEY="test-secret-for-jwt-signature-32",
        TESTING=True,
    )
    JWTManager(app)
    app.register_blueprint(leaderboard)
    app.register_blueprint(pages)
    with app.app_context():
        token = create_access_token(identity="alpha")

    test_client = app.test_client()
    test_client.auth_headers = {"Authorization": "Bearer " + token}
    test_client.database = database
    return test_client


@pytest.mark.parametrize(
    ("query", "error"),
    [
        ("page=0", "Page"),
        ("page=1.5", "Page"),
        ("page=nope", "Page"),
        ("limit=0", "Limit"),
        ("limit=51", "Limit"),
        ("limit=2.5", "Limit"),
        ("limit=nope", "Limit"),
    ],
)
def test_invalid_pagination_returns_json_400(client, query, error):
    response = client.get(
        "/api/leaderboard?" + query,
        headers=client.auth_headers,
    )

    assert response.status_code == 400
    assert error in response.get_json()["error"]


def test_leaderboard_requires_login(client):
    response = client.get("/api/leaderboard")

    assert response.status_code == 401


def test_leaderboard_page_requires_login_and_renders(client):
    logged_out = client.get("/leaderboard")
    response = client.get("/leaderboard", headers=client.auth_headers)

    assert logged_out.status_code == 302
    assert logged_out.location == "/login?next=/leaderboard"
    assert response.status_code == 200
    assert "data-leaderboard" in response.get_data(as_text=True)


def test_default_leaderboard_orders_students_and_uses_competition_ranks(client):
    response = client.get("/api/leaderboard", headers=client.auth_headers)

    assert response.status_code == 200
    result = response.get_json()
    assert result == {
        "entries": [
            {"rank": 1, "username": "bob", "score": 200, "level": 3},
            {"rank": 1, "username": "charlie", "score": 200, "level": 1},
            {"rank": 3, "username": "alpha", "score": 100, "level": 2},
            {"rank": 4, "username": "delta", "score": 50, "level": 1},
        ],
        "page": 1,
        "limit": 20,
        "has_more": False,
        "me": {"rank": 3, "username": "alpha", "score": 100, "level": 2},
    }
    assert "email" not in response.get_data(as_text=True)
    assert "password_hash" not in response.get_data(as_text=True)
    assert client.database.users.projections == [
        {"_id": 0, "username": 1, "score": 1, "level": 1}
    ]


def test_leaderboard_paginates_and_keeps_absolute_competition_rank(client):
    first = client.get(
        "/api/leaderboard?limit=2",
        headers=client.auth_headers,
    ).get_json()
    second = client.get(
        "/api/leaderboard?page=2&limit=2",
        headers=client.auth_headers,
    ).get_json()

    assert [row["rank"] for row in first["entries"]] == [1, 1]
    assert first["has_more"] is True
    assert [row["rank"] for row in second["entries"]] == [3, 4]
    assert second["has_more"] is False


def test_me_has_null_rank_for_non_student_or_zero_score(client):
    with client.application.app_context():
        token = create_access_token(identity="zero")
    response = client.get(
        "/api/leaderboard",
        headers={"Authorization": "Bearer " + token},
    )

    assert response.status_code == 200
    assert response.get_json()["me"] == {
        "rank": None,
        "username": "zero",
        "score": 0,
        "level": 1,
    }

    with client.application.app_context():
        token = create_access_token(identity="teacher")
    instructor_response = client.get(
        "/api/leaderboard",
        headers={"Authorization": "Bearer " + token},
    )
    assert instructor_response.status_code == 200
    assert instructor_response.get_json()["me"]["rank"] is None


def test_rank_entries_assigns_gapped_tie_ranks():
    rows = [
        {"username": "bob", "score": 200, "level": 3},
        {"username": "charlie", "score": 200, "level": 1},
        {"username": "delta", "score": 50, "level": 1},
    ]

    entries = rank_entries(rows, skip=2, first_rank=3)

    assert [entry["rank"] for entry in entries] == [3, 3, 5]


def test_app_factory_registers_global_leaderboard(monkeypatch):
    import config
    import db

    monkeypatch.setattr(config.Config, "MONGO_URI", "mongodb://localhost/test", raising=False)
    monkeypatch.setattr(config.Config, "MONGO_DB_NAME", "verdict_test", raising=False)
    monkeypatch.setattr(config.Config, "JWT_SECRET_KEY", "test-secret", raising=False)
    monkeypatch.setattr(config.Config, "TESTING", True, raising=False)
    monkeypatch.setattr(db, "init_app", lambda app: None)

    app_module = importlib.import_module("app")
    monkeypatch.setattr(app_module, "init_db", lambda app: None)
    application = app_module.create_app()

    assert any(
        rule.rule == "/api/leaderboard"
        for rule in application.url_map.iter_rules()
    )
