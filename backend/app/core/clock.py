"""Single source of the current UTC time.

``datetime.utcnow()`` is deprecated since Python 3.12. The database stores
naive UTC timestamps (``DateTime`` columns without a time zone), so this keeps
that exact representation while using the supported API.
"""
from __future__ import annotations

from datetime import UTC, datetime


def utc_now() -> datetime:
    """Current time in UTC, as a naive ``datetime`` (matches stored values)."""
    return datetime.now(UTC).replace(tzinfo=None)
