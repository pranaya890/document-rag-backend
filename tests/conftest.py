from datetime import date, datetime, time

import pytest
from sqlalchemy import func, select

TEST_EMAIL = "pytest-booking@example.com"
TEST_KEY_PATTERNS = ("chat:test-*", "booking:test-*")
NOW = datetime(2026, 12, 10, 10, 0)  # a Thursday, 10:00


@pytest.fixture
def email() -> str:
    return TEST_EMAIL


@pytest.fixture
def redis_client():
    import redis

    from app.database.redis import get_redis

    client = get_redis()
    try:
        client.ping()
    except redis.RedisError:
        pytest.skip("Redis is not running (docker compose up -d)")
    yield client
    for pattern in TEST_KEY_PATTERNS:
        for key in client.scan_iter(pattern):
            client.delete(key)


@pytest.fixture
def db():
    from sqlalchemy import delete, text
    from sqlalchemy.exc import OperationalError

    from app.database.postgres import SessionLocal
    from app.models.booking import Booking

    with SessionLocal() as session:
        try:
            session.execute(text("SELECT 1"))
        except OperationalError:
            pytest.skip("PostgreSQL is not running (docker compose up -d)")
        yield session
        session.rollback()
        session.execute(delete(Booking).where(Booking.email == TEST_EMAIL))
        session.commit()


@pytest.fixture
def details():
    def make(email: str, hour: int = 15) -> dict:
        return {"name": "Priya Sharma", "email": email,
                "booking_date": date(2026, 12, 11), "booking_time": time(hour, 0)}
    return make


@pytest.fixture
def rows(db):
    from app.models.booking import Booking

    def count(email: str) -> int:
        stmt = select(func.count()).select_from(Booking).where(Booking.email == email)
        return db.scalar(stmt)
    return count


@pytest.fixture
def turn(db, redis_client):
    from app.schemas.booking import BookingFields
    from app.services.booking.booking_service import handle_booking_turn
    from app.services.booking.extraction_result import ExtractionResult
    from app.services.booking.pending_store import load_pending

    def run(session_id: str, fields: dict | None = None, **flags):
        result = ExtractionResult(fields=BookingFields(**(fields or {})), **flags)
        pending = load_pending(redis_client, session_id)
        return handle_booking_turn(db, redis_client, session_id, pending, result, NOW)
    return run