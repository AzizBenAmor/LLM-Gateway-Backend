import os

from sqlalchemy import CheckConstraint, String
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.enums import ModelAlias
from app.extensions import db
from app.models.base import TimestampMixin, UUIDPrimaryKeyMixin
from app.models.types import IntEnumType

# api_key_name must look like OPENAI_API_KEY, so a provider can only reference
# provider keys and never other secrets such as SECRET_KEY or DATABASE_URL.
API_KEY_NAME_PATTERN = r"^[A-Z][A-Z0-9_]*_API_KEY$"


class Provider(UUIDPrimaryKeyMixin, TimestampMixin, db.Model):
    """An upstream LLM provider reached through a model alias."""

    __tablename__ = "providers"

    # Display name, e.g. "OpenAI GPT-4o mini".
    name: Mapped[str] = mapped_column(String(100), nullable=False, unique=True)
    alias: Mapped[ModelAlias] = mapped_column(IntEnumType(ModelAlias), nullable=False, index=True)
    base_url: Mapped[str] = mapped_column(String(255), nullable=False)

    # Model ID sent to the provider's API, e.g. "openai/gpt-oss-20b".
    model: Mapped[str] = mapped_column(String(100), nullable=False)

    # Name of the environment variable holding the API key (the key itself is never stored).
    api_key_name: Mapped[str] = mapped_column(String(100), nullable=False)

    team_providers = relationship(
        "TeamProvider", back_populates="provider", cascade="all, delete-orphan", passive_deletes=True
    )
    messages = relationship("Message", back_populates="provider", passive_deletes=True)

    __table_args__ = (
        CheckConstraint(f"api_key_name ~ '{API_KEY_NAME_PATTERN}'", name="api_key_name_format"),
    )

    def get_api_key(self) -> str:
        key = os.getenv(self.api_key_name)
        if not key:
            raise RuntimeError(f"Environment variable {self.api_key_name} is not set")
        return key

    def to_dict(self):
        # The resolved API key is deliberately never exposed.
        return {
            "id": str(self.id),
            "name": self.name,
            "alias": self.alias.name.lower(),
            "base_url": self.base_url,
            "model": self.model,
            "api_key_name": self.api_key_name,
            "created_at": self.created_at.isoformat() if self.created_at else None,
            "updated_at": self.updated_at.isoformat() if self.updated_at else None,
        }
