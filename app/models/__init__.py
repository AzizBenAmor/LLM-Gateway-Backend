# Import every model here so Flask-Migrate can detect it.
from app.models.preference import Preference
from app.models.team import Team
from app.models.user import User

__all__ = ["Preference", "Team", "User"]
