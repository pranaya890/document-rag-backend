import uuid


def test_answer_is_grounded_in_the_uploaded_document(upload, gemini, say, redis_client) -> None:
    tag = uuid.uuid4().hex
    text = f"Refund policy {tag}: customers may return any product within thirty days for a full refund."
    doc_id = upload("policy.txt", text.encode(), "text/plain").json()["id"]
    body = say("test-api-1", "What is the refund policy for returning a product?").json()
    assert body["answer"] == "Mocked answer" and body["booking"] is None
    assert doc_id in [s["document_id"] for s in body["sources"]]
    assert tag in gemini.prompts[0]


def test_follow_up_sees_the_earlier_turn(gemini, say, redis_client) -> None:
    say("test-api-2", "First question about widgets")
    say("test-api-2", "And what about the second one?")
    assert "<history>" in gemini.prompts[1]
    assert "First question about widgets" in gemini.prompts[1]


def test_sessions_do_not_share_history(gemini, say, redis_client) -> None:
    say("test-api-3a", "Secret question for session A")
    say("test-api-3b", "Hello from session B")
    assert "Secret question" not in gemini.prompts[1]


def test_booking_request_skips_rag(gemini, say, redis_client) -> None:
    gemini.extraction = {"wants_booking": True}
    body = say("test-api-4", "I want to book an interview").json()
    assert body["booking"]["status"] == "collecting" and body["sources"] == []
    assert gemini.prompts == []