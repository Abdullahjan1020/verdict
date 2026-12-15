from flask import Flask
from flask_jwt_extended import JWTManager, create_access_token
from bson import ObjectId

from routes.pages import pages


class FakeUsers:
    def __init__(self):
        self.documents = [
            {"_id": ObjectId(), "username": "member"},
            {"_id": ObjectId(), "username": "outsider"},
        ]

    def find_one(self, query):
        for document in self.documents:
            if all(document.get(field) == value for field, value in query.items()):
                return dict(document)
        return None


class FakeGroups:
    def __init__(self):
        self.documents = []

    def find_one(self, query):
        for document in self.documents:
            matches = True
            for field, value in query.items():
                if field == "members":
                    matches = value in document.get("members", [])
                else:
                    matches = document.get(field) == value
                if not matches:
                    break
            if matches:
                return dict(document)
        return None


class FakeDatabase:
    def __init__(self):
        self.users = FakeUsers()
        self.groups = FakeGroups()

    def __getitem__(self, name):
        return getattr(self, name)


def _user_id(database, username):
    return database.users.find_one({"username": username})["_id"]


def _group(database, name="Study group", members=None):
    owner_id = _user_id(database, "member")
    group = {
        "_id": ObjectId(),
        "name": name,
        "invite_code": "ABC234",
        "owner_id": owner_id,
        "members": members if members is not None else [owner_id],
    }
    database.groups.documents.append(group)
    return group


def _make_client(monkeypatch):
    database = FakeDatabase()
    monkeypatch.setattr("routes.pages.get_db", lambda: database)
    monkeypatch.setattr("routes.pages.get_groups", lambda: database["groups"])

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
    tokens = {}
    with app.app_context():
        for username in ("member", "outsider"):
            tokens[username] = create_access_token(identity=username)

    client = app.test_client()
    client.database = database
    client.auth = {
        username: {"Authorization": "Bearer " + token}
        for username, token in tokens.items()
    }
    return client


def test_group_pages_redirect_logged_out_visitors(monkeypatch):
    client = _make_client(monkeypatch)
    group = _group(client.database)

    groups_page = client.get("/groups")
    detail_page = client.get("/groups/" + str(group["_id"]))

    assert groups_page.status_code == 302
    assert groups_page.location == "/login?next=/groups"
    assert detail_page.status_code == 302
    assert detail_page.location == "/login?next=/groups/" + str(group["_id"])


def test_groups_page_renders_for_logged_in_user(monkeypatch):
    client = _make_client(monkeypatch)

    response = client.get("/groups", headers=client.auth["member"])

    assert response.status_code == 200
    assert "static/js/groups.js" in response.get_data(as_text=True)


def test_group_detail_page_requires_membership_and_valid_id(monkeypatch):
    client = _make_client(monkeypatch)
    group = _group(client.database)

    member = client.get(
        "/groups/" + str(group["_id"]),
        headers=client.auth["member"],
    )
    nonmember = client.get(
        "/groups/" + str(group["_id"]),
        headers=client.auth["outsider"],
    )
    malformed = client.get(
        "/groups/not-an-object-id",
        headers=client.auth["member"],
    )

    assert member.status_code == 200
    assert "Study group" in member.get_data(as_text=True)
    assert "static/js/group-detail.js" in member.get_data(as_text=True)
    assert nonmember.status_code == 404
    assert malformed.status_code == 404


def test_group_name_is_autoescaped_in_server_rendered_html(monkeypatch):
    client = _make_client(monkeypatch)
    group = _group(client.database, name="<b>x</b>")

    response = client.get(
        "/groups/" + str(group["_id"]),
        headers=client.auth["member"],
    )
    html = response.get_data(as_text=True)

    assert response.status_code == 200
    assert "&lt;b&gt;x&lt;/b&gt;" in html
    assert "<b>x</b>" not in html


def test_logged_in_page_navigation_links_to_groups(monkeypatch):
    client = _make_client(monkeypatch)

    response = client.get("/profile", headers=client.auth["member"])

    assert response.status_code == 200
    assert 'href="/groups"' in response.get_data(as_text=True)
