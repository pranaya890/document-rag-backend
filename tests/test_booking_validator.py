from datetime import date, datetime, time

import pytest

from app.schemas.booking import BookingFields
from app.services.booking.validator import (
    clean_date, clean_email, clean_name, clean_time, is_in_future, missing_fields,
)

TODAY = date(2026, 12, 10)


@pytest.mark.parametrize(
    ("raw", "expected"),
    [(" Priya  Sharma ", "Priya Sharma"), ("", None), (None, None),
     ("12345", None), ("x" * 101, None)],
)
def test_clean_name(raw: str | None, expected: str | None) -> None:
    assert clean_name(raw) == expected


@pytest.mark.parametrize("raw", ["nope", "a@", "", None])
def test_invalid_emails_are_rejected(raw: str | None) -> None:
    assert clean_email(raw) is None


def test_valid_email_is_accepted() -> None:
    assert clean_email(" p@example.com ") == "p@example.com"


@pytest.mark.parametrize(
    ("raw", "expected"),
    [("2026-12-10", date(2026, 12, 10)), ("2026-12-11", date(2026, 12, 11)),
     ("2026-12-09", None), ("2028-01-01", None), ("12/11/2026", None),
     ("2027-02-30", None), (None, None)],
)
def test_clean_date(raw: str | None, expected: date | None) -> None:
    assert clean_date(raw, TODAY) == expected


@pytest.mark.parametrize(
    ("raw", "expected"),
    [("15:00", time(15, 0)), ("15:00:45", time(15, 0)), ("2pm", None),
     ("25:00", None), ("", None)],
)
def test_clean_time(raw: str, expected: time | None) -> None:
    assert clean_time(raw) == expected


def test_future_slot_check() -> None:
    now = datetime(2026, 12, 10, 10, 0)
    assert is_in_future(date(2026, 12, 10), time(15, 0), now)
    assert not is_in_future(date(2026, 12, 10), time(9, 0), now)


def test_missing_fields_labels() -> None:
    assert missing_fields(BookingFields()) == ["name", "email", "date", "time"]
    full = BookingFields(name="A", email="a@b.co", booking_date=TODAY,
                         booking_time=time(9, 0))
    assert missing_fields(full) == []