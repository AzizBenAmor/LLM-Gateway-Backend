import uuid

from flask import Blueprint, jsonify, request
from flask_jwt_extended import current_user, jwt_required
from sqlalchemy import tuple_

from app.extensions import db
from app.guards.pipeline import run_guards
from app.guards.token_limit import settle_tokens
from app.models import Conversation, Message

conversations_bp = Blueprint("conversations", __name__)

MESSAGES_PAGE_SIZE = 20


@conversations_bp.get("")
@jwt_required()
def list_conversations():
    """Conversations of the logged-in user, most recently updated first."""
    conversations = db.session.execute(
        db.select(Conversation)
        .filter_by(user_id=current_user.id)
        .order_by(Conversation.updated_at.desc())
    ).scalars()
    return jsonify(
        conversations=[
            {
                "id": str(c.id),
                "title": c.title,
                "created_at": c.created_at.isoformat(),
                "updated_at": c.updated_at.isoformat(),
            }
            for c in conversations
        ]
    )


@conversations_bp.get("/<uuid:conversation_id>/messages")
@jwt_required()
def list_messages(conversation_id: uuid.UUID):
    """Messages of one conversation, 20 at a time, for scroll-up loading.

    Without ?before= it returns the latest 20 messages. With ?before=<message id>
    (the oldest message the client already has) it returns the 20 messages just
    before that one. Pages use the (created_at, id) cursor, not OFFSET, so new
    messages never shift them. Each page is ordered oldest -> newest.
    """
    conversation = db.session.execute(
        db.select(Conversation).filter_by(id=conversation_id, user_id=current_user.id)
    ).scalar_one_or_none()
    if conversation is None:
        # Same answer for "doesn't exist" and "not yours", so IDs can't be probed.
        return jsonify(error="not_found", message="Conversation not found"), 404

    query = db.select(Message).filter_by(conversation_id=conversation.id)

    before = request.args.get("before")
    if before is not None:
        try:
            before_id = uuid.UUID(before)
        except ValueError:
            return jsonify(error="invalid_request", message="before must be a message id"), 400
        cursor = db.session.execute(
            db.select(Message.created_at, Message.id).filter_by(
                id=before_id, conversation_id=conversation.id
            )
        ).one_or_none()
        if cursor is None:
            return jsonify(
                error="invalid_request", message="before is not a message of this conversation"
            ), 400
        query = query.where(tuple_(Message.created_at, Message.id) < tuple_(*cursor))

    # Fetch one extra row to know whether older messages remain.
    rows = db.session.execute(
        query.order_by(Message.created_at.desc(), Message.id.desc()).limit(MESSAGES_PAGE_SIZE + 1)
    ).scalars().all()
    has_more = len(rows) > MESSAGES_PAGE_SIZE
    page = list(reversed(rows[:MESSAGES_PAGE_SIZE]))

    return jsonify(
        messages=[
            {
                "id": str(m.id),
                "input": m.input,
                "output": m.output,
                "provider_id": str(m.provider_id) if m.provider_id else None,
                "status": m.status.name.lower(),
                "created_at": m.created_at.isoformat(),
            }
            for m in page
        ],
        has_more=has_more,
        next_before=str(page[0].id) if has_more else None,
    )


@conversations_bp.post("/messages")
@jwt_required()
def send_message():
    """Send a message to a model. Body: {"alias", "content", "conversation_id"?}.

    Refused requests get their error from app/guards/errors.py or
    app/validators/errors.py, so only requests that passed every guard get here.
    """
    guarded = run_guards(current_user, request.get_json(silent=True))

    # TODO: provider call, saving the message, the logs row, and provider error
    # handling. Until then, give the token reservation back so it isn't kept.
    settle_tokens(guarded.reservation, 0)
    return jsonify(
        error="not_implemented", message="All guards passed; the provider call is not wired yet"
    ), 501
