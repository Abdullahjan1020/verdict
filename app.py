import os

from config import Config
from db import init_app as init_db
from flask import Flask
from flask_jwt_extended import JWTManager
from routes.auth import auth
from routes.groups import groups
from routes.judge import judge
from routes.leaderboard import leaderboard
from routes.pages import pages
from routes.problems import problems
from services.worker import start_worker

jwt = JWTManager()


def create_app():
    app = Flask(__name__)
    app.config.from_object(Config)

    required_settings = ("MONGO_URI", "MONGO_DB_NAME", "JWT_SECRET_KEY")
    missing_settings = []
    for setting in required_settings:
        if not app.config.get(setting):
            missing_settings.append(setting)
    if missing_settings:
        missing = ", ".join(missing_settings)
        raise RuntimeError("Missing required environment variables: " + missing)

    jwt.init_app(app)
    init_db(app)
    app.register_blueprint(auth)
    app.register_blueprint(groups)
    app.register_blueprint(judge)
    app.register_blueprint(problems)
    app.register_blueprint(leaderboard)
    app.register_blueprint(pages)
    # The debug reloader starts the app twice, so only its serving process starts a worker.
    debug_enabled = app.debug or os.environ.get("FLASK_DEBUG") == "1"
    if not app.testing and (
        not debug_enabled or os.environ.get("WERKZEUG_RUN_MAIN") == "true"
    ):
        start_worker(app)
    return app


app = create_app()  


if __name__ == "__main__":
    app.run()
