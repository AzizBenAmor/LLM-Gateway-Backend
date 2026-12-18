import uuid
from datetime import datetime
from decimal import Decimal

from sqlalchemy import CheckConstraint, DateTime, ForeignKey, Numeric, Text, Uuid, func
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.extensions import db
from app.models.base import UUIDPrimaryKeyMixin


class Transaction(UUIDPrimaryKeyMixin, db.Model):
    """Money added to a team's budget (a top-up).

    Inserting a row adds `amount` to teams.budget (see app/models/events.py).
    Rows are never edited, so there is no updated_at. team_id is SET NULL on
    delete so the payment history survives a deleted team.
    """

    __tablename__ = "transactions"

    team_id: Mapped[uuid.UUID | None] = mapped_column(
        Uuid, ForeignKey("teams.id", ondelete="SET NULL"), nullable=True, index=True
    )

    # Money added, in US dollars. Same precision as teams.budget.
    amount: Mapped[Decimal] = mapped_column(Numeric(16, 6), nullable=False)

    # Why the money was added, e.g. "Initial budget" or "Monthly top-up".
    description: Mapped[str | None] = mapped_column(Text, nullable=True)

    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), nullable=False
    )

    team = relationship("Team")

    __table_args__ = (CheckConstraint("amount > 0", name="amount_positive"),)

    def to_dict(self):
        return {
            "id": str(self.id),
            "team_id": str(self.team_id) if self.team_id else None,
            # Sent as a string so no precision is lost to floats.
            "amount": str(self.amount),
            "description": self.description,
            "created_at": self.created_at.isoformat() if self.created_at else None,
        }
