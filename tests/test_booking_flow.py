from datetime import date, time

from app.database.booking_repository import get_booking
from app.schemas.booking import BookingStatus
from app.services.booking.pending_store import load_pending


def test_asks_only_for_missing_fields(turn, email) -> None:
    out = turn("test-flow-1", {"name": "Priya Sharma", "email": email}, wants_booking=True)
    assert out.info.status == BookingStatus.COLLECTING
    assert out.info.missing_fields == ["date", "time"]


def test_past_time_today_is_asked_again(turn) -> None:
    out = turn("test-flow-2", {"booking_date": date(2026, 12, 10), "booking_time": time(9, 0)})
    assert "time" in out.info.missing_fields and "date" not in out.info.missing_fields
    assert out.answer.startswith("That time has already passed.")


def test_complete_details_wait_for_confirmation(turn, details, rows, email) -> None:
    out = turn("test-flow-3", details(email))
    assert out.info.status == BookingStatus.AWAITING_CONFIRMATION
    assert rows(email) == 0


def test_yes_with_a_change_does_not_save(turn, details, rows, email) -> None:
    turn("test-flow-4", details(email))
    out = turn("test-flow-4", {"booking_time": time(16, 0)}, confirm=True)
    assert out.info.status == BookingStatus.AWAITING_CONFIRMATION
    assert "16:00" in out.answer and rows(email) == 0


def test_confirmation_saves_and_clears_pending(
    turn, db, redis_client, details, email
) -> None:
    turn("test-flow-5", details(email))
    out = turn("test-flow-5", confirm=True)
    assert out.info.status == BookingStatus.CONFIRMED
    stored = get_booking(db, out.info.booking_id)
    assert (stored.name, stored.email) == ("Priya Sharma", email)
    assert (stored.booking_date, stored.booking_time) == (date(2026, 12, 11), time(15, 0))
    assert load_pending(redis_client, "test-flow-5") is None


def test_repeated_yes_creates_no_second_booking(turn, details, rows, email) -> None:
    turn("test-flow-6", details(email))
    turn("test-flow-6", confirm=True)
    out = turn("test-flow-6", confirm=True)
    assert out.info.status == BookingStatus.COLLECTING
    assert rows(email) == 1
