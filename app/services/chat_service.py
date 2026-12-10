"""Run one chat turn: load memory, retrieve, generate, save memory."""

import redis
from qdrant_client import QdrantClient

from app.schemas.chat import ChatMessage, ChatResponse
from app.services.memory.redis_memory import add_messages, get_history
from app.services.rag.generator import generate_answer
from app.services.rag.prompt_builder import build_prompt
from app.services.rag.retriever import retrieve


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
