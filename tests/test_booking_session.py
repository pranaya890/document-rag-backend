from app.schemas.booking import BookingStatus
from app.services.booking.pending_store import KEY_PREFIX, TTL_SECONDS, load_pending


def test_sessions_are_isolated(turn, redis_client) -> None:
    turn("test-flow-a", {"name": "Priya Sharma"}, wants_booking=True)
    turn("test-flow-b", {"name": "Other Person"}, wants_booking=True)
    assert load_pending(redis_client, "test-flow-a").fields.name == "Priya Sharma"
    assert load_pending(redis_client, "test-flow-b").fields.name == "Other Person"


def test_cancel_clears_pending(turn, redis_client) -> None:
    turn("test-flow-7", {"name": "Priya Sharma"}, wants_booking=True)
    out = turn("test-flow-7", cancel=True)
    assert out.info.status == BookingStatus.CANCELLED
    assert load_pending(redis_client, "test-flow-7") is None


def test_pending_booking_expires(turn, redis_client) -> None:
    turn("test-flow-8", {"name": "Priya Sharma"}, wants_booking=True)
    assert 0 < redis_client.ttl(f"{KEY_PREFIX}test-flow-8") <= TTL_SECONDS