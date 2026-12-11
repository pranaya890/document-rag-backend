import uuid

import pymupdf
import pytest


def _txt(tag: str) -> bytes:
    return f"Unique test document {tag}.\n\n".encode() * 40


def _pdf(tag: str) -> bytes:
    doc = pymupdf.open()
    doc.new_page().insert_text((72, 72), f"Unique PDF test {tag}.")
    return doc.tobytes()


@pytest.mark.parametrize("strategy", ["fixed", "recursive"])
def test_upload_txt_with_both_strategies(upload, point_count, strategy: str) -> None:
    response = upload("notes.txt", _txt(uuid.uuid4().hex), "text/plain", strategy)
    assert response.status_code == 201
    body = response.json()
    assert body["filename"] == "notes.txt" and body["chunking_strategy"] == strategy
    assert body["chunk_count"] > 0
    assert point_count(body["id"]) == body["chunk_count"]


def test_upload_pdf(upload, point_count) -> None:
    response = upload("doc.pdf", _pdf(uuid.uuid4().hex), "application/pdf", "recursive")
    assert response.status_code == 201
    assert point_count(response.json()["id"]) == response.json()["chunk_count"]


@pytest.mark.parametrize(
    ("name", "data", "content_type"),
    [("a.exe", b"MZ", "application/octet-stream"),
     ("a.pdf", b"not a pdf", "application/pdf"),
     ("a.txt", b"", "text/plain"),
     ("a.txt", b"ab\x00cd", "text/plain")],
)
def test_invalid_files_get_400(upload, name: str, data: bytes, content_type: str) -> None:
    assert upload(name, data, content_type).status_code == 400


def test_duplicate_upload_gets_409(upload) -> None:
    data = _txt(uuid.uuid4().hex)
    assert upload("a.txt", data, "text/plain").status_code == 201
    assert upload("b.txt", data, "text/plain", "recursive").status_code == 409


def test_unknown_strategy_gets_422(upload) -> None:
    assert upload("a.txt", _txt("x"), "text/plain", "semantic").status_code == 422


def test_list_and_get_document(client, upload) -> None:
    doc_id = upload("a.txt", _txt(uuid.uuid4().hex), "text/plain").json()["id"]
    assert doc_id in [d["id"] for d in client.get("/api/v1/documents").json()]
    assert client.get(f"/api/v1/documents/{doc_id}").json()["id"] == doc_id


def test_unknown_document_gets_404_and_bad_id_422(client) -> None:
    assert client.get(f"/api/v1/documents/{uuid.uuid4()}").status_code == 404
    assert client.get("/api/v1/documents/1").status_code == 422