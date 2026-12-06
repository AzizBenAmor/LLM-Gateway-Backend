# Import every model here so Flask-Migrate can detect it.
from app.models.conversation import Conversation
from app.models.message import Message
from app.models.preference import Preference
from app.models.provider import Provider
from app.models.team import Team
from app.models.team_provider import TeamProvider
from app.models.user import User

__all__ = ["Conversation", "Message", "Preference", "Provider", "Team", "TeamProvider", "User"]
