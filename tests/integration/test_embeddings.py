import math

import pytest

from app.core.config import get_settings
from app.services.embeddings.generator import embed_query, embed_texts

TEXTS = ["The cat sat on the mat.", "A kitten rested on the rug.", "Stock markets fell sharply."]


def _dot(a: list[float], b: list[float]) -> float:
    return sum(x * y for x, y in zip(a, b))


def test_dimension_matches_the_qdrant_collection() -> None:
    vectors = embed_texts(TEXTS)
    assert len(vectors) == 3
    assert all(len(v) == get_settings().embedding_dimension for v in vectors)


def test_vectors_have_unit_length() -> None:
    assert math.sqrt(_dot(*(embed_texts(TEXTS[:1]) * 2))) == pytest.approx(1.0, abs=1e-4)


def test_similar_meaning_scores_higher() -> None:
    cat, kitten, stocks = embed_texts(TEXTS)
    assert _dot(cat, kitten) > _dot(cat, stocks) + 0.2


def test_query_and_document_embeddings_use_the_same_model() -> None:
    assert embed_query(TEXTS[0]) == pytest.approx(embed_texts(TEXTS)[0], abs=1e-5)


def test_empty_input_gives_no_vectors() -> None:
    assert embed_texts([]) == []