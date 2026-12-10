"""Run one chat turn: load memory, retrieve, generate, save memory."""

import redis
from qdrant_client import QdrantClient

from app.schemas.chat import ChatMessage, ChatResponse
from app.services.memory.redis_memory import add_messages, get_history
from app.services.rag.generator import generate_answer
from app.services.rag.prompt_builder import build_prompt
from app.services.rag.retriever import retrieve

from collections.abc import Callable
from datetime import datetime

from sqlalchemy.orm import Session

from app.services.booking.booking_service import handle_booking_turn
from app.services.booking.extraction_result import ExtractionResult
from app.services.booking.extractor import extract_booking
from app.services.booking.pending_store import PendingBooking, load_pending
from app.services.booking.validator import missing_fields


def _retrieval_query(message: str, history: list[ChatMessage]) -> str:
    """Prepend the previous user question so short follow-ups still retrieve."""
    previous = next((m.content for m in reversed(history) if m.role == "user"), None)
    return f"{previous}\n{message}" if previous else message


def answer_message(
    qdrant: QdrantClient, redis_client: redis.Redis, session_id: str, message: str
) -> ChatResponse:
    """Answer a message using the session's history and the documents."""
    history = get_history(redis_client, session_id)
    chunks = retrieve(qdrant, _retrieval_query(message, history))
    answer = generate_answer(build_prompt(message, chunks, history))
    add_messages(redis_client, session_id, [
        ChatMessage(role="user", content=message),
        ChatMessage(role="assistant", content=answer),
    ])
    return ChatResponse(session_id=session_id, answer=answer, sources=chunks)

Extractor = Callable[[str, list[str], bool, datetime], ExtractionResult]


def _is_booking_turn(pending: PendingBooking | None, result: ExtractionResult) -> bool:
    """True if this message belongs to the booking flow rather than RAG."""
    if result.wants_booking:
        return True
    gave_something = (
        result.confirm
        or result.cancel
        or any(v is not None for _, v in result.fields)
    )
    return pending is not None and gave_something


def chat_turn(
    db: Session,
    qdrant: QdrantClient,
    redis_client: redis.Redis,
    session_id: str,
    message: str,
    extractor: Extractor = extract_booking,
    now: datetime | None = None,
) -> ChatResponse:
    """Route a message to the booking flow or to document question answering."""
    now = now or datetime.now()
    pending = load_pending(redis_client, session_id)
    missing = missing_fields(pending.fields) if pending else []
    awaiting = pending is not None and pending.awaiting_confirmation
    result = extractor(message, missing, awaiting, now)
    if not _is_booking_turn(pending, result):
        return answer_message(qdrant, redis_client, session_id, message)
    turn = handle_booking_turn(db, redis_client, session_id, pending, result, now)
    return ChatResponse(
        session_id=session_id, answer=turn.answer, sources=[], booking=turn.info
    )