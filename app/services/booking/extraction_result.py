"""Validated result of extracting booking details from one chat message."""

from datetime import date

from pydantic import BaseModel

from app.schemas.booking import BookingFields
from app.services.booking.validator import (
    clean_date, clean_email, clean_name, clean_time,
)


class ExtractionResult(BaseModel):
    """What the model found in one message, after validation."""

    wants_booking: bool = False
    confirm: bool = False
    cancel: bool = False
    fields: BookingFields = BookingFields()


def _text(value: object) -> str | None:
    return value if isinstance(value, str) else None


def to_result(data: dict, today: date) -> ExtractionResult:
    """Validate raw model output; invalid values become None."""
    return ExtractionResult(
        wants_booking=data.get("wants_booking") is True,
        confirm=data.get("confirm") is True,
        cancel=data.get("cancel") is True,
        fields=BookingFields(
            name=clean_name(_text(data.get("name"))),
            email=clean_email(_text(data.get("email"))),
            booking_date=clean_date(_text(data.get("date")), today),
            booking_time=clean_time(_text(data.get("time"))),
        ),
    )