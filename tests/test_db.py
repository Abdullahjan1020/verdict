import importlib

import db
from pymongo.errors import PyMongoError


class FakeCollection:
    def __init__(self, name, created_indexes):
        self.name = name
        self.created_indexes = created_indexes

    def create_index(self, keys, **options):
        self.created_indexes.append((self.name, keys, options))


class FakeDatabase:
    def __init__(self, created_indexes):
        self.created_indexes = created_indexes

    def __getitem__(self, name):
        return FakeCollection(name, self.created_indexes)


class FakeMongoClient:
    def __init__(self):
        self.created_indexes = []

    def __getitem__(self, name):
        return FakeDatabase(self.created_indexes)


class FakeApp:
    config = {"MONGO_URI": "mongodb://localhost/test", "MONGO_DB_NAME": "test"}

    def __init__(self):
        self.extensions = {}


def test_init_app_creates_descending_users_score_index(monkeypatch):
    client = FakeMongoClient()
    monkeypatch.setattr(db, "create_mongo_client", lambda uri: client)

    db.init_app(FakeApp())

    user_indexes = [
        (keys, options)
        for collection, keys, options in client.created_indexes
        if collection == "users"
    ]
    assert ([("score", -1)], {"name": "users_score_desc"}) in user_indexes
    assert len(user_indexes) == 3


def test_init_app_creates_run_only_submission_ttl_index(monkeypatch):
    client = FakeMongoClient()
    monkeypatch.setattr(db, "create_mongo_client", lambda uri: client)

    db.init_app(FakeApp())

    ttl_indexes = [
        (keys, options)
        for collection, keys, options in client.created_indexes
        if collection == "submissions" and options.get("name") == "submissions_run_ttl"
    ]
    assert ttl_indexes == [
        (
            "created_at",
            {
                "expireAfterSeconds": 86400,
                "partialFilterExpression": {"mode": "run"},
                "name": "submissions_run_ttl",
            },
        )
    ]


class FailingCollection:
    def __init__(self, error_message):
        self.error_message = error_message

    def create_index(self, keys, **options):
        raise PyMongoError(self.error_message)


class FailingDatabase:
    def __init__(self, collection):
        self.collection = collection

    def __getitem__(self, name):
        return self.collection


class FailingMongoClient:
    def __init__(self, error_message):
        self.collection = FailingCollection(error_message)

    def __getitem__(self, name):
        return FailingDatabase(self.collection)


def _app_module(monkeypatch, mongo_client):
    import config

    monkeypatch.setattr(config.Config, "MONGO_URI", "mongodb://private-test-uri", raising=False)
    monkeypatch.setattr(config.Config, "MONGO_DB_NAME", "verdict_test", raising=False)
    monkeypatch.setattr(config.Config, "JWT_SECRET_KEY", "test-secret", raising=False)
    monkeypatch.setattr(config.Config, "TESTING", True, raising=False)
    monkeypatch.setattr(db, "create_mongo_client", lambda uri: mongo_client)
    return importlib.import_module("app")


def test_create_app_continues_when_index_creation_fails(monkeypatch, caplog):
    mongo_uri = "mongodb://private-test-uri"
    mongo_client = FailingMongoClient(mongo_uri)
    app_module = _app_module(monkeypatch, mongo_client)
    caplog.clear()

    application = app_module.create_app()

    assert application is not None
    warning_records = [
        record for record in caplog.records
        if record.levelname == "WARNING" and record.name == "db"
    ]
    assert len(warning_records) == 1
    assert mongo_uri not in warning_records[0].getMessage()


def test_create_app_still_creates_indexes_when_mongo_is_available(monkeypatch):
    import config

    monkeypatch.setattr(config.Config, "MONGO_URI", "mongodb://localhost/test", raising=False)
    monkeypatch.setattr(config.Config, "MONGO_DB_NAME", "verdict_test", raising=False)
    monkeypatch.setattr(config.Config, "JWT_SECRET_KEY", "test-secret", raising=False)
    monkeypatch.setattr(config.Config, "TESTING", True, raising=False)
    client = FakeMongoClient()
    monkeypatch.setattr(db, "create_mongo_client", lambda uri: client)
    app_module = importlib.import_module("app")
    client.created_indexes.clear()

    application = app_module.create_app()

    assert application is not None
    assert len(client.created_indexes) == 11
