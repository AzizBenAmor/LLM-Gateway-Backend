"""Seeds demo teams, each with 2 users whose password is "password"."""

from decimal import Decimal

from app.extensions import db
from app.models import Team, User

SEED_PASSWORD = "password"
USERS_PER_TEAM = 2

TEAMS = [
    {"name": "Engineering", "budget": Decimal("1000.00"), "request_limit_per_minute": 120, "token_per_minute": 200_000},
    {"name": "Research", "budget": Decimal("500.00"), "request_limit_per_minute": 60, "token_per_minute": 100_000},
    {"name": "Product", "budget": Decimal("250.00"), "request_limit_per_minute": 30, "token_per_minute": 50_000},
    {"name": "Marketing", "budget": Decimal("100.00"), "request_limit_per_minute": 15, "token_per_minute": 20_000},
]


def seed_teams() -> list[str]:
    """Create or update the demo teams and their users. Safe to run repeatedly."""
    report = []
    for data in TEAMS:
        team = db.session.execute(db.select(Team).filter_by(name=data["name"])).scalar_one_or_none()
        action = "updated" if team else "created"
        if team is None:
            team = Team(name=data["name"])
            db.session.add(team)
        team.budget = data["budget"]
        team.request_limit_per_minute = data["request_limit_per_minute"]
        team.token_per_minute = data["token_per_minute"]
        report.append(f"team {team.name} ({action}): budget ${team.budget}")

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
