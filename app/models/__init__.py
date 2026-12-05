# Import every model here so Flask-Migrate can detect it.
from app.models.preference import Preference
from app.models.team import Team

__all__ = ["Preference", "Team"]
