import os
import uuid
from datetime import datetime, timezone

import pytest
from bson import ObjectId
from dotenv import load_dotenv
from pymongo import MongoClient
from pymongo.errors import DuplicateKeyError, PyMongoError

from routes.groups import MAX_MEMBERS


load_dotenv()
MONGO_URI = os.getenv("MONGO_URI")
MONGO_DB_NAME = "verdict_test"


def _mongo_is_reachable(uri):
    if not uri:
        return False
    client = None
    try:
        client = MongoClient(uri, serverSelectionTimeoutMS=2000)
        client.admin.command("ping")
        return True
    except PyMongoError:
        return False
    finally:
        if client is not None:
            client.close()


pytestmark = pytest.mark.skipif(
    not _mongo_is_reachable(MONGO_URI),
    reason="MONGO_URI is unset or MongoDB is unreachable.",
)


@pytest.fixture
def groups_collection():
    client = MongoClient(MONGO_URI, serverSelectionTimeoutMS=2000)
    collection_name = "groups_real_db_" + uuid.uuid4().hex
    collection = client[MONGO_DB_NAME][collection_name]
    collection.create_index("invite_code", unique=True)
    collection.create_index("members")
    try:
        yield collection
    finally:
        collection.drop()
        client.close()


def _insert_group(collection, invite_code, members):
    group_id = ObjectId()
    collection.insert_one(
        {
            "_id": group_id,
            "name": "Real DB test group",
            "invite_code": invite_code,
            "owner_id": members[0],
            "members": members,
            "created_at": datetime.now(timezone.utc),
        }
    )
    return group_id


def _join(collection, group_id, user_id):
    return collection.update_one(
        {
            "_id": group_id,
            "members": {"$ne": user_id},
            f"members.{MAX_MEMBERS - 1}": {"$exists": False},
        },
        {"$push": {"members": user_id}},
    )


def test_real_mongodb_enforces_unique_invite_code(groups_collection):
    groups_collection.insert_one({"invite_code": "UNIQ01"})

    with pytest.raises(DuplicateKeyError):
        groups_collection.insert_one({"invite_code": "UNIQ01"})


def test_real_mongodb_join_filter_enforces_member_cap(groups_collection):
    joining_user = ObjectId()
    full_group_id = _insert_group(
        groups_collection,
        "FULL01",
        [ObjectId() for _ in range(MAX_MEMBERS)],
    )
    group_29_id = _insert_group(
        groups_collection,
        "CAP029",
        [ObjectId() for _ in range(MAX_MEMBERS - 1)],
    )

    full_result = _join(groups_collection, full_group_id, joining_user)
    cap_result = _join(groups_collection, group_29_id, joining_user)

    assert full_result.modified_count == 0
    assert cap_result.modified_count == 1
    assert groups_collection.count_documents({"_id": group_29_id, "members": joining_user}) == 1


def test_real_mongodb_join_filter_rejects_duplicate_membership(groups_collection):
    joining_user = ObjectId()
    group_id = _insert_group(groups_collection, "TWICE1", [ObjectId()])

    first_result = _join(groups_collection, group_id, joining_user)
    second_result = _join(groups_collection, group_id, joining_user)

    assert first_result.modified_count == 1
    assert second_result.modified_count == 0
    assert groups_collection.count_documents({"_id": group_id, "members": joining_user}) == 1
