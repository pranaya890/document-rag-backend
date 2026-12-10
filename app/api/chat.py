"""Conversational RAG endpoint."""

import logging
from typing import Annotated

import redis
from fastapi import APIRouter, Depends, HTTPException, status
from qdrant_client import QdrantClient
from sqlalchemy.orm import Session

from app.core.exceptions import LLMUnavailableError
from app.database.postgres import get_db
from app.database.qdrant import get_qdrant
from app.database.redis import get_redis
from app.schemas.chat import ChatRequest, ChatResponse
from app.services.chat_service import chat_turn

logger = logging.getLogger(__name__)
router = APIRouter(prefix="/api/v1", tags=["chat"])

MEMORY_UNAVAILABLE = "Chat memory is temporarily unavailable. Please try again."


@router.post("/chat", response_model=ChatResponse)
def chat(
    request: ChatRequest,
    db: Annotated[Session, Depends(get_db)],
    qdrant: Annotated[QdrantClient, Depends(get_qdrant)],
    redis_client: Annotated[redis.Redis, Depends(get_redis)],
) -> ChatResponse:
    """Answer a message, or continue an interview booking, within a session."""
    try:
        return chat_turn(db, qdrant, redis_client, request.session_id, request.message)
    except LLMUnavailableError as exc:
        raise HTTPException(status.HTTP_503_SERVICE_UNAVAILABLE, str(exc)) from exc
    except redis.RedisError as exc:
        logger.warning("Redis request failed: %s", type(exc).__name__)
        raise HTTPException(status.HTTP_503_SERVICE_UNAVAILABLE, MEMORY_UNAVAILABLE) from exc
    except Exception as exc:
        logger.exception("Chat request failed")
        raise HTTPException(status.HTTP_500_INTERNAL_SERVER_ERROR,
                            "Could not process the message.") from exc