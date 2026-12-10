from copy import deepcopy
from datetime import datetime, timezone

from flask import Flask
from flask_jwt_extended import JWTManager, create_access_token
from werkzeug.security import check_password_hash

from routes.auth import auth
from routes.pages import pages
from scripts.seed_problems import seed_demo_account
from services.gamification import (
    LEVEL_RULES,
    build_profile_summary,
    default_gamification_fields,
    pk_date_string,
)


class FakeUsers:
    def __init__(self, documents=None):
        self.documents = list(documents or [])

    def find_one(self, query, projection=None):
        for document in self.documents:
            if all(document.get(field) == value for field, value in query.items()):
                return dict(document)
        return None

    def update_one(self, query, update, upsert=False):
        for document in self.documents:
            if all(document.get(field) == value for field, value in query.items()):
                document.update(deepcopy(update.get("$set", {})))
                return
        if upsert:
            document = dict(query)
            document.update(deepcopy(update.get("$setOnInsert", {})))
            document.update(deepcopy(update.get("$set", {})))
            self.documents.append(document)


class FakeDatabase:
    def __init__(self, user=None):
        self.users = FakeUsers([user] if user else [])

    def __getitem__(self, name):
        if name != "users":
            raise KeyError(name)
        return self.users


def make_user():
    user = default_gamification_fields()
    user.update(
        {
            "_id": "user-1",
            "username": "student",
            "role": "student",
            "email": "private@example.com",
            "password_hash": "private-hash",
            "level": 2,
            "score": 120,
            "streak_current": 4,
            "streak_best": 7,
            "last_active_date": pk_date_string(datetime.now(timezone.utc)),
        }
    )
    user["stats"]["easy"] = {"solved": 5, "clean": 2}
    user["stats"]["medium"] = {"solved": 3, "clean": 1}
    user["medals"]["easy"] = "bronze"
    return user


def test_profile_summary_uses_rules_and_omits_private_fields():
    user = make_user()

    summary = build_profile_summary(user)

    assert set(summary) == {
        "username",
        "score",
        "level",
        "streak",
        "streak_best",
        "role",
        "tracks",
    }
    assert summary["streak"] == 4
    assert summary["streak_best"] == 7
    assert [track["difficulty"] for track in summary["tracks"]] == [
        "easy",
        "medium",
        "hard",
    ]
    for track in summary["tracks"]:
        rules = LEVEL_RULES[track["difficulty"]]
        assert track["gold_clean"] == rules["gold_clean"]
        assert track["bronze_total"] == rules["bronze_total"]
        assert track["points"] == rules["points"]
        assert track["unlocked"] is (
            user["level"] >= rules["required_level"]
        )
    assert "email" not in repr(summary)
    assert "password_hash" not in repr(summary)


def test_me_api_uses_fresh_user_and_returns_profile_shape(monkeypatch):
    database = FakeDatabase(make_user())
    monkeypatch.setattr("routes.auth.get_db", lambda: database)
    app = Flask(__name__)
    app.config.update(
        JWT_SECRET_KEY="test-secret-for-jwt-signature-32",
        TESTING=True,
    )
    JWTManager(app)
    app.register_blueprint(auth)
    with app.app_context():
        token = create_access_token(identity="student")

    response = app.test_client().get(
        "/api/me",
        headers={"Authorization": "Bearer " + token},
    )

    assert response.status_code == 200
    body = response.get_json()
    assert body["username"] == "student"
    assert body["score"] == 120
    assert body["level"] == 2
    assert body["streak_best"] == 7
    assert "email" not in body
    assert "password_hash" not in body


def test_me_returns_401_when_fresh_user_lookup_fails(monkeypatch):
    monkeypatch.setattr("routes.auth.get_db", lambda: FakeDatabase())
    app = Flask(__name__)
    app.config.update(
        JWT_SECRET_KEY="test-secret-for-jwt-signature-32",
        TESTING=True,
    )
    JWTManager(app)
    app.register_blueprint(auth)
    with app.app_context():
        token = create_access_token(identity="missing")

    response = app.test_client().get(
        "/api/me",
        headers={"Authorization": "Bearer " + token},
    )

    assert response.status_code == 401
    assert response.get_json()["error"] == "Account not found."


def test_profile_page_requires_login_and_loads_profile_script():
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
    app.register_blueprint(pages)
    with app.app_context():
        token = create_access_token(identity="student")
    client = app.test_client()

    logged_out = client.get("/profile")
    response = client.get(
        "/profile",
        headers={"Authorization": "Bearer " + token},
    )

    assert logged_out.status_code == 302
    assert logged_out.location == "/login?next=/profile"
    assert response.status_code == 200
    assert "data-profile" in response.get_data(as_text=True)
    assert "/static/js/profile.js" in response.get_data(as_text=True)


def test_demo_seed_uses_defaults_and_preserves_existing_progress():
    database = FakeDatabase()

    assert seed_demo_account(database, "demo-password") is True
    demo = database.users.documents[0]
    assert demo["username"] == "demo"
    assert demo["role"] == "student"
    assert demo["level"] == 3
    assert check_password_hash(demo["password_hash"], "demo-password")
    assert demo["score"] == 0
    assert demo["stats"] == default_gamification_fields()["stats"]

    demo["score"] = 240
    demo["stats"]["easy"]["solved"] = 5
    assert seed_demo_account(database, "updated-demo-password") is True

    assert len(database.users.documents) == 1
    assert demo["score"] == 240
    assert demo["stats"]["easy"]["solved"] == 5
    assert check_password_hash(demo["password_hash"], "updated-demo-password")


def test_demo_seed_skips_without_password(capsys):
    database = FakeDatabase()

    assert seed_demo_account(database, None) is False
    assert database.users.documents == []
    assert "DEMO_PASSWORD is not set" in capsys.readouterr().out
