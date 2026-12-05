# Import every model here so Flask-Migrate can detect it.
from app.models.preference import Preference
from app.models.provider import Provider
from app.models.team import Team
from app.models.team_provider import TeamProvider
from app.models.user import User

__all__ = ["Preference", "Provider", "Team", "TeamProvider", "User"]
