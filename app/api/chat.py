"""Conversational RAG endpoint."""

import logging
from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, status
from qdrant_client import QdrantClient

from app.core.exceptions import LLMUnavailableError
from app.database.qdrant import get_qdrant
from app.schemas.chat import ChatRequest, ChatResponse
from app.services.rag.generator import generate_answer
from app.services.rag.prompt_builder import build_prompt
from app.services.rag.retriever import retrieve

logger = logging.getLogger(__name__)
router = APIRouter(prefix="/api/v1", tags=["chat"])


@router.post("/chat", response_model=ChatResponse)
def chat(
    request: ChatRequest,
    qdrant: Annotated[QdrantClient, Depends(get_qdrant)],
) -> ChatResponse:
    """Answer a question using retrieved document chunks."""
    try:
        chunks = retrieve(qdrant, request.message)
        answer = generate_answer(build_prompt(request.message, chunks))
    except LLMUnavailableError as exc:
        raise HTTPException(status.HTTP_503_SERVICE_UNAVAILABLE, str(exc)) from exc
    except Exception as exc:
        logger.exception("Chat request failed")
        raise HTTPException(status.HTTP_500_INTERNAL_SERVER_ERROR,
                            "Could not process the message.") from exc
    return ChatResponse(session_id=request.session_id, answer=answer, sources=chunks)
