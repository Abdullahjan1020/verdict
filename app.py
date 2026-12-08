from config import Config
from db import init_app as init_db
from flask import Flask
from flask_jwt_extended import JWTManager
from routes.auth import auth
from routes.pages import pages
from routes.problems import problems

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
    app.register_blueprint(problems)
    app.register_blueprint(pages)
    return app


app = create_app()


if __name__ == "__main__":
    app.run()
