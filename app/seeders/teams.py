"""Seeds demo teams, each with 2 users whose password is "password"."""

from decimal import Decimal

from app.extensions import db
from app.models import Team, Transaction, User

SEED_PASSWORD = "password"
USERS_PER_TEAM = 2

# initial_budget is given once, as a top-up transaction, when the team is created.
TEAMS = [
    {"name": "Engineering", "initial_budget": Decimal("1000.00"), "request_limit_per_minute": 120, "token_per_minute": 200_000},
    {"name": "Research", "initial_budget": Decimal("500.00"), "request_limit_per_minute": 60, "token_per_minute": 100_000},
    {"name": "Product", "initial_budget": Decimal("250.00"), "request_limit_per_minute": 30, "token_per_minute": 50_000},
    {"name": "Marketing", "initial_budget": Decimal("100.00"), "request_limit_per_minute": 15, "token_per_minute": 20_000},
]


def seed_teams() -> list[str]:
    """Create or update the demo teams and their users. Safe to run repeatedly.

    An existing team's budget is never touched: it is a live balance, and
    rerunning the seeder must not reset what a team has spent.
    """
    report = []
    for data in TEAMS:
        team = db.session.execute(db.select(Team).filter_by(name=data["name"])).scalar_one_or_none()
        if team is None:
            # Start at 0; the top-up transaction raises it (app/models/events.py).
            team = Team(name=data["name"], budget=Decimal("0"))
            db.session.add(team)
            db.session.add(
                Transaction(team=team, amount=data["initial_budget"], description="Initial budget")
            )
            report.append(f"team {team.name} (created): initial budget ${data['initial_budget']}")
        else:
            report.append(f"team {team.name} (updated): budget left unchanged")
        team.request_limit_per_minute = data["request_limit_per_minute"]
        team.token_per_minute = data["token_per_minute"]

        slug = data["name"].lower()
        for i in range(1, USERS_PER_TEAM + 1):
            username = f"{slug}_user{i}"
            user = db.session.execute(db.select(User).filter_by(username=username)).scalar_one_or_none()
            action = "updated" if user else "created"
            if user is None:
                user = User(username=username)
                db.session.add(user)
            user.team = team
            user.name = f"{data['name']} User {i}"
            user.set_password(SEED_PASSWORD)
            report.append(f"  user {username} ({action})")

    db.session.commit()
    return report
