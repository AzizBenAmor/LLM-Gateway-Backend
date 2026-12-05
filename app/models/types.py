from enum import IntEnum

from sqlalchemy import SmallInteger
from sqlalchemy.types import TypeDecorator


class IntEnumType(TypeDecorator):
    """Stores a Python IntEnum as SMALLINT and returns it as the enum member."""

    impl = SmallInteger
    cache_ok = True

    def __init__(self, enum_class: type[IntEnum], *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.enum_class = enum_class

    def process_bind_param(self, value, dialect):
        if value is None:
            return None
        return int(self.enum_class(value))  # rejects values not in the enum

    def process_result_value(self, value, dialect):
        if value is None:
            return None
        return self.enum_class(value)
