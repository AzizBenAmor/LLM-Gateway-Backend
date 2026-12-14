from flask import Flask
from flask_cors import CORS

from app.config import DEV_JWT_SECRET_KEY, Config
from app.extensions import db, init_redis, jwt, migrate


def create_app(config_class=Config):
    app = Flask(__name__)
    app.config.from_object(config_class)

    if not app.debug and app.config["JWT_SECRET_KEY"] == DEV_JWT_SECRET_KEY:
        raise RuntimeError("JWT_SECRET_KEY must be set outside debug mode")

    CORS(app)
    db.init_app(app)
    init_redis(app)
    jwt.init_app(app)

    from app import models  # noqa: F401  (register models for migrations)
    from app import auth  # noqa: F401  (register JWT callbacks)
    migrate.init_app(app, db)

    from app.routes import register_routes
    register_routes(app)

    from app.validators.errors import register_validation_error_handler
    register_validation_error_handler(app)

    from app.guards.errors import register_guard_error_handler
    register_guard_error_handler(app)

    from app.seeders import seed_cli
    app.cli.add_command(seed_cli)

    return app
