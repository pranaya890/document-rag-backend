import uuid

from qdrant_client import QdrantClient
from qdrant_client.models import (
    FieldCondition,
    Filter,
    FilterSelector,
    MatchValue,
    PointStruct,
)

from app.core.config import get_settings
from app.schemas.ingestion import Chunk

BATCH_SIZE = 100


def store_chunks(
    client: QdrantClient, chunks: list[Chunk], vectors: list[list[float]]
) -> None:
    """Upsert one point per chunk, with the chunk metadata as payload."""
    if len(chunks) != len(vectors):
        raise ValueError("chunks and vectors must have the same length")
    points = [
        PointStruct(
            id=str(uuid.uuid4()),
            vector=vector,
            payload=chunk.model_dump(mode="json"),
        )
        for chunk, vector in zip(chunks, vectors)
    ]
    collection = get_settings().qdrant_collection
    for start in range(0, len(points), BATCH_SIZE):
        client.upsert(collection, points=points[start : start + BATCH_SIZE])


def delete_document_chunks(client: QdrantClient, document_id: uuid.UUID) -> None:
    """Delete every point that belongs to one document."""
    condition = FieldCondition(key="document_id", match=MatchValue(value=str(document_id)))
    client.delete(
        get_settings().qdrant_collection,
        points_selector=FilterSelector(filter=Filter(must=[condition])),
    )