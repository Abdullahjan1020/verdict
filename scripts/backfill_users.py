# Run from the verdict directory: python scripts/backfill_users.py
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from config import Config
from db import create_mongo_client
from services.gamification import default_gamification_fields


def backfill_users(database):
    users = database["users"]
    for field, default in default_gamification_fields().items():
        result = users.update_many(
            {field: {"$exists": False}},
            {"$set": {field: default}},
        )
        print(field + ": " + str(result.modified_count) + " users updated")


def main():
    if not Config.MONGO_URI or not Config.MONGO_DB_NAME:
        raise RuntimeError("MONGO_URI and MONGO_DB_NAME must be set before backfilling.")

    client = create_mongo_client(Config.MONGO_URI)
    try:
        backfill_users(client[Config.MONGO_DB_NAME])
    finally:
        client.close()


if __name__ == "__main__":
    main()
