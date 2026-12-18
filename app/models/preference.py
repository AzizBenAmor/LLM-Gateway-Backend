from decimal import Decimal

from sqlalchemy import CheckConstraint, Integer, Numeric
from sqlalchemy.orm import Mapped, mapped_column

from app.extensions import db
from app.models.base import TimestampMixin, UUIDPrimaryKeyMixin


class Preference(UUIDPrimaryKeyMixin, TimestampMixin, db.Model):
    """Limits and token prices applied to each LLM request."""

    __tablename__ = "preferences"

    # Maximum time allowed for a single request, in seconds.
    time_limit: Mapped[int] = mapped_column(Integer, nullable=False)

    # Maximum estimated number of tokens the model may use to generate a response.
    max_cost_estimation: Mapped[int] = mapped_column(Integer, nullable=False)

    # Price charged per million tokens, in US dollars, for every model.
    # Our own internal prices: the providers' free tiers cost us nothing.
    input_price_per_million: Mapped[Decimal] = mapped_column(Numeric(10, 4), nullable=False)
    output_price_per_million: Mapped[Decimal] = mapped_column(Numeric(10, 4), nullable=False)

    # Lowest team balance, in US dollars, at which requests are still accepted:
    # the budget guard refuses a team once its budget is at or below this.
    # Keeping it above 0 leaves room for the last requests' real cost.
    minimum_budget: Mapped[Decimal] = mapped_column(Numeric(16, 6), nullable=False)

    __table_args__ = (
        CheckConstraint("time_limit > 0", name="time_limit_positive"),
        CheckConstraint("max_cost_estimation > 0", name="max_cost_estimation_positive"),
        CheckConstraint("input_price_per_million >= 0", name="input_price_per_million_non_negative"),
        CheckConstraint(
            "output_price_per_million >= 0", name="output_price_per_million_non_negative"
        ),
    )

    def to_dict(self):
        return {
            "id": str(self.id),
            "time_limit": self.time_limit,
            # the max cost are token estimation, not the cost in money, so it is int
            "max_cost_estimation": self.max_cost_estimation,
            # Sent as strings so no precision is lost to floats.
            "input_price_per_million": str(self.input_price_per_million),
            "output_price_per_million": str(self.output_price_per_million),
            "minimum_budget": str(self.minimum_budget),
            "created_at": self.created_at.isoformat() if self.created_at else None,
            "updated_at": self.updated_at.isoformat() if self.updated_at else None,
        }
