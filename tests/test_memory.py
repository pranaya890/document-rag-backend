from app.schemas.chat import ChatMessage
from app.services.memory.redis_memory import (
    KEY_PREFIX, MAX_MESSAGES, TTL_SECONDS, add_messages, get_history,
)


def _exchange(n: int) -> list[ChatMessage]:
    return [
        ChatMessage(role="user", content=f"q{n}"),
        ChatMessage(role="assistant", content=f"a{n}"),
    ]


def test_empty_session_has_no_history(redis_client) -> None:
    assert get_history(redis_client, "test-mem-empty") == []


def test_history_keeps_order(redis_client) -> None:
    add_messages(redis_client, "test-mem-order", _exchange(1))
    add_messages(redis_client, "test-mem-order", _exchange(2))
    contents = [m.content for m in get_history(redis_client, "test-mem-order")]
    assert contents == ["q1", "a1", "q2", "a2"]


def test_history_is_capped_to_newest_messages(redis_client) -> None:
    for n in range(8):  # 16 messages in total
        add_messages(redis_client, "test-mem-cap", _exchange(n))
    history = get_history(redis_client, "test-mem-cap")
    assert len(history) == MAX_MESSAGES
    assert history[0].content == "q3"
    assert history[-1].content == "a7"


def test_history_expires(redis_client) -> None:
    add_messages(redis_client, "test-mem-ttl", _exchange(1))
    assert 0 < redis_client.ttl(f"{KEY_PREFIX}test-mem-ttl") <= TTL_SECONDS


def test_sessions_are_isolated(redis_client) -> None:
    add_messages(redis_client, "test-mem-a", _exchange(1))
    add_messages(redis_client, "test-mem-b", _exchange(2))
    assert [m.content for m in get_history(redis_client, "test-mem-a")] == ["q1", "a1"]
    assert [m.content for m in get_history(redis_client, "test-mem-b")] == ["q2", "a2"]


def test_adding_nothing_creates_no_key(redis_client) -> None:
    add_messages(redis_client, "test-mem-noop", [])
    assert redis_client.exists(f"{KEY_PREFIX}test-mem-noop") == 0