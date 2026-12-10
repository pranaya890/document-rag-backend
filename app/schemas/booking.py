"""Models for interview booking: collected fields, chat status, stored rows."""
import uuid
from datetime import date, datetime, time
from enum import Enum

from pydantic import BaseModel, ConfigDict


class BookingStatus(str, Enum):
    """Where a booking conversation currently stands."""

    COLLECTING = "collecting"
    AWAITING_CONFIRMATION = "awaiting_confirmation"
    CONFIRMED = "confirmed"
    CANCELLED = "cancelled"


class BookingFields(BaseModel):
    """Booking details collected so far; None means not yet provided."""

    name: str | None = None
    email: str | None = None
    booking_date: date | None = None
    booking_time: time | None = None


class BookingInfo(BaseModel):
    """Booking progress returned alongside a chat answer."""

    status: BookingStatus
    missing_fields: list[str] = []
    booking_id: uuid.UUID | None = None  


class BookingResponse(BaseModel):
    """A stored interview booking."""

    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    name: str
    email: str
    booking_date: date
    booking_time: time
    created_at: datetime
