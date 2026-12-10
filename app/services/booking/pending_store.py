"""Pending (unconfirmed) booking details kept in Redis per session."""

import redis
from pydantic import BaseModel, ValidationError

from app.schemas.booking import BookingFields

KEY_PREFIX = "booking:"
TTL_SECONDS = 30 * 60  # unconfirmed details are discarded after 30 minutes


class PendingBooking(BaseModel):
    """Booking details collected so far in one session."""

    fields: BookingFields = BookingFields()
    awaiting_confirmation: bool = False


def _key(session_id: str) -> str:
    return f"{KEY_PREFIX}{session_id}"


def load_pending(client: redis.Redis, session_id: str) -> PendingBooking | None:
    """Return the session's pending booking, or None."""
    raw = client.get(_key(session_id))
    if not raw:
        return None
    try:
        return PendingBooking.model_validate_json(raw)
    except ValidationError:
        client.delete(_key(session_id))
        return None


def save_pending(
    client: redis.Redis, session_id: str, pending: PendingBooking
) -> None:
    """Store the pending booking and refresh its TTL."""
    client.set(_key(session_id), pending.model_dump_json(), ex=TTL_SECONDS)


def delete_pending(client: redis.Redis, session_id: str) -> None:
    """Remove the session's pending booking."""
    client.delete(_key(session_id))