import secrets
from datetime import datetime, timezone

from bson import ObjectId
from bson.errors import InvalidId
from db import get_db, get_groups
from flask import Blueprint, jsonify, request
from flask_jwt_extended import jwt_required
from pymongo.errors import DuplicateKeyError
from routes.helpers import get_user_or_401
from services.leaderboard import rank_entries


groups = Blueprint("groups", __name__, url_prefix="/api")
MAX_MEMBERS = 30
MAX_OWNED_GROUPS = 3
CODE_LENGTH = 6
CODE_ALPHABET = "ABCDEFGHJKLMNPQRSTUVWXYZ23456789"
INVITE_CODE_ATTEMPTS = 5


def _json_body():
    if not request.is_json:
        return None
    body = request.get_json(silent=True)
    if not isinstance(body, dict):
        return None
    return body


def _generate_invite_code():
    return "".join(secrets.choice(CODE_ALPHABET) for _ in range(CODE_LENGTH))


def _is_owner(group, user_id):
    members = group.get("members", [])
    return bool(members) and members[0] == user_id


def _group_summary(group, user_id):
    return {
        "id": str(group["_id"]),
        "name": group["name"],
        "invite_code": group["invite_code"],
        "member_count": len(group.get("members", [])),
        "is_owner": _is_owner(group, user_id),
    }


def _group_id(raw_id):
    try:
        return ObjectId(raw_id)
    except (InvalidId, TypeError):
        return None


def _member_group(group_id, user_id):
    return get_groups().find_one({"_id": group_id, "members": user_id})


@groups.post("/groups")
@jwt_required()
def create_group():
    body = _json_body()
    if body is None:
        return jsonify(error="A JSON object is required."), 400
    name = body.get("name")
    if not isinstance(name, str):
        return jsonify(error="Name must be a string of 3-30 characters."), 400
    name = name.strip()
    if len(name) < 3 or len(name) > 30:
        return jsonify(error="Name must be a string of 3-30 characters."), 400

    database = get_db()
    user, error = get_user_or_401(database)
    if error is not None:
        return error
    collection = get_groups()
    if collection.count_documents({"owner_id": user["_id"]}) >= MAX_OWNED_GROUPS:
        return jsonify(error="You can own at most 3 groups."), 409

    for _ in range(INVITE_CODE_ATTEMPTS):
        group = {
            "_id": ObjectId(),
            "name": name,
            "invite_code": _generate_invite_code(),
            "owner_id": user["_id"],
            "members": [user["_id"]],
            "created_at": datetime.now(timezone.utc),
        }
        try:
            collection.insert_one(group)
        except DuplicateKeyError:
            continue
        return jsonify(_group_summary(group, user["_id"])), 201
    return jsonify(error="Could not generate a unique invite code."), 500


@groups.post("/groups/join")
@jwt_required()
def join_group():
    body = _json_body()
    if body is None:
        return jsonify(error="A JSON object is required."), 400
    invite_code = body.get("invite_code")
    if not isinstance(invite_code, str) or not invite_code.strip():
        return jsonify(error="Invite code is required."), 400

    database = get_db()
    user, error = get_user_or_401(database)
    if error is not None:
        return error
    collection = get_groups()
    group = collection.find_one({"invite_code": invite_code.strip().upper()})
    if group is None:
        return jsonify(error="Group not found."), 404

    # The array-position guard and push happen in one write to enforce the member cap.
    result = collection.update_one(
        {
            "_id": group["_id"],
            "members": {"$ne": user["_id"]},
            f"members.{MAX_MEMBERS - 1}": {"$exists": False},
        },
        {"$push": {"members": user["_id"]}},
    )
    if result.modified_count == 0:
        current = collection.find_one({"_id": group["_id"]})
        if current is None:
            return jsonify(error="Group not found."), 404
        if user["_id"] in current.get("members", []):
            return jsonify(error="already a member"), 409
        return jsonify(error="group is full"), 409

    updated = collection.find_one({"_id": group["_id"]})
    return jsonify(_group_summary(updated, user["_id"]))


@groups.get("/groups")
@jwt_required()
def list_groups():
    user, error = get_user_or_401(get_db())
    if error is not None:
        return error
    results = []
    for group in get_groups().find({"members": user["_id"]}):
        results.append(
            {
                "id": str(group["_id"]),
                "name": group["name"],
                "member_count": len(group.get("members", [])),
                "is_owner": _is_owner(group, user["_id"]),
            }
        )
    return jsonify(results)


@groups.get("/groups/<group_id>")
@jwt_required()
def group_detail(group_id):
    parsed_id = _group_id(group_id)
    if parsed_id is None:
        return jsonify(error="Group not found."), 404

    database = get_db()
    user, error = get_user_or_401(database)
    if error is not None:
        return error
    group = _member_group(parsed_id, user["_id"])
    if group is None:
        return jsonify(error="Group not found."), 404
    owner = database["users"].find_one({"_id": group["owner_id"]})
    return jsonify(
        {
            "id": str(group["_id"]),
            "name": group["name"],
            "invite_code": group["invite_code"],
            "member_count": len(group.get("members", [])),
            "is_owner": _is_owner(group, user["_id"]),
            "owner_username": owner.get("username") if owner else None,
            "created_at": group["created_at"].isoformat(),
        }
    )


@groups.get("/groups/<group_id>/leaderboard")
@jwt_required()
def group_leaderboard(group_id):
    parsed_id = _group_id(group_id)
    if parsed_id is None:
        return jsonify(error="Group not found."), 404

    database = get_db()
    user, error = get_user_or_401(database)
    if error is not None:
        return error
    group = _member_group(parsed_id, user["_id"])
    if group is None:
        return jsonify(error="Group not found."), 404

    rows = list(
        database["users"]
        .find(
            {"_id": {"$in": group["members"]}},
            {"_id": 0, "username": 1, "score": 1},
        )
        .sort([("score", -1), ("username", 1)])
    )
    ranked = rank_entries(rows, skip=0, first_rank=1)
    entries = []
    my_rank = None
    for row in ranked:
        is_me = row["username"] == user["username"]
        entries.append(
            {
                "rank": row["rank"],
                "username": row["username"],
                "score": row["score"],
                "is_me": is_me,
            }
        )
        if is_me:
            my_rank = row["rank"]

    return jsonify(
        group={"id": str(group["_id"]), "name": group["name"]},
        entries=entries,
        my_rank=my_rank,
    )


@groups.post("/groups/<group_id>/leave")
@jwt_required()
def leave_group(group_id):
    parsed_id = _group_id(group_id)
    if parsed_id is None:
        return jsonify(error="Group not found."), 404
    user, error = get_user_or_401(get_db())
    if error is not None:
        return error
    group = get_groups().find_one({"_id": parsed_id})
    if group is None or user["_id"] not in group.get("members", []):
        return jsonify(error="Group not found."), 404
    if _is_owner(group, user["_id"]):
        return jsonify(error="delete the group instead"), 409

    result = get_groups().update_one(
        {"_id": parsed_id, "members": user["_id"]},
        {"$pull": {"members": user["_id"]}},
    )
    if result.matched_count == 0:
        return jsonify(error="Group not found."), 404
    return jsonify(message="Left group.")


@groups.delete("/groups/<group_id>")
@jwt_required()
def delete_group(group_id):
    parsed_id = _group_id(group_id)
    if parsed_id is None:
        return jsonify(error="Group not found."), 404
    user, error = get_user_or_401(get_db())
    if error is not None:
        return error
    group = get_groups().find_one({"_id": parsed_id})
    if group is None or user["_id"] not in group.get("members", []):
        return jsonify(error="Group not found."), 404
    if not _is_owner(group, user["_id"]):
        return jsonify(error="Only the owner can delete this group."), 403
    get_groups().delete_one({"_id": parsed_id})
    return jsonify(message="Group deleted.")
