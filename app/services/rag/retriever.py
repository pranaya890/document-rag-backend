"""Retrieve the most relevant document chunks for a question from Qdrant."""

from qdrant_client import QdrantClient

from app.core.config import get_settings
from app.schemas.chat import Source
from app.services.embeddings.generator import embed_query

TOP_K = 4
MIN_SCORE = 0.2  # cosine; from score scan: relevant >= 0.26, unrelated <= 0.12


class RetrievedChunk(Source):
    """A Source plus the chunk text, used for the prompt only."""

    text: str


def retrieve(
    client: QdrantClient, question: str, top_k: int = TOP_K
) -> list[RetrievedChunk]:
    """Return up to top_k chunks most similar to the question, best first."""
    settings = get_settings()
    response = client.query_points(
        collection_name=settings.qdrant_collection,
        query=embed_query(question),
        limit=top_k,
        score_threshold=MIN_SCORE,
        with_payload=True,
    )
    return [
        RetrievedChunk.model_validate({**point.payload, "score": point.score})
        for point in response.points
        if point.payload
    ]
