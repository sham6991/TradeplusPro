"""Time helpers with explicit timezone-aware output."""

from datetime import UTC, datetime


def utc_now() -> datetime:
    return datetime.now(UTC)
