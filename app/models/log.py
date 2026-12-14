import uuid
from datetime import datetime
from decimal import Decimal

from sqlalchemy import (
    CheckConstraint,
    DateTime,
    ForeignKey,
    Index,
    Integer,
    Numeric,
    SmallInteger,
    Text,
    Uuid,
    func,
    text,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.enums import ErrorSeverity, LogStatus, ModelAlias
from app.extensions import db
from app.models.base import UUIDPrimaryKeyMixin
from app.models.types import IntEnumType


class Log(UUIDPrimaryKeyMixin, db.Model):
    """One row per gateway request, used for auditing, usage and billing.

    Rows are never edited, so there is no updated_at. Every foreign key is
    SET NULL on delete so spending history survives deleted teams, users,
    messages and providers.
    """

    __tablename__ = "logs"

    team_id: Mapped[uuid.UUID | None] = mapped_column(
        Uuid, ForeignKey("teams.id", ondelete="SET NULL"), nullable=True
    )
    user_id: Mapped[uuid.UUID | None] = mapped_column(
        Uuid, ForeignKey("users.id", ondelete="SET NULL"), nullable=True, index=True
    )
    message_id: Mapped[uuid.UUID | None] = mapped_column(
        Uuid, ForeignKey("messages.id", ondelete="SET NULL"), nullable=True, index=True
    )
    # Provider that served the request.
    provider_id: Mapped[uuid.UUID | None] = mapped_column(
        Uuid, ForeignKey("providers.id", ondelete="SET NULL"), nullable=True, index=True
    )

    # Alias the client asked for.
    alias: Mapped[ModelAlias] = mapped_column(IntEnumType(ModelAlias), nullable=False)

    prompt_tokens: Mapped[int] = mapped_column(
        Integer, nullable=False, default=0, server_default=text("0")
    )
    completion_tokens: Mapped[int] = mapped_column(
        Integer, nullable=False, default=0, server_default=text("0")
    )

    # Cost of the request in US dollars, fixed at request time.
    cost: Mapped[Decimal] = mapped_column(
        Numeric(12, 6), nullable=False, default=Decimal("0"), server_default=text("0")
    )

    # Total time to answer the request, in milliseconds.
    latency_ms: Mapped[int | None] = mapped_column(Integer, nullable=True)

    status: Mapped[LogStatus] = mapped_column(IntEnumType(LogStatus), nullable=False)
    # HTTP status returned by the provider, e.g. 429 or 500. Empty on TIMEOUT,
    # since no response arrived.
    http_status: Mapped[int | None] = mapped_column(SmallInteger, nullable=True)
    # Internal detail of what went wrong; never shown to the client.
    error_message: Mapped[str | None] = mapped_column(Text, nullable=True)
    # Message the gateway sent back to the client for this request.
    returned_message: Mapped[str | None] = mapped_column(Text, nullable=True)
    # How serious the failure is. Empty on SUCCEEDED.
    severity: Mapped[ErrorSeverity | None] = mapped_column(
        IntEnumType(ErrorSeverity), nullable=True, index=True
    )

    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), nullable=False
    )

    team = relationship("Team")
    user = relationship("User")
    message = relationship("Message")
    provider = relationship("Provider")

    __table_args__ = (
        CheckConstraint("prompt_tokens >= 0", name="prompt_tokens_non_negative"),
        CheckConstraint("completion_tokens >= 0", name="completion_tokens_non_negative"),
        CheckConstraint("cost >= 0", name="cost_non_negative"),
        CheckConstraint("latency_ms >= 0", name="latency_ms_non_negative"),
        # Serves "spend / usage of team X over a time range".
        Index("ix_logs_team_id_created_at", "team_id", "created_at"),
    )

    def to_dict(self):
        return {
            "id": str(self.id),
            "team_id": str(self.team_id) if self.team_id else None,
            "user_id": str(self.user_id) if self.user_id else None,
            "message_id": str(self.message_id) if self.message_id else None,
            "provider_id": str(self.provider_id) if self.provider_id else None,
            "alias": self.alias.name.lower(),
            "prompt_tokens": self.prompt_tokens,
            "completion_tokens": self.completion_tokens,
            # Sent as a string so no precision is lost to floats.
            "cost": str(self.cost),
            "latency_ms": self.latency_ms,
            "status": self.status.name.lower(),
            "http_status": self.http_status,
            "error_message": self.error_message,
            "returned_message": self.returned_message,
            "severity": self.severity.name.lower() if self.severity else None,
            "created_at": self.created_at.isoformat() if self.created_at else None,
        }
