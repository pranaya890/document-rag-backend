"""Request and response models for the chat endpoint."""

import uuid
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field
from app.schemas.booking import BookingInfo

# Used inside the Redis key chat:{session_id}, so keep it to a safe charset.
SESSION_ID_PATTERN = r"^[A-Za-z0-9_-]{1,64}$"
MAX_MESSAGE_LENGTH = 2000


class ChatRequest(BaseModel):
    """A user's chat message within a session."""

    model_config = ConfigDict(str_strip_whitespace=True)

    session_id: str = Field(pattern=SESSION_ID_PATTERN, examples=["user-123"])
    message: str = Field(
        min_length=1,
        max_length=MAX_MESSAGE_LENGTH,
        examples=["What are the interview hours?"],
    )


class Source(BaseModel):
    """A document chunk used to ground the answer."""

    document_id: uuid.UUID
    filename: str
    chunk_index: int
    score: float


class ChatResponse(BaseModel):
    """The assistant's answer and the chunks it was based on."""

    session_id: str
    answer: str
    sources: list[Source]
    booking: BookingInfo | None = None


class ChatMessage(BaseModel):
    """One stored conversation turn."""

    role: Literal["user", "assistant"]
    content: str
