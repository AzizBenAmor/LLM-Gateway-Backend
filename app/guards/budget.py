"""Team budget check: refuses a team whose balance (teams.budget) is at or
below preferences.minimum_budget, before anything else is spent on the request.

Both values are read straight from the database on every request, so the
check is always exact. The columns are selected directly (not the Team
object), because a loaded Team keeps an old budget in memory after
app/models/events.py changed it in the database.
"""

import uuid
from decimal import Decimal

from app.extensions import db
from app.guards.errors import GuardError
from app.models import Preference, Team


def check_team_budget(team_id: uuid.UUID) -> Decimal:
    """Return the team's current balance, or raise GuardError (402) if it has no budget left."""
    balance = db.session.execute(db.select(Team.budget).filter_by(id=team_id)).scalar_one()
    minimum = db.session.execute(db.select(Preference.minimum_budget).limit(1)).scalar_one()

    if balance <= minimum:
        raise GuardError("budget_exceeded", "Your team has no budget left", 402)

    return balance
