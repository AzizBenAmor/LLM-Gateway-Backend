"""Seeds the free LLM providers (Groq + Gemini) and links them to every team.

Only the env var *name* of each API key is stored; the keys live in .env.
Model IDs were checked against the providers' model docs on 2026-12-07.
Free catalogs change often, so update them here if a model disappears.
"""

from app.enums import ModelAlias, ProviderStatus
from app.extensions import db
from app.models import Provider, Team, TeamProvider

GROQ_BASE_URL = "https://api.groq.com/openai/v1"
GEMINI_BASE_URL = "https://generativelanguage.googleapis.com/v1beta/openai"

PROVIDERS = [
    {"name": "Groq GPT-OSS 20B", "alias": ModelAlias.FAST, "base_url": GROQ_BASE_URL,
     "model": "openai/gpt-oss-20b", "api_key_name": "GROQ_API_KEY"},
    {"name": "Groq GPT-OSS 120B", "alias": ModelAlias.SMART, "base_url": GROQ_BASE_URL,
     "model": "openai/gpt-oss-120b", "api_key_name": "GROQ_API_KEY"},
    {"name": "Gemini 3.5 Flash-Lite", "alias": ModelAlias.FAST, "base_url": GEMINI_BASE_URL,
     "model": "gemini-3.5-flash-lite", "api_key_name": "GEMINI_API_KEY"},
    {"name": "Gemini 3.8 Flash", "alias": ModelAlias.SMART, "base_url": GEMINI_BASE_URL,
     "model": "gemini-3.8-flash", "api_key_name": "GEMINI_API_KEY"},
]


def seed_providers() -> list[str]:
    """Create or update the providers and link each one to every team. Safe to rerun."""
    report = []
    providers = []
    for data in PROVIDERS:
        provider = db.session.execute(
            db.select(Provider).filter_by(name=data["name"])
        ).scalar_one_or_none()
        action = "updated" if provider else "created"
        if provider is None:
            provider = Provider(name=data["name"])
            db.session.add(provider)
        provider.alias = data["alias"]
        provider.base_url = data["base_url"]
        provider.model = data["model"]
        provider.api_key_name = data["api_key_name"]
        providers.append(provider)
        report.append(f"provider {provider.name} ({action}): {provider.alias.name.lower()} -> {provider.model}")
    db.session.flush()

    # Existing links keep their status; only missing ones are created.
    teams = db.session.execute(db.select(Team)).scalars().all()
    linked = 0
    for team in teams:
        for provider in providers:
            if db.session.get(TeamProvider, (team.id, provider.id)) is None:
                db.session.add(
                    TeamProvider(team_id=team.id, provider_id=provider.id, status=ProviderStatus.HEALTHY)
                )
                linked += 1
    report.append(f"team_providers: {linked} new link(s) across {len(teams)} team(s)")

    db.session.commit()
    return report
