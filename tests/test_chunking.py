import uuid

import pytest

from app.schemas.ingestion import ChunkingStrategy
from app.services.document.chunker import build_chunks, chunk_fixed, chunk_recursive


def test_fixed_chunks_have_exact_sizes_and_overlap() -> None:
    chunks = chunk_fixed("abcdefghij" * 25, chunk_size=100, overlap=20)
    assert [len(c) for c in chunks] == [100, 100, 90]
    assert all(a[-20:] == b[:20] for a, b in zip(chunks, chunks[1:]))


def test_recursive_chunks_respect_size_and_paragraphs() -> None:
    paragraphs = ["First paragraph about cats. " * 3, "Second paragraph about dogs. " * 3]
    text = "\n\n".join(p.strip() for p in paragraphs)
    chunks = chunk_recursive(text, chunk_size=100, overlap=10)
    assert all(len(c) <= 100 for c in chunks)
    assert chunks[0].startswith("First") and chunks[1].startswith("Second")


@pytest.mark.parametrize("splitter", [chunk_fixed, chunk_recursive])
def test_short_text_is_one_chunk(splitter) -> None:
    assert splitter("tiny", 100, 10) == ["tiny"]


@pytest.mark.parametrize("bad", [(0, 0), (100, 100), (100, -1)])
@pytest.mark.parametrize("splitter", [chunk_fixed, chunk_recursive])
def test_bad_sizes_raise(splitter, bad: tuple[int, int]) -> None:
    with pytest.raises(ValueError):
        splitter("text", *bad)


@pytest.mark.parametrize("strategy", list(ChunkingStrategy))
def test_build_chunks_metadata(strategy: ChunkingStrategy) -> None:
    doc_id = uuid.uuid4()
    text = "\n\n".join(f"Paragraph about topic {i}. " * 20 for i in range(5))
    chunks = build_chunks(text, strategy, doc_id, "notes.txt")
    assert [c.chunk_index for c in chunks] == list(range(len(chunks)))
    assert {c.document_id for c in chunks} == {doc_id}
    assert {c.strategy for c in chunks} == {strategy}
    assert {c.filename for c in chunks} == {"notes.txt"}


def test_unknown_strategy_is_rejected() -> None:
    with pytest.raises(ValueError):
        ChunkingStrategy("semantic")