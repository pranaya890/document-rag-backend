"""User-facing texts for the booking conversation."""

import uuid
from datetime import date, time

from app.schemas.booking import BookingFields

CANCELLED = "Okay, I've cancelled the booking request."


def _join(items: list[str]) -> str:
    if len(items) <= 1:
        return "".join(items)
    return ", ".join(items[:-1]) + " and " + items[-1]


def ask_missing(missing: list[str], time_passed: bool) -> str:
    """Ask only for the details that are still missing."""
    prefix = "That time has already passed. " if time_passed else ""
    return f"{prefix}To book your interview I still need your {_join(missing)}."


def summary(fields: BookingFields) -> str:
    """Show the collected details and ask for confirmation."""
    return (
        "Please confirm your interview booking:\n"
        f"- Name: {fields.name}\n"
        f"- Email: {fields.email}\n"
        f"- Date: {fields.booking_date:%A, %d %B %Y}\n"
        f"- Time: {fields.booking_time:%H:%M}\n"
        "Reply 'yes' to confirm, send a correction, or say 'cancel'."
    )


def confirmed(booking_date: date, booking_time: time, booking_id: uuid.UUID) -> str:
    """Confirm a saved booking and give its id."""
    return (
        f"Your interview is booked for {booking_date:%A, %d %B %Y} at "
        f"{booking_time:%H:%M}. Your booking ID is {booking_id}. "
        "Keep it to look up your booking."
    )