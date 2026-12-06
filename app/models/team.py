from decimal import Decimal

from sqlalchemy import CheckConstraint, Integer, Numeric, String
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.extensions import db
from app.models.base import TimestampMixin, UUIDPrimaryKeyMixin


class Team(UUIDPrimaryKeyMixin, TimestampMixin, db.Model):
    """A team using the gateway, with its budget and rate limits."""

    __tablename__ = "teams"

    name: Mapped[str] = mapped_column(String(100), nullable=False, unique=True)

    # Spending budget allocated to the team, in US dollars.
    budget: Mapped[Decimal] = mapped_column(Numeric(12, 2), nullable=False)

    # Maximum number of requests the team may send per minute.
    request_limit_per_minute: Mapped[int] = mapped_column(Integer, nullable=False)

    # Maximum number of tokens the team may use per minute.
    token_per_minute: Mapped[int] = mapped_column(Integer, nullable=False)

    users = relationship("User", back_populates="team")
    team_providers = relationship(
        "TeamProvider", back_populates="team", cascade="all, delete-orphan", passive_deletes=True
    )

    __table_args__ = (
        CheckConstraint("budget >= 0", name="budget_non_negative"),
        CheckConstraint("request_limit_per_minute > 0", name="request_limit_per_minute_positive"),
        CheckConstraint("token_per_minute > 0", name="token_per_minute_positive"),
    )

    def to_dict(self):
        return {
            "id": str(self.id),
            "name": self.name,
            # Sent as a string so no precision is lost to floats.
            "budget": str(self.budget),
            "request_limit_per_minute": self.request_limit_per_minute,
            "token_per_minute": self.token_per_minute,
            "created_at": self.created_at.isoformat() if self.created_at else None,
            "updated_at": self.updated_at.isoformat() if self.updated_at else None,
        }
