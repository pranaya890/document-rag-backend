from datetime import date, datetime, time

import pytest

from app.schemas.booking import BookingFields, BookingStatus
from app.schemas.chat import ChatResponse
from app.services import chat_service
from app.services.booking.extraction_result import ExtractionResult as R

NOW = datetime(2026, 12, 10, 10, 0)


@pytest.fixture
def rag_calls(monkeypatch) -> list[str]:
    """Replace document Q&A with a fake and record the questions it gets."""
    calls: list[str] = []

    def fake(qdrant, redis_client, session_id, message):
        calls.append(message)
        return ChatResponse(session_id=session_id, answer="RAG answer", sources=[])

    monkeypatch.setattr(chat_service, "answer_message", fake)
    return calls


@pytest.fixture
def send(db, redis_client):
    def run(session_id: str, message: str, result: R):
        extractor = lambda *args: result  # noqa: E731
        return chat_service.chat_turn(
            db, None, redis_client, session_id, message, extractor, NOW
        )
    return run


def test_plain_question_goes_to_rag(send, rag_calls) -> None:
    out = send("test-route-1", "What is the refund policy?", R())
    assert out.booking is None and out.answer == "RAG answer"
    assert rag_calls == ["What is the refund policy?"]


def test_stray_yes_goes_to_rag_and_books_nothing(send, rag_calls) -> None:
    out = send("test-route-2", "yes", R(confirm=True))
    assert out.booking is None and rag_calls == ["yes"]


def test_booking_conversation_with_a_question_in_the_middle(send, rag_calls, email) -> None:
    sid = "test-route-3"
    assert send(sid, "book", R(wants_booking=True)).booking.status == BookingStatus.COLLECTING
    middle = send(sid, "What are the hours?", R())
    assert middle.booking is None and rag_calls == ["What are the hours?"]
    fields = BookingFields(name="Priya Sharma", email=email,
                           booking_date=date(2026, 12, 11), booking_time=time(15, 0))
    assert send(sid, "details", R(fields=fields)).booking.status == BookingStatus.AWAITING_CONFIRMATION
    done = send(sid, "yes", R(confirm=True))
    assert done.booking.status == BookingStatus.CONFIRMED
    assert done.booking.booking_id is not None and done.sources == []
    assert len(rag_calls) == 1  # booking turns never reach RAG


def test_extractor_receives_the_pending_state(db, redis_client, rag_calls) -> None:
    seen: list[tuple[list[str], bool]] = []

    def spy(message, missing, awaiting, now):
        seen.append((missing, awaiting))
        return R(wants_booking=True)

    for message in ("book", "again"):
        chat_service.chat_turn(db, None, redis_client, "test-route-4", message, spy, NOW)
    assert seen[0] == ([], False)
    assert seen[1] == (["name", "email", "date", "time"], False)