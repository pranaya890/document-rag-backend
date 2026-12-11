import uuid

from app.schemas.chat import ChatMessage
from app.services.rag.prompt_builder import NO_CONTEXT, build_prompt, format_history
from app.services.rag.retriever import RetrievedChunk


def _chunk(text: str, index: int = 0) -> RetrievedChunk:
    return RetrievedChunk(document_id=uuid.uuid4(), filename="policy.txt",
                          chunk_index=index, score=0.8, text=text)


def test_prompt_has_history_context_and_question_in_order() -> None:
    history = [ChatMessage(role="user", content="Hi"),
               ChatMessage(role="assistant", content="Hello")]
    prompt = build_prompt("What is the notice period?",
                          [_chunk("Notice is 30 days.", 2)], history)
    assert "[source: policy.txt, chunk 2]" in prompt
    assert "Notice is 30 days." in prompt
    positions = [prompt.index(tag) for tag in ("<history>", "<context>", "<question>")]
    assert positions == sorted(positions)


def test_prompt_without_chunks_uses_the_fallback() -> None:
    assert NO_CONTEXT in build_prompt("Anything?", [], [])


def test_prompt_without_history_omits_the_history_block() -> None:
    assert "<history>" not in build_prompt("Anything?", [_chunk("text")], [])


def test_history_lines_are_labelled_oldest_first() -> None:
    history = [ChatMessage(role="user", content="first"),
               ChatMessage(role="assistant", content="second")]
    assert format_history(history) == "User: first\nAssistant: second"