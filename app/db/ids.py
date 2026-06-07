import uuid

try:
    from uuid import uuid7 as _stdlib_uuid7
except ImportError:  # pragma: no cover - exercised only on Python < 3.14
    from uuid6 import uuid7 as _stdlib_uuid7


def new_uuid7() -> uuid.UUID:
    return _stdlib_uuid7()

