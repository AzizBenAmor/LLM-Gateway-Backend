import uuid
from dataclasses import dataclass

from app.enums import ModelAlias
from app.validators.errors import ValidationError

# Longest user message accepted, in characters (roughly 8k tokens).
MAX_CONTENT_LENGTH = 32_000

ALLOWED_ALIASES = {alias.name.lower(): alias for alias in ModelAlias}


@dataclass(frozen=True)
class SendMessageRequest:
    alias: ModelAlias
    content: str
    # None means "start a new conversation".
    conversation_id: uuid.UUID | None


def validate_send_message(data) -> SendMessageRequest:
    """Check a send-message body and return it typed, or raise ValidationError.

    Every field is checked so the client gets all problems in one response.
    Unknown fields are ignored. Only the body's shape is checked here; whether
    the conversation exists and belongs to the user is checked by the route.
    """
    if not isinstance(data, dict):
        raise ValidationError({"body": "must be a JSON object"})

    errors: dict[str, str] = {}

    alias = data.get("alias")
    if alias is None:
        errors["alias"] = "is required"
    elif not isinstance(alias, str) or alias not in ALLOWED_ALIASES:
        errors["alias"] = f"must be one of: {', '.join(ALLOWED_ALIASES)}"

    content = data.get("content")
    if content is None:
        errors["content"] = "is required"
    elif not isinstance(content, str):
        errors["content"] = "must be a string"
    elif not content.strip():
        errors["content"] = "must not be empty"
    elif len(content) > MAX_CONTENT_LENGTH:
        errors["content"] = f"must be at most {MAX_CONTENT_LENGTH} characters"

    conversation_id = data.get("conversation_id")
    if conversation_id is not None:
        try:
            conversation_id = uuid.UUID(conversation_id)
        except (ValueError, TypeError, AttributeError):
            errors["conversation_id"] = "must be a conversation id"

    if errors:
        raise ValidationError(errors)

    return SendMessageRequest(
        alias=ALLOWED_ALIASES[alias],
        content=content,
        conversation_id=conversation_id,
    )
