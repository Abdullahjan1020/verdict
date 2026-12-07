from flask import current_app
from pymongo import MongoClient


def create_mongo_client(uri):
    return MongoClient(uri)


def init_app(app):
    client = create_mongo_client(app.config["MONGO_URI"])
    app.extensions["mongo_client"] = client
    users = client[app.config["MONGO_DB_NAME"]]["users"]
    users.create_index("username", unique=True, name="unique_users_username")
    users.create_index("email", unique=True, name="unique_users_email")


def get_db():
    client = current_app.extensions["mongo_client"]
    return client[current_app.config["MONGO_DB_NAME"]]
