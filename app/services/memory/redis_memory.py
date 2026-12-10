"""Per-session chat history stored in Redis."""

import redis

from app.schemas.chat import ChatMessage

KEY_PREFIX = "chat:"
MAX_MESSAGES = 10  # the last 5 user/assistant exchanges
TTL_SECONDS = 60 * 60  # history expires after 1 hour without activity


def _key(session_id: str) -> str:
    return f"{KEY_PREFIX}{session_id}"


def get_history(client: redis.Redis, session_id: str) -> list[ChatMessage]:
    """Return the session's stored messages, oldest first."""
    raw = client.lrange(_key(session_id), 0, -1)
    return [ChatMessage.model_validate_json(item) for item in raw]


def add_messages(
    client: redis.Redis, session_id: str, messages: list[ChatMessage]
) -> None:
    """Append messages, keep only the newest MAX_MESSAGES, refresh the TTL."""
    if not messages:
        return
    key = _key(session_id)
    pipe = client.pipeline(transaction=True)
    pipe.rpush(key, *(message.model_dump_json() for message in messages))
    pipe.ltrim(key, -MAX_MESSAGES, -1)
    pipe.expire(key, TTL_SECONDS)
    pipe.execute()
