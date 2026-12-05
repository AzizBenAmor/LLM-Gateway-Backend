from flask import Flask
from flask_cors import CORS

from app.config import Config
from app.extensions import db, migrate


def create_app(config_class=Config):
    app = Flask(__name__)
    app.config.from_object(config_class)

    CORS(app)
    db.init_app(app)

    from app import models  # noqa: F401  (register models for migrations)
    migrate.init_app(app, db)

    from app.routes import register_routes
    register_routes(app)

    return app
