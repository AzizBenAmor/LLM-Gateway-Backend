"""Per-team token limit: at most teams.token_per_minute tokens per minute,
shared by every user of the team.

Each team has one Redis hash, token_<team_id>, holding:
    count     tokens used (or reserved) in the current window
    limit     the team's token_per_minute, copied from the database
    estimate  preferences.max_cost_estimation, the tokens reserved per request
    window    an id for this window, so a late correction can't touch the next one
The hash expires 60 seconds after the window's first request. The database is
read only when a new window starts.

The real token count is only known once the provider answers, so a request
goes through two steps:
    1. reserve_tokens()  before the provider call: adds the estimate to count,
                         or refuses the request if that would exceed the limit.
    2. settle_tokens()   after the answer: count = count - estimate + real tokens.
"""

import uuid
from dataclasses import dataclass

from flask import current_app
from redis.exceptions import RedisError

from app.extensions import db, get_redis
from app.guards.errors import GuardError
from app.models import Preference, Team

KEY_PREFIX = "token_"
WINDOW_SECONDS = 60

# Reserves tokens in the team's window.
# ARGV[1] = window length in seconds, ARGV[2] = extra tokens to reserve on top
# of the estimate, ARGV[3..5] = limit, estimate, window id (only to start a window).
#   no window, no ARGV[3]  -> nil, so the caller loads the values and calls again
#   would exceed the limit -> {0, ...} and nothing is reserved
#   otherwise              -> {1, ...} and count grows by the reserved tokens
# Returns {allowed, count, limit, reserved, seconds until reset, window id}.
_RESERVE_SCRIPT = """
if redis.call('EXISTS', KEYS[1]) == 0 then
    if ARGV[3] == nil then
        return nil
    end
    redis.call('HSET', KEYS[1], 'count', 0, 'limit', ARGV[3], 'estimate', ARGV[4], 'window', ARGV[5])
    redis.call('EXPIRE', KEYS[1], ARGV[1])
end
local values = redis.call('HMGET', KEYS[1], 'count', 'limit', 'estimate', 'window')
local count = tonumber(values[1])
local limit = tonumber(values[2])
local reserved = tonumber(values[3]) + tonumber(ARGV[2])
local ttl = redis.call('TTL', KEYS[1])
if count + reserved > limit then
    return {0, count, limit, reserved, ttl, values[4]}
end
count = redis.call('HINCRBY', KEYS[1], 'count', reserved)
return {1, count, limit, reserved, ttl, values[4]}
"""

# Replaces a reservation with the real count, only in the window that made it.
# ARGV[1] = window id, ARGV[2] = real tokens - reserved tokens.
# Returns the new count, or nil if that window has already expired.
_SETTLE_SCRIPT = """
if redis.call('HGET', KEYS[1], 'window') == ARGV[1] then
    return redis.call('HINCRBY', KEYS[1], 'count', ARGV[2])
end
return nil
"""


@dataclass(frozen=True)
class TokenReservation:
    team_id: uuid.UUID
    # Window the tokens were reserved in.
    window: str
    # Tokens added to the count for this request.
    reserved: int
    limit: int
    remaining: int
    # Seconds until the team's window resets.
    reset_in: int


def reserve_tokens(team_id: uuid.UUID, extra_tokens: int = 0) -> TokenReservation | None:
    """Reserve the estimated tokens of one request for `team_id`, before calling the provider.

    Reserves preferences.max_cost_estimation, plus `extra_tokens` (e.g. an
    estimate of the prompt's size, once there is a tokenizer).
    Raises GuardError (429) if the reservation would put the team over its limit.

    Fails open: if Redis is unreachable the request is let through and None is
    returned; settle_tokens(None, ...) then does nothing.
    """
    key = f"{KEY_PREFIX}{team_id}"
    try:
        reserve = get_redis().register_script(_RESERVE_SCRIPT)
        result = reserve(keys=[key], args=[WINDOW_SECONDS, extra_tokens])
        if result is None:
            # No window yet: this is the only time the database is read.
            limit, estimate = _load_limit_and_estimate(team_id)
            result = reserve(
                keys=[key],
                args=[WINDOW_SECONDS, extra_tokens, limit, estimate, uuid.uuid4().hex],
            )
    except RedisError:
        current_app.logger.warning(
            "Token limiter unavailable, letting request for team %s through", team_id, exc_info=True
        )
        return None

    allowed, count, limit, reserved, reset_in = (int(v) for v in result[:5])
    window = result[5]
    # TTL can briefly read 0 or below as the key expires.
    reset_in = max(reset_in, 1)

    if not allowed:
        raise GuardError(
            "token_limit_exceeded",
            f"Your team has reached its limit of {limit} tokens per minute",
            429,
            headers={"Retry-After": str(reset_in)},
        )

    return TokenReservation(
        team_id=team_id,
        window=window,
        reserved=reserved,
        limit=limit,
        remaining=limit - count,
        reset_in=reset_in,
    )


def settle_tokens(reservation: TokenReservation | None, real_tokens: int) -> None:
    """Replace a reservation's estimate with the real token count from the provider.

    `real_tokens` is prompt_tokens + completion_tokens from the provider's usage.
    Pass 0 when the provider call failed before using anything, to give the
    reservation back. If the window has already expired, nothing is changed.
    Redis errors are logged and ignored: the request is already done.
    """
    if reservation is None:
        return
    key = f"{KEY_PREFIX}{reservation.team_id}"
    try:
        settle = get_redis().register_script(_SETTLE_SCRIPT)
        settle(keys=[key], args=[reservation.window, real_tokens - reservation.reserved])
    except RedisError:
        current_app.logger.warning(
            "Token limiter unavailable, could not settle tokens for team %s",
            reservation.team_id,
            exc_info=True,
        )


def _load_limit_and_estimate(team_id: uuid.UUID) -> tuple[int, int]:
    limit = db.session.execute(
        db.select(Team.token_per_minute).filter_by(id=team_id)
    ).scalar_one()
    estimate = db.session.execute(
        db.select(Preference.max_cost_estimation).limit(1)
    ).scalar_one()
    return limit, estimate
