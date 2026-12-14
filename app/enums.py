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


class LogStatus(IntEnum):
    """Outcome of a gateway request, stored as SMALLINT. Never renumber existing values.

    TIMEOUT means the gateway's own timeout expired before the provider answered.
    Errors coming from the provider (including its rate limiting) are FAILED,
    and the logs.http_status column says why.
    """

    SUCCEEDED = 1
    FAILED = 2
    TIMEOUT = 3


class ErrorSeverity(IntEnum):
    """How serious a failed request is, stored as SMALLINT. Never renumber existing values.

    Higher means more serious, so "severity >= X" queries work.
    LOW       expected and transient: our timeout, provider rate limit (429), provider 5xx.
    MEDIUM    provider-side setup problem: bad key (401/403), unknown model (404),
              malformed provider response. Needs someone to fix the provider row or key.
    CRITICAL  a bug in our own implementation, e.g. an unexpected RuntimeError.
    """

    LOW = 1
    MEDIUM = 2
    CRITICAL = 3
