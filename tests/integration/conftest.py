import uuid

import pytest

from tests.integration.fakes import FakeGemini


@pytest.fixture
def client():
    from fastapi.testclient import TestClient

    from app.main import app

    with TestClient(app) as test_client:
        yield test_client


@pytest.fixture
def qdrant():
    from app.database.qdrant import get_qdrant

    client = get_qdrant()
    try:
        client.get_collections()
    except Exception:
        pytest.skip("Qdrant is not running (docker compose up -d)")
    return client


@pytest.fixture
def point_count(qdrant):
    from qdrant_client.models import FieldCondition, Filter, MatchValue

    from app.core.config import get_settings

    def count(document_id: str) -> int:
        condition = FieldCondition(key="document_id", match=MatchValue(value=document_id))
        return qdrant.count(
            get_settings().qdrant_collection,
            count_filter=Filter(must=[condition]),
            exact=True,
        ).count

    return count


@pytest.fixture
def upload(client, qdrant, db):
    """Upload through the API; delete everything created, afterwards."""
    from app.models.document import Document
    from app.services.embeddings.qdrant_store import delete_document_chunks

    created: list[str] = []

    def run(name: str, data: bytes, content_type: str, strategy: str = "fixed"):
        response = client.post(
            "/api/v1/documents/upload",
            files={"file": (name, data, content_type)},
            data={"strategy": strategy},
        )
        if response.status_code == 201:
            created.append(response.json()["id"])
        return response

    yield run
    for doc_id in created:
        delete_document_chunks(qdrant, uuid.UUID(doc_id))
        row = db.get(Document, uuid.UUID(doc_id))
        if row is not None:
            db.delete(row)
    db.commit()


@pytest.fixture
def gemini(monkeypatch) -> FakeGemini:
    fake = FakeGemini()
    for module in ("booking.extractor", "rag.generator"):
        monkeypatch.setattr(f"app.services.{module}.get_genai_client", lambda: fake)
    return fake


@pytest.fixture
def say(client):
    def run(session_id: str, message: str):
        return client.post(
            "/api/v1/chat", json={"session_id": session_id, "message": message}
        )
    return run
