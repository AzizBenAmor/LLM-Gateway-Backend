from flask import Blueprint, jsonify
from redis.exceptions import RedisError
from sqlalchemy import text
from sqlalchemy.exc import SQLAlchemyError

from app.extensions import db, get_redis

health_bp = Blueprint("health", __name__)


@health_bp.get("/health")
def health():
    """Reports whether the app can reach Postgres and Redis. 503 if either is down."""
    checks = {}

    try:
        db.session.execute(text("SELECT 1"))
        checks["database"] = "ok"
    except SQLAlchemyError:
        db.session.rollback()
        checks["database"] = "unavailable"

    try:
        get_redis().ping()
        checks["redis"] = "ok"
    except RedisError:
        checks["redis"] = "unavailable"

    healthy = all(status == "ok" for status in checks.values())
    return jsonify(status="ok" if healthy else "degraded", checks=checks), 200 if healthy else 503
