import httpx
import pytest
import redis

from app.database.redis import get_redis
from app.main import app


def test_llm_failure_gives_503_without_details(gemini, say, redis_client) -> None:
    gemini.error = httpx.ConnectError("secret-internal-detail")
    response = say("test-api-5", "hello")
    assert response.status_code == 503
    assert "secret-internal-detail" not in response.text


def test_redis_failure_gives_503_without_details(gemini, say) -> None:
    app.dependency_overrides[get_redis] = lambda: redis.Redis(
        host="127.0.0.1", port=1, socket_connect_timeout=1
    )
    try:
        response = say("test-api-6", "hello")
    finally:
        app.dependency_overrides.pop(get_redis, None)
    assert response.status_code == 503
    assert "127.0.0.1" not in response.text


@pytest.mark.parametrize("payload", [
    {"session_id": "bad id!", "message": "hi"},
    {"session_id": "test-api-7", "message": ""},
])
def test_invalid_chat_requests_get_422(client, payload: dict) -> None:
    assert client.post("/api/v1/chat", json=payload).status_code == 422