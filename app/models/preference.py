from sqlalchemy import CheckConstraint, Integer
from sqlalchemy.orm import Mapped, mapped_column

from app.extensions import db
from app.models.base import TimestampMixin, UUIDPrimaryKeyMixin


class Preference(UUIDPrimaryKeyMixin, TimestampMixin, db.Model):
    """Limits applied to each LLM request."""

    __tablename__ = "preferences"

    # Maximum time allowed for a single request, in seconds.
    time_limit: Mapped[int] = mapped_column(Integer, nullable=False)

    # Maximum estimated number of tokens the model may use to generate a response.
    max_cost_estimation: Mapped[int] = mapped_column(Integer, nullable=False)

    __table_args__ = (
        CheckConstraint("time_limit > 0", name="time_limit_positive"),
        CheckConstraint("max_cost_estimation > 0", name="max_cost_estimation_positive"),
    )

    def to_dict(self):
        return {
            "id": str(self.id),
            "time_limit": self.time_limit,
            "max_cost_estimation": self.max_cost_estimation,
            "created_at": self.created_at.isoformat() if self.created_at else None,
            "updated_at": self.updated_at.isoformat() if self.updated_at else None,
        }
