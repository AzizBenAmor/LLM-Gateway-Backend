from enum import IntEnum


class ModelAlias(IntEnum):
    """Model aliases, stored in the database as SMALLINT. Never renumber existing values."""

    FAST = 1
    SMART = 2


class ProviderStatus(IntEnum):
    """Health of a provider for a team, stored as SMALLINT. Never renumber existing values."""

    HEALTHY = 1
    BROKEN = 2


class MessageRole(IntEnum):
    """Who wrote a message, stored as SMALLINT. Never renumber existing values."""

    USER = 1
    ASSISTANT = 2
    SYSTEM = 3


class MessageStatus(IntEnum):
    """Outcome of a message, stored as SMALLINT. Never renumber existing values."""

    SUCCEEDED = 1
    FAILED = 2
