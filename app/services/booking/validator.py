"""Validate booking values extracted by the LLM; return clean values or None."""

from datetime import date, datetime, time, timedelta

from pydantic import EmailStr, TypeAdapter, ValidationError

from app.schemas.booking import BookingFields

MAX_NAME_LENGTH = 100  # matches Booking.name
MAX_DAYS_AHEAD = 365
FIELD_LABELS = {
    "name": "name",
    "email": "email",
    "booking_date": "date",
    "booking_time": "time",
}
_email_adapter = TypeAdapter(EmailStr)


def clean_name(raw: str | None) -> str | None:
    """Collapse whitespace; require a letter and a sane length."""
    name = " ".join((raw or "").split())
    if not name or len(name) > MAX_NAME_LENGTH:
        return None
    return name if any(ch.isalpha() for ch in name) else None


def clean_email(raw: str | None) -> str | None:
    """Return a syntactically valid email address, or None."""
    if not raw:
        return None
    try:
        return _email_adapter.validate_python(raw.strip())
    except ValidationError:
        return None


def clean_date(raw: str | None, today: date) -> date | None:
    """Accept an ISO date (YYYY-MM-DD) from today up to MAX_DAYS_AHEAD."""
    try:
        value = date.fromisoformat((raw or "").strip())
    except ValueError:
        return None
    return value if today <= value <= today + timedelta(days=MAX_DAYS_AHEAD) else None


def clean_time(raw: str | None) -> time | None:
    """Accept an ISO time (HH:MM, 24-hour); seconds are dropped."""
    try:
        value = time.fromisoformat((raw or "").strip())
    except ValueError:
        return None
    return value.replace(second=0, microsecond=0, tzinfo=None)


def is_in_future(booking_date: date, booking_time: time, now: datetime) -> bool:
    """True if the slot starts after now (catches 'today, but earlier')."""
    return datetime.combine(booking_date, booking_time) > now


def missing_fields(fields: BookingFields) -> list[str]:
    """User-facing names of the fields that are still empty."""
    return [FIELD_LABELS[key] for key, value in fields if value is None]
