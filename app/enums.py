from enum import IntEnum


class ModelAlias(IntEnum):
    """Model aliases, stored in the database as SMALLINT. Never renumber existing values."""

    FAST = 1
    SMART = 2


class ProviderStatus(IntEnum):
    """Health of a provider for a team, stored as SMALLINT. Never renumber existing values."""

    HEALTHY = 1
    BROKEN = 2
