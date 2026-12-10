"""Booking conversation: collect details, confirm, then save."""

from datetime import datetime
from typing import NamedTuple

import redis
from sqlalchemy.orm import Session

from app.database.booking_repository import create_booking
from app.schemas.booking import BookingFields, BookingInfo, BookingStatus
from app.services.booking import booking_messages as msg
from app.services.booking.extraction_result import ExtractionResult
from app.services.booking.pending_store import (
    PendingBooking, delete_pending, save_pending,
)
from app.services.booking.validator import is_in_future, missing_fields


class BookingTurn(NamedTuple):
    """The reply text and booking progress for one chat turn."""

    answer: str
    info: BookingInfo


def _drop_past_time(fields: BookingFields, now: datetime) -> BookingFields:
    """Clear the time if the chosen slot is no longer in the future."""
    day, hour = fields.booking_date, fields.booking_time
    if day and hour and not is_in_future(day, hour, now):
        return fields.model_copy(update={"booking_time": None})
    return fields


def _save(
    db: Session, client: redis.Redis, session_id: str, f: BookingFields
) -> BookingTurn:
    """Insert the booking, then clear the pending state."""
    booking = create_booking(db, f.name, f.email, f.booking_date, f.booking_time)
    delete_pending(client, session_id)
    return BookingTurn(
        msg.confirmed(f.booking_date, f.booking_time, booking.id),
        BookingInfo(status=BookingStatus.CONFIRMED, booking_id=booking.id),
    )


def handle_booking_turn(
    db: Session,
    client: redis.Redis,
    session_id: str,
    pending: PendingBooking | None,
    result: ExtractionResult,
    now: datetime,
) -> BookingTurn:
    """Advance the booking conversation by one user message."""
    pending = pending or PendingBooking()
    if result.cancel:
        delete_pending(client, session_id)
        return BookingTurn(msg.CANCELLED, BookingInfo(status=BookingStatus.CANCELLED))
    merged = pending.fields.model_copy(
        update=result.fields.model_dump(exclude_none=True)
    )
    fields = _drop_past_time(merged, now)
    missing = missing_fields(fields)
    unchanged = fields == pending.fields
    if pending.awaiting_confirmation and result.confirm and unchanged and not missing:
        return _save(db, client, session_id, fields)
    if missing:
        save_pending(client, session_id, PendingBooking(fields=fields))
        info = BookingInfo(status=BookingStatus.COLLECTING, missing_fields=missing)
        return BookingTurn(msg.ask_missing(missing, fields != merged), info)
    save_pending(client, session_id, PendingBooking(fields=fields, awaiting_confirmation=True))
    info = BookingInfo(status=BookingStatus.AWAITING_CONFIRMATION)
    return BookingTurn(msg.summary(fields), info)