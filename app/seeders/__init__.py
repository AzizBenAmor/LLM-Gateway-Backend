"""`flask seed ...` commands that fill the database with development data.

    flask seed all            # everything below, in this order
    flask seed preferences    # request limits and token prices
    flask seed teams          # 4 teams, 2 users each (password: "password")
    flask seed providers      # Groq + Gemini, linked to every team (run after teams)

Every seeder creates missing rows and resets existing ones, so it is safe to rerun.
Seeding is refused outside debug mode (it creates users with a known password)
unless --force is given.
"""

import click
from flask import current_app
from flask.cli import AppGroup

from app.seeders.preferences import seed_preferences
from app.seeders.providers import seed_providers
from app.seeders.teams import seed_teams

seed_cli = AppGroup("seed", help="Fill the database with development data.")

force_option = click.option(
    "--force", is_flag=True, help="Seed even when the app is not in debug mode."
)


def _run(*seeders, force: bool) -> None:
    if not current_app.debug and not force:
        raise click.ClickException(
            "Refusing to seed outside debug mode (seeded users have a known password). "
            "Use --force if you really mean it."
        )
    for seeder in seeders:
        for line in seeder():
            click.echo(line)


@seed_cli.command("all")
@force_option
def seed_all(force):
    """Run every seeder."""
    # Providers last: they get linked to the teams.
    _run(seed_preferences, seed_teams, seed_providers, force=force)


@seed_cli.command("teams")
@force_option
def seed_teams_command(force):
    """Seed 4 teams with 2 users each."""
    _run(seed_teams, force=force)


@seed_cli.command("providers")
@force_option
def seed_providers_command(force):
    """Seed the Groq and Gemini providers and link them to every team."""
    _run(seed_providers, force=force)


@seed_cli.command("preferences")
@force_option
def seed_preferences_command(force):
    """Seed the request limits and token prices."""
    _run(seed_preferences, force=force)
