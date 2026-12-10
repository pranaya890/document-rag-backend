"""Database operations for the bookings table."""

import uuid
from datetime import date, time

from sqlalchemy.orm import Session

from app.models.booking import Booking


def create_booking(
    db: Session,
    name: str,
    email: str,
    booking_date: date,
    booking_time: time,
) -> Booking:
    """Insert a booking row and commit; roll back and re-raise on failure."""
    booking = Booking(
        id=uuid.uuid4(),
        name=name,
        email=email,
        booking_date=booking_date,
        booking_time=booking_time,
    )
    db.add(booking)
    try:
        db.commit()
    except Exception:
        db.rollback()
        raise
    db.refresh(booking)
    return booking


def get_booking(db: Session, booking_id: uuid.UUID) -> Booking | None:
    """Return the booking with this id, or None."""
    return db.get(Booking, booking_id)