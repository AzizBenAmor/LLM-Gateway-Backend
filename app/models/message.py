import uuid

from sqlalchemy import CheckConstraint, ForeignKey, Index, Integer, Text, Uuid, text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.enums import MessageStatus
from app.extensions import db
from app.models.base import TimestampMixin, UUIDPrimaryKeyMixin
from app.models.types import IntEnumType


class Message(UUIDPrimaryKeyMixin, TimestampMixin, db.Model):
    """One exchange in a conversation: the user's input and the model's output,
    with how the provider handled it."""

    __tablename__ = "messages"

    # Indexed together with (created_at, id) below, for scroll pagination.
    conversation_id: Mapped[uuid.UUID] = mapped_column(
        Uuid, ForeignKey("conversations.id", ondelete="CASCADE"), nullable=False
    )
    # What the user sent.
    input: Mapped[str] = mapped_column(Text, nullable=False)
    # The model's reply. Empty when the request failed.
    output: Mapped[str | None] = mapped_column(Text, nullable=True)

    # Provider that produced the reply. Empty if no provider was reached, and set
    # to NULL if the provider is deleted so the message history is kept.
    provider_id: Mapped[uuid.UUID | None] = mapped_column(
        Uuid, ForeignKey("providers.id", ondelete="SET NULL"), nullable=True, index=True
    )

    token_count: Mapped[int] = mapped_column(
        Integer, nullable=False, default=0, server_default=text("0")
    )

    # Time the provider took to answer, in milliseconds. Empty if it never answered.
    response_time: Mapped[int | None] = mapped_column(Integer, nullable=True)

    # Number of provider calls made, including retries.
    attempts_count: Mapped[int] = mapped_column(
        Integer, nullable=False, default=1, server_default=text("1")
    )

    status: Mapped[MessageStatus] = mapped_column(
        IntEnumType(MessageStatus),
        nullable=False,
        default=MessageStatus.SUCCEEDED,
        server_default=text(str(int(MessageStatus.SUCCEEDED))),
    )

    conversation = relationship("Conversation", back_populates="messages")
    provider = relationship("Provider", back_populates="messages")

    __table_args__ = (
        CheckConstraint("token_count >= 0", name="token_count_non_negative"),
        CheckConstraint("response_time >= 0", name="response_time_non_negative"),
        CheckConstraint("attempts_count >= 1", name="attempts_count_positive"),
        # Serves "messages of conversation X before cursor (created_at, id)".
        Index("ix_messages_conversation_id_created_at_id", "conversation_id", "created_at", "id"),
    )

    def to_dict(self):
        return {
            "id": str(self.id),
            "conversation_id": str(self.conversation_id),
            "input": self.input,
            "output": self.output,
            "provider_id": str(self.provider_id) if self.provider_id else None,
            "token_count": self.token_count,
            "response_time": self.response_time,
            "attempts_count": self.attempts_count,
            "status": self.status.name.lower(),
            "created_at": self.created_at.isoformat() if self.created_at else None,
            "updated_at": self.updated_at.isoformat() if self.updated_at else None,
        }
