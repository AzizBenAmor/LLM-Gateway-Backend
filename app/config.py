import os
from datetime import timedelta

from dotenv import load_dotenv

load_dotenv()

DEV_JWT_SECRET_KEY = "dev-only-jwt-secret-change-me-in-production"


def _sqlalchemy_url(url: str) -> str:
    # Use the psycopg (v3) driver for plain postgresql:// URLs.
    if url.startswith("postgresql://"):
        return url.replace("postgresql://", "postgresql+psycopg://", 1)
    return url


class Config:
    SECRET_KEY = os.getenv("SECRET_KEY", "dev-secret-change-me")
    DEBUG = os.getenv("FLASK_DEBUG", "0") == "1"

    SQLALCHEMY_DATABASE_URI = _sqlalchemy_url(
        os.getenv(
            "DATABASE_URL",
            "postgresql://llm_gateway:llm_gateway@localhost:5432/llm_gateway",
        )
    )
    SQLALCHEMY_TRACK_MODIFICATIONS = False
    SQLALCHEMY_ENGINE_OPTIONS = {"pool_pre_ping": True}

    REDIS_URL = os.getenv("REDIS_URL", "redis://localhost:6379/0")
    # Seconds to wait when connecting to / reading from Redis. Every guarded
    # request touches Redis, so a stuck Redis must fail fast instead of hanging.
    REDIS_TIMEOUT = float(os.getenv("REDIS_TIMEOUT", "2"))

    # JWT: short-lived access tokens, longer refresh tokens, sent as
    # "Authorization: Bearer <token>". Revoked tokens are kept in Redis.
    # The fallback is for local development only; create_app refuses it outside debug.
    JWT_SECRET_KEY = os.getenv("JWT_SECRET_KEY", DEV_JWT_SECRET_KEY)
    JWT_TOKEN_LOCATION = ["headers"]
    JWT_ACCESS_TOKEN_EXPIRES = timedelta(
        minutes=int(os.getenv("JWT_ACCESS_TOKEN_MINUTES", "15"))
    )
    JWT_REFRESH_TOKEN_EXPIRES = timedelta(days=int(os.getenv("JWT_REFRESH_TOKEN_DAYS", "30")))
