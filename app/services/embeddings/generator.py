from functools import lru_cache

from sentence_transformers import SentenceTransformer

from app.core.config import get_settings


@lru_cache
def get_embedding_model() -> SentenceTransformer:
    """Load the embedding model once and reuse it."""
    settings = get_settings()
    model = SentenceTransformer(settings.embedding_model)
    actual = model.get_embedding_dimension()
    if actual != settings.embedding_dimension:
        raise RuntimeError(
            f"Embedding model outputs {actual} dimensions, but "
            f"EMBEDDING_DIMENSION is {settings.embedding_dimension}."
        )
    return model


def embed_texts(texts: list[str]) -> list[list[float]]:
    """Embed many texts at once and return one vector per text."""
    vectors = get_embedding_model().encode(
        texts, normalize_embeddings=True, show_progress_bar=False
    )
    return vectors.tolist()


def embed_query(text: str) -> list[float]:
    """Embed a single query string."""
    return embed_texts([text])[0]