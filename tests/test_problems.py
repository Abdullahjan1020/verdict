import re
from datetime import datetime, timedelta, timezone

import pytest
from flask import Flask
from flask_jwt_extended import JWTManager, create_access_token
from pymongo.errors import DuplicateKeyError

from routes.pages import pages
from routes.problems import problems
from scripts.seed_problems import PROBLEMS, seed_problems


class FakeCursor:
    def __init__(self, documents):
        self.documents = list(documents)

    def sort(self, field, direction):
        self.documents.sort(key=lambda document: document.get(field, ""), reverse=direction < 0)
        return self

    def skip(self, count):
        self.documents = self.documents[count:]
        return self

    def limit(self, count):
        self.documents = self.documents[:count]
        return self

    def __iter__(self):
        return iter(self.documents)


class FakeCollection:
    def __init__(self, documents):
        self.documents = documents

    def _matches(self, document, query):
        for field, expected in query.items():
            actual = document.get(field)
            if isinstance(expected, dict) and "$regex" in expected:
                flags = re.IGNORECASE if expected.get("$options") == "i" else 0
                if re.search(expected["$regex"], actual or "", flags) is None:
                    return False
            elif isinstance(actual, list):
                if expected not in actual:
                    return False
            elif actual != expected:
                return False
        return True

    def _project(self, document, projection):
        result = dict(document)
        included_fields = [field for field, include in projection.items() if include]
        if included_fields:
            result = {field: result[field] for field in included_fields if field in result}
        else:
            for field, include in projection.items():
                if not include:
                    result.pop(field, None)
        return result

    def find_one(self, query, projection=None):
        for document in self.documents:
            if self._matches(document, query):
                return self._project(document, projection or {})
        return None

    def find(self, query, projection):
        matching = []
        for document in self.documents:
            if self._matches(document, query):
                matching.append(self._project(document, projection))
        return FakeCursor(matching)

    def count_documents(self, query):
        return sum(1 for document in self.documents if self._matches(document, query))

    def update_one(self, query, update, upsert):
        for document in self.documents:
            if all(document.get(field) == value for field, value in query.items()):
                return
        if upsert:
            document = dict(query)
            document.update(update["$setOnInsert"])
            self.documents.append(document)


class FakeDatabase:
    def __init__(self, problems, testcases):
        self.collections = {
            "problems": FakeCollection(problems),
            "testcases": FakeCollection(testcases),
            "users": FakeCollection(
                [{"_id": "user-1", "username": "student", "role": "student", "level": 1}]
            ),
            "progress": FakeCollection([]),
        }

    def __getitem__(self, name):
        return self.collections[name]


class FakeSeedCollection:
    def __init__(self):
        self.documents = []
        self.next_id = 1

    def update_one(self, query, update, upsert):
        for document in self.documents:
            if document.get("slug") == query["slug"]:
                document.update(update["$set"])
                return
        if upsert:
            document = dict(update["$set"])
            document.update(update["$setOnInsert"])
            document["_id"] = "problem-" + str(self.next_id)
            self.next_id += 1
            self.documents.append(document)

    def find_one(self, query, projection):
        for document in self.documents:
            if document.get("slug") == query["slug"]:
                return {"_id": document["_id"]}
        return None

    def delete_many(self, query):
        self.documents = [
            document
            for document in self.documents
            if document.get("problem_id") != query["problem_id"]
        ]

    def insert_one(self, document):
        self.documents.append(dict(document))


class FakeSeedDatabase:
    def __init__(self):
        self.collections = {
            "problems": FakeSeedCollection(),
            "testcases": FakeSeedCollection(),
        }

    def __getitem__(self, name):
        return self.collections[name]


@pytest.fixture
def client(monkeypatch):
    problem = {
        "_id": "problem-1",
        "slug": "array-search",
        "title": "Array Search",
        "difficulty": "easy",
        "tags": ["Arrays"],
        "statement": "Find a target.",
        "input_format": "An array and a target.",
        "output_format": "The index.",
        "constraints": "1 <= n <= 10",
        "time_limit_sec": 2,
        "created_at": "not returned",
    }
    second_problem = dict(problem)
    second_problem.update(
        {
            "_id": "problem-2",
            "slug": "search-array",
            "title": "Search Array",
            "difficulty": "medium",
            "created_at": "not returned",
        }
    )
    testcases = [
        {
            "problem_id": "problem-1",
            "input": "1 2\n",
            "expected_output": "1\n",
            "is_sample": True,
        },
        {
            "problem_id": "problem-1",
            "input": "SECRET HIDDEN INPUT",
            "expected_output": "SECRET HIDDEN OUTPUT",
            "is_sample": False,
        },
    ]
    database = FakeDatabase([problem, second_problem], testcases)
    monkeypatch.setattr("routes.problems.get_db", lambda: database)
    monkeypatch.setattr("routes.pages.get_db", lambda: database)

    app = Flask(__name__, template_folder="../templates", static_folder="../static")
    app.config.update(
        JWT_SECRET_KEY="test-secret-for-jwt-signature-32",
        TESTING=True,
    )
    JWTManager(app)
    app.register_blueprint(problems)
    app.register_blueprint(pages)
    with app.app_context():
        token = create_access_token(identity="student")
    test_client = app.test_client()
    test_client.auth_headers = {"Authorization": "Bearer " + token}
    test_client.database = database
    return test_client


def test_problem_endpoints_require_login(client):
    response = client.get("/api/problems")
    assert response.status_code == 401


def test_logged_out_problem_page_redirects_but_api_returns_json_401(client):
    page_response = client.get("/problems")
    api_response = client.get("/api/problems")
    invalid_token_response = client.get(
        "/problems",
        headers={"Authorization": "Bearer invalid-token"},
    )
    with client.application.app_context():
        expired_token = create_access_token(
            identity="student",
            expires_delta=timedelta(seconds=-1),
        )
    expired_token_response = client.get(
        "/problems",
        headers={"Authorization": "Bearer " + expired_token},
    )

    assert page_response.status_code == 302
    assert page_response.location == "/login?next=/problems"
    assert api_response.status_code == 401
    assert api_response.is_json
    assert invalid_token_response.status_code == 302
    assert expired_token_response.status_code == 302
    assert client.get(page_response.location).status_code == 200


def test_problem_list_filters_and_paginates_without_statements(client):
    response = client.get(
        "/api/problems?tag=Arrays&q=search&limit=1",
        headers=client.auth_headers,
    )

    assert response.status_code == 200
    result = response.get_json()
    assert result["problems"] == [
        {
            "slug": "array-search",
            "title": "Array Search",
            "difficulty": "easy",
            "tags": ["Arrays"],
            "locked": False,
        }
    ]
    assert result["has_more"] is True
    assert "statement" not in result["problems"][0]


def test_problem_list_marks_locked_items_without_returning_statements(client):
    response = client.get(
        "/api/problems?difficulty=medium",
        headers=client.auth_headers,
    )

    assert response.status_code == 200
    problem = response.get_json()["problems"][0]
    assert problem["locked"] is True
    assert "statement" not in problem


def test_problem_detail_returns_only_sample_testcases(client):
    response = client.get("/api/problems/array-search", headers=client.auth_headers)

    assert response.status_code == 200
    result = response.get_json()["problem"]
    assert result["testcases"] == [
        {
            "input": "1 2\n",
            "expected_output": "1\n",
            "is_sample": True,
        }
    ]
    assert "SECRET HIDDEN" not in response.get_data(as_text=True)
    assert "created_at" not in result


def test_locked_problem_detail_returns_no_statement_or_samples(client):
    response = client.get("/api/problems/search-array", headers=client.auth_headers)

    assert response.status_code == 403
    assert response.get_json() == {"error": "Locked: reach Level 2."}
    assert "SECRET HIDDEN" not in response.get_data(as_text=True)
    assert client.database["progress"].documents == []


def test_allowed_problem_detail_creates_progress_once(client):
    url = "/api/problems/array-search"
    first = client.get(url, headers=client.auth_headers)
    progress = client.database["progress"].documents[0]
    started_at = progress["started_at"]
    second = client.get(url, headers=client.auth_headers)

    assert first.status_code == 200
    assert second.status_code == 200
    assert len(client.database["progress"].documents) == 1
    assert progress == {
        "user_id": "user-1",
        "problem_id": "problem-1",
        "difficulty": "easy",
        "started_at": started_at,
        "attempts": 0,
        "first_solved_at": None,
        "time_taken_sec": None,
        "clean": False,
    }
    assert started_at.tzinfo == timezone.utc


def test_duplicate_key_progress_race_is_ignored(client, monkeypatch):
    def duplicate_key(*args, **kwargs):
        raise DuplicateKeyError("already created")

    monkeypatch.setattr(
        client.database["progress"],
        "update_one",
        duplicate_key,
    )
    response = client.get("/api/problems/array-search", headers=client.auth_headers)

    assert response.status_code == 200


def test_staff_can_open_problem_without_creating_progress(client):
    client.database["users"].documents[0]["role"] = "instructor"

    response = client.get(
        "/api/problems/search-array",
        headers=client.auth_headers,
    )

    assert response.status_code == 200
    assert client.database["progress"].documents == []


def test_problem_detail_returns_404_for_unknown_slug(client):
    response = client.get("/api/problems/missing", headers=client.auth_headers)
    assert response.status_code == 404


def test_problem_pages_render_list_and_workspace_tabs(client):
    list_response = client.get("/problems", headers=client.auth_headers)
    detail_response = client.get("/problems/array-search", headers=client.auth_headers)

    assert list_response.status_code == 200
    assert "data-problem-list" in list_response.get_data(as_text=True)
    assert "data-level-progress" in list_response.get_data(as_text=True)
    assert detail_response.status_code == 200
    detail_html = detail_response.get_data(as_text=True)
    assert 'data-tab="problem"' in detail_html
    assert 'data-tab="code"' in detail_html
    assert 'data-tab="results"' in detail_html
    assert "autocapitalize=\"off\"" in detail_html


def test_locked_problem_page_shows_level_without_problem_content(client):
    response = client.get("/problems/search-array", headers=client.auth_headers)
    body = response.get_data(as_text=True)

    assert response.status_code == 403
    assert "Locked: reach Level 2." in body
    assert "Find a target." not in body
    assert "SECRET HIDDEN" not in body


def test_seed_definitions_have_sample_cases():
    for difficulty in ("easy", "medium", "hard"):
        assert sum(1 for problem in PROBLEMS if problem["difficulty"] == difficulty) >= 2
    for problem in PROBLEMS:
        assert 3 <= len(problem["testcases"]) <= 10
        assert any(testcase["is_sample"] for testcase in problem["testcases"])
        assert isinstance(problem["tags"], list)


def test_seed_definitions_have_twelve_easy_problems():
    assert sum(1 for problem in PROBLEMS if problem["difficulty"] == "easy") == 12


def test_seed_definitions_have_twelve_medium_problems():
    assert sum(1 for problem in PROBLEMS if problem["difficulty"] == "medium") == 12


def test_seed_definitions_have_six_hard_problems():
    assert sum(1 for problem in PROBLEMS if problem["difficulty"] == "hard") == 6


def test_seed_definitions_have_thirty_problems():
    assert len(PROBLEMS) == 30


def test_seeded_problem_documents_do_not_include_solutions():
    database = FakeSeedDatabase()

    seed_problems(database)

    assert len(database["problems"].documents) == len(PROBLEMS)
    assert all("solution" not in problem for problem in database["problems"].documents)


def test_seeding_twice_upserts_problems_and_replaces_testcases():
    database = FakeSeedDatabase()

    seed_problems(database)
    seed_problems(database)

    stored_problems = database["problems"].documents
    stored_testcases = database["testcases"].documents
    assert len(stored_problems) == len(PROBLEMS)
    assert len({problem["slug"] for problem in stored_problems}) == len(PROBLEMS)
    assert len(stored_testcases) == sum(
        len(problem["testcases"]) for problem in PROBLEMS
    )
    assert sum(1 for testcase in stored_testcases if testcase["is_sample"]) == sum(
        1
        for problem in PROBLEMS
        for testcase in problem["testcases"]
        if testcase["is_sample"]
    )
