"""Seeds the gateway-wide request limits and token prices (a single preferences row)."""

from decimal import Decimal

from app.extensions import db
from app.models import Preference

# Maximum time a single LLM request may take, in seconds.
TIME_LIMIT_SECONDS = 25

# Maximum number of tokens we estimate a model response may use.
MAX_COST_ESTIMATION_TOKENS = 4096

# Internal prices in US dollars per million tokens. Output costs more than
# input because the model generates it one token at a time.
INPUT_PRICE_PER_MILLION = Decimal("2.00")
OUTPUT_PRICE_PER_MILLION = Decimal("8.00")

# Teams are refused once their balance is at or below this, in US dollars.
# One worst-case request (~50k input + 4,096 output tokens) costs about $0.13.
MINIMUM_BUDGET = Decimal("1.00")


def seed_preferences() -> list[str]:
    """Create the preferences row, or reset it to the defaults. Safe to run repeatedly."""
    preference = db.session.execute(db.select(Preference).limit(1)).scalar_one_or_none()
    action = "updated" if preference else "created"
    if preference is None:
        preference = Preference()
        db.session.add(preference)
    preference.time_limit = TIME_LIMIT_SECONDS
    preference.max_cost_estimation = MAX_COST_ESTIMATION_TOKENS
    preference.input_price_per_million = INPUT_PRICE_PER_MILLION
    preference.output_price_per_million = OUTPUT_PRICE_PER_MILLION
    preference.minimum_budget = MINIMUM_BUDGET
    db.session.commit()
    return [
        f"preferences ({action}): time_limit={TIME_LIMIT_SECONDS}s, "
        f"max_cost_estimation={MAX_COST_ESTIMATION_TOKENS} tokens, "
        f"input=${INPUT_PRICE_PER_MILLION}/M, output=${OUTPUT_PRICE_PER_MILLION}/M, "
        f"minimum_budget=${MINIMUM_BUDGET}"
    ]
