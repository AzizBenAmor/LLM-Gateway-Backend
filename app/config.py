import os

from dotenv import load_dotenv

load_dotenv()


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
