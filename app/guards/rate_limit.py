"""Per-team request limit: at most teams.request_limit_per_minute provider
requests per minute, shared by every user of the team.

Each team has one Redis hash, limiter_<team_id>, holding:
    count  requests made in the current window
    limit  the team's request_limit_per_minute, copied from the database
The hash expires 60 seconds after the window's first request, so the window
resets on its own. The database is read only when a new window starts, so a
changed limit applies from the team's next window.
"""

import uuid
from dataclasses import dataclass

from flask import current_app
from redis.exceptions import RedisError

from app.extensions import db, get_redis
from app.guards.errors import GuardError
from app.models import Team

KEY_PREFIX = "limiter_"
WINDOW_SECONDS = 60

# Atomically counts one request in the team's window.
# ARGV[1] = window length in seconds, ARGV[2] = the team's limit (optional).
#   window exists           -> count + 1
#   no window, limit given  -> start a window with count = 1
#   no window, no limit     -> nil, so the caller loads the limit and calls again
# Returns {count, limit, seconds until the window resets}.
_HIT_SCRIPT = """
if redis.call('EXISTS', KEYS[1]) == 1 then
    local count = redis.call('HINCRBY', KEYS[1], 'count', 1)
    local limit = tonumber(redis.call('HGET', KEYS[1], 'limit'))
    return {count, limit, redis.call('TTL', KEYS[1])}
end
if ARGV[2] == nil then
    return nil
end
redis.call('HSET', KEYS[1], 'count', 1, 'limit', ARGV[2])
redis.call('EXPIRE', KEYS[1], ARGV[1])
return {1, tonumber(ARGV[2]), tonumber(ARGV[1])}
"""


@dataclass(frozen=True)
class RateLimitStatus:
    limit: int
    remaining: int
    # Seconds until the team's window resets.
    reset_in: int


def check_team_rate_limit(team_id: uuid.UUID) -> RateLimitStatus | None:
    """Count one request for `team_id`, or raise GuardError if the team is over its limit.

    Fails open: if Redis is unreachable the request is let through unlimited and
    None is returned. The token-per-minute check still bounds usage.
    """
    key = f"{KEY_PREFIX}{team_id}"
    try:
        hit = get_redis().register_script(_HIT_SCRIPT)
        result = hit(keys=[key], args=[WINDOW_SECONDS])
        if result is None:
            # No window yet: this is the only time the database is read.
            limit = _load_team_limit(team_id)
            result = hit(keys=[key], args=[WINDOW_SECONDS, limit])
    except RedisError:
        current_app.logger.warning(
            "Rate limiter unavailable, letting request for team %s through", team_id, exc_info=True
        )
        return None

    count, limit, reset_in = (int(v) for v in result)
    # TTL can briefly read 0 or below as the key expires.
    reset_in = max(reset_in, 1)

    if count > limit:
        raise GuardError(
            "rate_limited",
            f"Your team has reached its limit of {limit} requests per minute",
            429,
            headers={"Retry-After": str(reset_in)},
        )

    return RateLimitStatus(limit=limit, remaining=limit - count, reset_in=reset_in)


def _load_team_limit(team_id: uuid.UUID) -> int:
    return db.session.execute(
        db.select(Team.request_limit_per_minute).filter_by(id=team_id)
    ).scalar_one()
