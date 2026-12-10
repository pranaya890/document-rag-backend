"""Document ingestion pipeline: validate, extract, chunk, embed, store."""

import hashlib
import logging
import uuid


from qdrant_client import QdrantClient
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.core.exceptions import DuplicateDocumentError
from app.database.document_repository import create_document, get_by_hash
from app.models.document import Document
from app.schemas.ingestion import ChunkingStrategy
from app.services.document.chunker import build_chunks
from app.services.document.extractor import extract_text
from app.services.embeddings.generator import embed_texts
from app.services.embeddings.qdrant_store import delete_document_chunks, store_chunks
from app.utils.file_validation import ALLOWED_TYPES, validate_file

logger = logging.getLogger(__name__)

DUPLICATE_MESSAGE = "This document has already been uploaded."
MAX_FILENAME_LENGTH = 255  # matches Document.filename column


def ingest_document(
    db: Session,
    qdrant: QdrantClient,
    filename: str,
    content_type: str,
    data: bytes,
    strategy: ChunkingStrategy,
) -> Document:
    """Run the full ingestion pipeline and return the saved Document row."""
    settings = get_settings()
    file_type = validate_file(filename, content_type, data, settings.max_upload_size_mb)
    file_hash = hashlib.sha256(data).hexdigest()
    if get_by_hash(db, file_hash) is not None:
        raise DuplicateDocumentError(DUPLICATE_MESSAGE)

    text = extract_text(file_type, data)
    document_id = uuid.uuid4()
    safe_name = filename[:MAX_FILENAME_LENGTH]
    chunks = build_chunks(text, strategy, document_id, safe_name)
    vectors = embed_texts([chunk.text for chunk in chunks])

    try:
        store_chunks(qdrant, chunks, vectors)
        return create_document(
            db,
            document_id=document_id,
            filename=safe_name,
            content_type=ALLOWED_TYPES[f".{file_type}"],
            file_hash=file_hash,
            chunking_strategy=strategy.value,
            chunk_count=len(chunks),
        )
    except IntegrityError as exc:
        # Only UNIQUE constraint on documents is file_hash: a concurrent duplicate.
        _cleanup(qdrant, document_id)
        raise DuplicateDocumentError(DUPLICATE_MESSAGE) from exc
    except Exception:
        _cleanup(qdrant, document_id)
        raise


def _cleanup(qdrant: QdrantClient, document_id: uuid.UUID) -> None:
    """Remove this document's vectors; never mask the original error."""
    try:
        delete_document_chunks(qdrant, document_id)
    except Exception:
        logger.warning("Qdrant cleanup failed for document %s", document_id)