"""Booking lookup endpoint."""

import uuid
from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app.database.booking_repository import get_booking
from app.database.postgres import get_db
from app.models.booking import Booking
from app.schemas.booking import BookingResponse

router = APIRouter(prefix="/api/v1/bookings", tags=["bookings"])


@router.get("/{booking_id}", response_model=BookingResponse)
def get_booking_by_id(
    booking_id: uuid.UUID, db: Annotated[Session, Depends(get_db)]
) -> Booking:
    """Return one confirmed booking or 404."""
    booking = get_booking(db, booking_id)
    if booking is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Booking not found.")
    return booking
