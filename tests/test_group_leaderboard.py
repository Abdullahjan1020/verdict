from copy import deepcopy

import pytest
from bson import ObjectId
from flask import Flask
from flask_jwt_extended import JWTManager, create_access_token

from routes.groups import groups


class FakeCursor:
    def __init__(self, documents):
        self.documents = documents

    def sort(self, fields):
        for field, direction in reversed(fields):
            self.documents.sort(
                key=lambda document: document.get(field),
                reverse=direction < 0,
            )
        return self

    def __iter__(self):
        return iter(self.documents)


class FakeUsers:
    def __init__(self, documents):
        self.documents = documents
        self.last_query = None
        self.last_projection = None

    def find_one(self, query):
        for document in self.documents:
            if all(document.get(field) == value for field, value in query.items()):
                return dict(document)
        return None

    def find(self, query, projection):
        self.last_query = query
        self.last_projection = projection
        member_ids = query["_id"]["$in"]
        rows = []
        for document in self.documents:
            if document["_id"] not in member_ids:
                continue
            rows.append(
                {
                    field: document[field]
                    for field, include in projection.items()
                    if include and field in document
                }
            )
        return FakeCursor(rows)


class FakeGroups:
    def __init__(self):
        self.documents = []

    def find_one(self, query):
        for document in self.documents:
            if all(
                value in document.get("members", [])
                if field == "members"
                else document.get(field) == value
                for field, value in query.items()
            ):
                return deepcopy(document)
        return None


class FakeDatabase:
    def __init__(self):
        definitions = [
            ("member", "student", 30),
            ("bobby", "student", 20),
            ("charlie", "student", 20),
            ("delta", "student", 10),
            ("zero", "student", 0),
            ("outsider", "student", 999),
            ("instructor", "instructor", 25),
            ("admin", "admin", 35),
        ]
        self.users = FakeUsers(
            [
                {
                    "_id": ObjectId(),
                    "username": username,
                    "role": role,
                    "score": score,
                    "email": username + "@example.test",
                    "password_hash": "private",
                }
                for username, role, score in definitions
            ]
        )
        self.groups = FakeGroups()

    def __getitem__(self, name):
        return getattr(self, name)


@pytest.fixture
def client(monkeypatch):
    database = FakeDatabase()
    monkeypatch.setattr("routes.groups.get_db", lambda: database)
    monkeypatch.setattr("routes.groups.get_groups", lambda: database["groups"])

    app = Flask(__name__)
    app.config.update(
        JWT_SECRET_KEY="test-secret-for-jwt-signature-32",
        TESTING=True,
    )
    JWTManager(app)
    app.register_blueprint(groups)
    tokens = {}
    with app.app_context():
        for document in database.users.documents:
            tokens[document["username"]] = create_access_token(
                identity=document["username"]
            )

    test_client = app.test_client()
    test_client.database = database
    test_client.auth = {
        username: {"Authorization": "Bearer " + token}
        for username, token in tokens.items()
    }
    return test_client


def _user_id(client, username):
    return client.database["users"].find_one({"username": username})["_id"]


def _add_group(client, member_names):
    group = {
        "_id": ObjectId(),
        "name": "Algorithms",
        "members": [_user_id(client, username) for username in member_names],
    }
    client.database["groups"].documents.append(group)
    return group


def _leaderboard(client, group, username="member"):
    return client.get(
        "/api/groups/" + str(group["_id"]) + "/leaderboard",
        headers=client.auth[username],
    )


def _all_keys(value):
    if isinstance(value, dict):
        keys = set(value)
        for child in value.values():
            keys.update(_all_keys(child))
        return keys
    if isinstance(value, list):
        keys = set()
        for child in value:
            keys.update(_all_keys(child))
        return keys
    return set()


def test_group_leaderboard_requires_login(client):
    group = _add_group(client, ["member"])
    response = client.get("/api/groups/" + str(group["_id"]) + "/leaderboard")
    assert response.status_code == 401


def test_group_leaderboard_hides_groups_from_nonmembers_and_bad_ids(client):
    group = _add_group(client, ["member"])

    nonmember = _leaderboard(client, group, "outsider")
    malformed = client.get(
        "/api/groups/not-an-object-id/leaderboard",
        headers=client.auth["member"],
    )

    assert nonmember.status_code == 404
    assert malformed.status_code == 404
    assert set(nonmember.get_json()) == {"error"}
    assert set(malformed.get_json()) == {"error"}


def test_group_leaderboard_returns_group_identity(client):
    group = _add_group(client, ["member"])

    response = _leaderboard(client, group)

    assert response.status_code == 200
    assert response.get_json()["group"] == {
        "id": str(group["_id"]),
        "name": "Algorithms",
    }


def test_group_leaderboard_uses_competition_ranks_for_ties(client):
    group = _add_group(client, ["member", "bobby", "charlie", "delta"])

    response = _leaderboard(client, group)

    assert [entry["score"] for entry in response.get_json()["entries"]] == [
        30,
        20,
        20,
        10,
    ]
    assert [entry["rank"] for entry in response.get_json()["entries"]] == [1, 2, 2, 4]


def test_group_leaderboard_includes_zero_score_at_bottom(client):
    group = _add_group(client, ["member", "bobby", "charlie", "delta", "zero"])

    response = _leaderboard(client, group)
    zero_entry = next(
        entry for entry in response.get_json()["entries"] if entry["username"] == "zero"
    )

    assert zero_entry["score"] == 0
    assert zero_entry["rank"] == 5


def test_group_leaderboard_sorts_ties_by_username(client):
    group = _add_group(client, ["charlie", "bobby"])

    response = _leaderboard(client, group, "bobby")

    entries = response.get_json()["entries"]
    assert [entry["username"] for entry in entries] == ["bobby", "charlie"]
    assert [entry["rank"] for entry in entries] == [1, 1]


def test_group_leaderboard_marks_current_user_and_my_rank(client):
    group = _add_group(client, ["member", "bobby", "charlie"])

    response = _leaderboard(client, group)
    result = response.get_json()
    mine = [entry for entry in result["entries"] if entry["is_me"]]

    assert len(mine) == 1
    assert result["my_rank"] == mine[0]["rank"] == 1


def test_group_leaderboard_excludes_private_fields(client):
    group = _add_group(client, ["member", "bobby"])

    response = _leaderboard(client, group)

    assert _all_keys(response.get_json()).isdisjoint(
        {"email", "password_hash", "_id", "role", "members"}
    )
    assert client.database.users.last_projection == {
        "_id": 0,
        "username": 1,
        "score": 1,
    }


def test_group_leaderboard_excludes_nonmember_with_higher_score(client):
    group = _add_group(client, ["member", "bobby"])

    response = _leaderboard(client, group)

    usernames = [entry["username"] for entry in response.get_json()["entries"]]
    assert "outsider" not in usernames


@pytest.mark.parametrize("role_name", ["instructor", "admin"])
def test_group_leaderboard_includes_instructor_and_admin_members(client, role_name):
    group = _add_group(client, ["member", role_name])

    response = _leaderboard(client, group)
    entries = response.get_json()["entries"]
    expected_order = ["admin", "member"] if role_name == "admin" else ["member", "instructor"]

    assert response.status_code == 200
    assert [entry["username"] for entry in entries] == expected_order
    assert [entry["rank"] for entry in entries] == [1, 2]


def test_group_leaderboard_skips_deleted_member_documents(client):
    group = _add_group(client, ["member"])
    group["members"].append(ObjectId())

    response = _leaderboard(client, group)

    assert [entry["username"] for entry in response.get_json()["entries"]] == ["member"]
