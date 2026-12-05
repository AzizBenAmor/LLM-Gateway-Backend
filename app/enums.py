from enum import IntEnum


class ModelAlias(IntEnum):
    """Model aliases, stored in the database as SMALLINT. Never renumber existing values."""

    FAST = 1
    SMART = 2
