from copy import deepcopy
from datetime import datetime, timezone
from types import SimpleNamespace

import pytest
from bson import ObjectId
from flask import Flask
from flask_jwt_extended import JWTManager, create_access_token
from pymongo.errors import DuplicateKeyError

import db
from routes.groups import CODE_ALPHABET, CODE_LENGTH, groups


class FakeCollection:
    def __init__(self, documents=None):
        self.documents = list(documents or [])
        self.indexes = {}

    def _matches(self, document, query):
        for field, expected in query.items():
            if field.startswith("members."):
                index = int(field.split(".")[1])
                exists = len(document.get("members", [])) > index
                if expected == {"$exists": False} and exists:
                    return False
                continue
            actual = document.get(field)
            if isinstance(expected, dict):
                if "$ne" in expected:
                    if isinstance(actual, list):
                        if expected["$ne"] in actual:
                            return False
                    elif actual == expected["$ne"]:
                        return False
                elif "$exists" in expected:
                    if (actual is not None) != expected["$exists"]:
                        return False
            elif isinstance(actual, list):
                if expected not in actual:
                    return False
            elif actual != expected:
                return False
        return True

    def find_one(self, query, projection=None):
        for document in self.documents:
            if self._matches(document, query):
                return deepcopy(document)
        return None

    def find(self, query, projection=None):
        return [
            deepcopy(document)
            for document in self.documents
            if self._matches(document, query)
        ]

    def count_documents(self, query):
        return sum(1 for document in self.documents if self._matches(document, query))

    def insert_one(self, document):
        if any(
            stored.get("invite_code") == document.get("invite_code")
            for stored in self.documents
        ):
            raise DuplicateKeyError("duplicate invite code")
        self.documents.append(deepcopy(document))

    def update_one(self, query, update):
        for document in self.documents:
            if not self._matches(document, query):
                continue
            before = deepcopy(document)
            if "$push" in update:
                for field, value in update["$push"].items():
                    document.setdefault(field, []).append(value)
            if "$pull" in update:
                for field, value in update["$pull"].items():
                    document[field] = [
                        member for member in document.get(field, []) if member != value
                    ]
            changed = document != before
            return SimpleNamespace(matched_count=1, modified_count=int(changed))
        return SimpleNamespace(matched_count=0, modified_count=0)

    def delete_one(self, query):
        for index, document in enumerate(self.documents):
            if self._matches(document, query):
                self.documents.pop(index)
                return SimpleNamespace(deleted_count=1)
        return SimpleNamespace(deleted_count=0)

    def create_index(self, keys, **options):
        name = options.get("name", str(keys))
        self.indexes[name] = {"key": [(keys, 1)] if isinstance(keys, str) else keys}
        if options.get("unique"):
            self.indexes[name]["unique"] = True
        return name

    def index_information(self):
        return deepcopy(self.indexes)


class FakeDatabase:
    def __init__(self):
        self.users = FakeCollection()
        self.groups = FakeCollection()
        for username in ("owner", "member", "other", "outsider"):
            self.users.documents.append(
                {
                    "_id": ObjectId(),
                    "username": username,
                    "password_hash": "private-password-hash",
                }
            )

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
        JWT_COOKIE_CSRF_PROTECT=True,
        TESTING=True,
    )
    JWTManager(app)
    app.register_blueprint(groups)
    tokens = {}
    with app.app_context():
        for username in ("owner", "member", "other", "outsider"):
            tokens[username] = create_access_token(identity=username)

    test_client = app.test_client()
    test_client.database = database
    test_client.auth = {
        username: {"Authorization": "Bearer " + token}
        for username, token in tokens.items()
    }
    test_client.tokens = tokens
    return test_client


def _user_id(client, username):
    return client.database["users"].find_one({"username": username})["_id"]


def _insert_group(client, owner="owner", members=None, code="ABC234", name="Group"):
    owner_id = _user_id(client, owner)
    document = {
        "_id": ObjectId(),
        "name": name,
        "invite_code": code,
        "owner_id": owner_id,
        "members": members if members is not None else [owner_id],
        "created_at": datetime.now(timezone.utc),
    }
    client.database["groups"].insert_one(document)
    return document


def test_create_requires_login(client):
    response = client.post("/api/groups", json={"name": "Study group"})
    assert response.status_code == 401


def test_create_returns_safe_group_summary_and_valid_code(client):
    response = client.post(
        "/api/groups",
        json={"name": "  Study group  "},
        headers=client.auth["owner"],
    )
    result = response.get_json()

    assert response.status_code == 201
    assert result["is_owner"] is True
    assert result["member_count"] == 1
    assert len(result["invite_code"]) == CODE_LENGTH
    assert set(result["invite_code"]) <= set(CODE_ALPHABET)
    assert result["name"] == "Study group"
    assert "members" not in result
    assert "owner_id" not in result
    assert "password_hash" not in result


@pytest.mark.parametrize("body", [{}, {"name": None}, {"name": "ab"}, {"name": "x" * 31}])
def test_create_validates_name(client, body):
    response = client.post("/api/groups", json=body, headers=client.auth["owner"])
    assert response.status_code == 400
    assert set(response.get_json()) == {"error"}


def test_create_enforces_owned_group_limit(client):
    for index in range(3):
        _insert_group(client, code="ABC23" + str(index))
    response = client.post(
        "/api/groups",
        json={"name": "Fourth group"},
        headers=client.auth["owner"],
    )
    assert response.status_code == 409


def test_groups_indexes_are_visible_in_index_information(monkeypatch):
    class IndexDatabase:
        def __init__(self):
            self.collections = {}

        def __getitem__(self, name):
            return self.collections.setdefault(name, FakeCollection())

    class IndexClient:
        def __init__(self):
            self.database = IndexDatabase()

        def __getitem__(self, name):
            return self.database

    client = IndexClient()
    monkeypatch.setattr(db, "create_mongo_client", lambda uri: client)
    app = SimpleNamespace(
        config={"MONGO_URI": "mongodb://localhost/test", "MONGO_DB_NAME": "verdict_test"},
        extensions={},
    )

    db.init_app(app)

    indexes = client.database["groups"].index_information()
    assert indexes["unique_groups_invite_code"]["unique"] is True
    assert indexes["unique_groups_invite_code"]["key"] == [("invite_code", 1)]
    assert indexes["groups_members"]["key"] == [("members", 1)]


def test_create_retries_invite_code_collision(client, monkeypatch):
    _insert_group(client, code="ABC234")
    generated = iter(("ABC234", "DEF567"))
    monkeypatch.setattr("routes.groups._generate_invite_code", lambda: next(generated))

    response = client.post(
        "/api/groups",
        json={"name": "Retry group"},
        headers=client.auth["owner"],
    )

    assert response.status_code == 201
    assert response.get_json()["invite_code"] == "DEF567"


def test_create_returns_json_500_after_five_code_collisions(client, monkeypatch):
    _insert_group(client, code="ABC234")
    monkeypatch.setattr("routes.groups._generate_invite_code", lambda: "ABC234")

    response = client.post(
        "/api/groups",
        json={"name": "Retry group"},
        headers=client.auth["owner"],
    )

    assert response.status_code == 500
    assert set(response.get_json()) == {"error"}


def test_join_normalizes_code_and_returns_member_count(client):
    _insert_group(client)
    response = client.post(
        "/api/groups/join",
        json={"invite_code": "  abc234 "},
        headers=client.auth["member"],
    )
    assert response.status_code == 200
    assert response.get_json()["member_count"] == 2


def test_join_unknown_code_returns_404(client):
    response = client.post(
        "/api/groups/join",
        json={"invite_code": "NOPE23"},
        headers=client.auth["member"],
    )
    assert response.status_code == 404


def test_join_twice_returns_conflict_without_duplicate_member(client):
    group = _insert_group(client, members=[_user_id(client, "owner"), _user_id(client, "member")])
    response = client.post(
        "/api/groups/join",
        json={"invite_code": group["invite_code"]},
        headers=client.auth["member"],
    )
    assert response.status_code == 409
    assert response.get_json()["error"] == "already a member"
    assert len(client.database["groups"].find_one({"_id": group["_id"]})["members"]) == 2


def test_join_rejects_full_group(client):
    members = [ObjectId() for _ in range(30)]
    group = _insert_group(client, members=members)
    response = client.post(
        "/api/groups/join",
        json={"invite_code": group["invite_code"]},
        headers=client.auth["member"],
    )
    stored = client.database["groups"].find_one({"_id": group["_id"]})
    assert response.status_code == 409
    assert response.get_json()["error"] == "group is full"
    assert len(stored["members"]) == 30


def test_join_capacity_is_exactly_thirty(client):
    members = [_user_id(client, "owner")] + [ObjectId() for _ in range(28)]
    group = _insert_group(client, members=members)

    first = client.post(
        "/api/groups/join",
        json={"invite_code": group["invite_code"]},
        headers=client.auth["member"],
    )
    second = client.post(
        "/api/groups/join",
        json={"invite_code": group["invite_code"]},
        headers=client.auth["other"],
    )

    assert first.status_code == 200
    assert first.get_json()["member_count"] == 30
    assert second.status_code == 409


def test_list_shows_only_current_users_groups(client):
    first = client.post(
        "/api/groups",
        json={"name": "Owners group"},
        headers=client.auth["owner"],
    )
    client.post(
        "/api/groups/join",
        json={"invite_code": first.get_json()["invite_code"]},
        headers=client.auth["member"],
    )
    _insert_group(client, owner="member", code="XYZ234")
    response = client.get("/api/groups", headers=client.auth["owner"])
    member_response = client.get("/api/groups", headers=client.auth["member"])

    assert [row["id"] for row in response.get_json()] == [first.get_json()["id"]]
    assert response.get_json()[0]["is_owner"] is True
    assert len(member_response.get_json()) == 2
    assert member_response.get_json()[0]["is_owner"] is False
    assert member_response.get_json()[1]["is_owner"] is True
    assert "invite_code" not in response.get_json()[0]
    assert "members" not in response.get_json()[0]


def test_detail_is_member_only_and_hides_member_ids(client):
    group = _insert_group(client)
    join = client.post(
        "/api/groups/join",
        json={"invite_code": group["invite_code"]},
        headers=client.auth["member"],
    )
    member_response = client.get(
        "/api/groups/" + str(group["_id"]), headers=client.auth["member"]
    )
    outsider_response = client.get(
        "/api/groups/" + str(group["_id"]), headers=client.auth["outsider"]
    )
    malformed_response = client.get("/api/groups/not-an-object-id", headers=client.auth["member"])
    logged_out = client.get("/api/groups/" + str(group["_id"]))

    assert join.status_code == 200
    assert member_response.status_code == 200
    assert member_response.get_json()["invite_code"] == group["invite_code"]
    assert member_response.get_json()["owner_username"] == "owner"
    assert "members" not in member_response.get_json()
    assert str(_user_id(client, "owner")) not in str(member_response.get_json())
    assert "password_hash" not in str(member_response.get_json())
    assert outsider_response.status_code == 404
    assert malformed_response.status_code == 404
    assert logged_out.status_code == 401


def test_leave_removes_member_and_rejects_owner_or_nonmember(client):
    group = _insert_group(client, members=[_user_id(client, "owner"), _user_id(client, "member")])
    member_leave = client.post(
        "/api/groups/" + str(group["_id"]) + "/leave",
        headers=client.auth["member"],
    )
    owner_leave = client.post(
        "/api/groups/" + str(group["_id"]) + "/leave",
        headers=client.auth["owner"],
    )
    outsider_leave = client.post(
        "/api/groups/" + str(group["_id"]) + "/leave",
        headers=client.auth["outsider"],
    )
    member_groups = client.get("/api/groups", headers=client.auth["member"])

    assert member_leave.status_code == 200
    assert owner_leave.status_code == 409
    assert owner_leave.get_json()["error"] == "delete the group instead"
    assert outsider_leave.status_code == 404
    assert member_groups.get_json() == []


def test_delete_allows_owner_and_rejects_other_members(client):
    group = _insert_group(client, members=[_user_id(client, "owner"), _user_id(client, "member")])
    member_delete = client.delete(
        "/api/groups/" + str(group["_id"]), headers=client.auth["member"]
    )
    outsider_delete = client.delete(
        "/api/groups/" + str(group["_id"]), headers=client.auth["outsider"]
    )
    owner_delete = client.delete(
        "/api/groups/" + str(group["_id"]), headers=client.auth["owner"]
    )
    member_groups = client.get("/api/groups", headers=client.auth["member"])

    assert member_delete.status_code == 403
    assert outsider_delete.status_code == 404
    assert owner_delete.status_code == 200
    assert member_groups.get_json() == []
    assert client.database["groups"].find_one({"_id": group["_id"]}) is None


def test_post_requires_csrf_for_cookie_auth(client):
    client.set_cookie("access_token_cookie", client.tokens["owner"])
    response = client.post("/api/groups", json={"name": "Cookie group"})
    assert response.status_code == 401
