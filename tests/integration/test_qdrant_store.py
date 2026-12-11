import uuid

import pytest
from qdrant_client.models import FieldCondition, Filter, MatchValue

from app.core.config import get_settings
from app.schemas.ingestion import Chunk, ChunkingStrategy
from app.services.embeddings.generator import embed_query, embed_texts
from app.services.embeddings.qdrant_store import delete_document_chunks, store_chunks

TEXTS = ["Cats are small furry pets.", "Kittens love to play with yarn.",
         "Stock markets fell sharply today."]


def _chunks(doc_id: uuid.UUID, texts: list[str]) -> list[Chunk]:
    return [Chunk(document_id=doc_id, filename="t.txt", chunk_index=i,
                  strategy=ChunkingStrategy.FIXED, text=t) for i, t in enumerate(texts)]


def _only(doc_id: uuid.UUID) -> Filter:
    return Filter(must=[FieldCondition(key="document_id", match=MatchValue(value=str(doc_id)))])


@pytest.fixture
def stored(qdrant):
    doc_id = uuid.uuid4()
    store_chunks(qdrant, _chunks(doc_id, TEXTS), embed_texts(TEXTS))
    yield doc_id
    delete_document_chunks(qdrant, doc_id)


def test_search_returns_the_relevant_chunk_with_metadata(qdrant, stored) -> None:
    hit = qdrant.query_points(
        get_settings().qdrant_collection, query=embed_query("pet kitten"),
        query_filter=_only(stored), limit=1,
    ).points[0]
    assert hit.payload["text"] in TEXTS[:2]
    assert sorted(hit.payload) == ["chunk_index", "document_id", "filename", "strategy", "text"]


def test_delete_removes_only_that_document(point_count, qdrant, stored) -> None:
    assert point_count(str(stored)) == 3
    delete_document_chunks(qdrant, stored)
    assert point_count(str(stored)) == 0


def test_large_documents_are_stored_in_batches(point_count, qdrant) -> None:
    doc_id = uuid.uuid4()
    texts = [f"Sentence number {i}." for i in range(120)]
    try:
        store_chunks(qdrant, _chunks(doc_id, texts), embed_texts(texts))
        assert point_count(str(doc_id)) == 120
    finally:
        delete_document_chunks(qdrant, doc_id)


def test_length_mismatch_is_rejected(qdrant) -> None:
    with pytest.raises(ValueError):
        store_chunks(qdrant, _chunks(uuid.uuid4(), TEXTS), embed_texts(TEXTS[:2]))