"""Runs every check a send-message request must pass before a provider is called.

Order (cheapest and most fundamental first):
    1. request validation      -> 400 invalid_request
    2. conversation ownership  -> 404 not_found
    3. team budget             -> 402 budget_exceeded
    4. team request limit      -> 429 rate_limited
    5. team token limit        -> 429 token_limit_exceeded (reserves the estimate)

Each step raises on refusal, so later steps never run for a refused request.
Step 5 reserves tokens: whoever calls run_guards must settle that reservation
(settle_tokens) once the provider call is over, whatever its outcome.
"""

import uuid
from dataclasses import dataclass
from decimal import Decimal

from app.extensions import db
from app.guards.budget import check_team_budget
from app.guards.errors import GuardError
from app.guards.rate_limit import RateLimitStatus, check_team_rate_limit
from app.guards.token_limit import TokenReservation, reserve_tokens
from app.models import Conversation, User
from app.validators.messages import SendMessageRequest, validate_send_message


@dataclass(frozen=True)
class GuardedRequest:
    """Everything the guards produced, for the provider call that follows."""

    payload: SendMessageRequest
    # None when the message starts a new conversation.
    conversation: Conversation | None
    # Team balance before this request, in US dollars.
    balance: Decimal
    # None when Redis was unreachable and the limiters let the request through.
    rate_limit: RateLimitStatus | None
    reservation: TokenReservation | None


def run_guards(user: User, body) -> GuardedRequest:
    """Run every check in order and return the results, or raise on the first refusal."""
    payload = validate_send_message(body)
    conversation = _load_own_conversation(user, payload.conversation_id)
    balance = check_team_budget(user.team_id)
    rate_limit = check_team_rate_limit(user.team_id)
    reservation = reserve_tokens(user.team_id)
    return GuardedRequest(
        payload=payload,
        conversation=conversation,
        balance=balance,
        rate_limit=rate_limit,
        reservation=reservation,
    )


def _load_own_conversation(user: User, conversation_id: uuid.UUID | None) -> Conversation | None:
    if conversation_id is None:
        return None
    conversation = db.session.execute(
        db.select(Conversation).filter_by(id=conversation_id, user_id=user.id)
    ).scalar_one_or_none()
    if conversation is None:
        # Same answer for "doesn't exist" and "not yours", so IDs can't be probed.
        raise GuardError("not_found", "Conversation not found", 404)
    return conversation
