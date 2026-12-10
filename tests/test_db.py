import db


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
