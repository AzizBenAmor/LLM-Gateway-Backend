"""Converts between tokens and US dollars using a price per million tokens.

Input and output tokens have different prices (preferences.input_price_per_million
and preferences.output_price_per_million), so convert each side with its own
price and add the results, e.g.:

    cost = tokens_to_money(prompt_tokens, pref.input_price_per_million) \
         + tokens_to_money(completion_tokens, pref.output_price_per_million)

Money is always Decimal, never float, so no cents are lost to rounding errors.
"""

from decimal import ROUND_FLOOR, ROUND_HALF_UP, Decimal

TOKENS_PER_PRICE_UNIT = 1_000_000

# Precision of logs.cost (Numeric(12, 6)): one millionth of a dollar.
MONEY_PRECISION = Decimal("0.000001")


def tokens_to_money(tokens: int, price_per_million: Decimal) -> Decimal:
    """Cost in dollars of `tokens` tokens, rounded to logs.cost's 6 decimals."""
    if tokens < 0:
        raise ValueError("tokens must not be negative")
    cost = Decimal(tokens) * Decimal(price_per_million) / TOKENS_PER_PRICE_UNIT
    return cost.quantize(MONEY_PRECISION, rounding=ROUND_HALF_UP)


def money_to_tokens(money: Decimal, price_per_million: Decimal) -> int:
    """How many whole tokens `money` dollars can pay for. Rounds down, so it
    never promises a token the money can't cover. No money (or less) means 0.

    Raises ValueError if the price is 0 or less, since free tokens have no limit.
    """
    price = Decimal(price_per_million)
    if price <= 0:
        raise ValueError("price_per_million must be greater than 0")
    if money <= 0:
        return 0
    tokens = Decimal(money) * TOKENS_PER_PRICE_UNIT / price
    return int(tokens.to_integral_value(rounding=ROUND_FLOOR))
