import uuid

from sqlalchemy import ForeignKey, Uuid, text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.enums import ProviderStatus
from app.extensions import db
from app.models.base import TimestampMixin
from app.models.types import IntEnumType


class TeamProvider(TimestampMixin, db.Model):
    """Pivot between teams and providers, with the provider's status for that team."""

    __tablename__ = "team_providers"

    team_id: Mapped[uuid.UUID] = mapped_column(
        Uuid, ForeignKey("teams.id", ondelete="CASCADE"), primary_key=True
    )
    provider_id: Mapped[uuid.UUID] = mapped_column(
        Uuid, ForeignKey("providers.id", ondelete="CASCADE"), primary_key=True, index=True
    )
    status: Mapped[ProviderStatus] = mapped_column(
        IntEnumType(ProviderStatus),
        nullable=False,
        default=ProviderStatus.HEALTHY,
        server_default=text(str(int(ProviderStatus.HEALTHY))),
    )

    team = relationship("Team", back_populates="team_providers")
    provider = relationship("Provider", back_populates="team_providers")

    def to_dict(self):
        return {
            "team_id": str(self.team_id),
            "provider_id": str(self.provider_id),
            "status": self.status.name.lower(),
            "created_at": self.created_at.isoformat() if self.created_at else None,
            "updated_at": self.updated_at.isoformat() if self.updated_at else None,
        }
