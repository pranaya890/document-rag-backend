"""Document ingestion endpoints: upload, list and fetch metadata."""

import logging
import uuid
from typing import Annotated

from fastapi import APIRouter, Depends, File, Form, HTTPException, UploadFile, status
from qdrant_client import QdrantClient
from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.core.exceptions import DuplicateDocumentError, InvalidFileError
from app.database.document_repository import get_document, list_documents
from app.database.postgres import get_db
from app.database.qdrant import get_qdrant
from app.models.document import Document
from app.schemas.ingestion import ChunkingStrategy, DocumentResponse
from app.services.document.ingestion import ingest_document

logger = logging.getLogger(__name__)
router = APIRouter(prefix="/api/v1/documents", tags=["documents"])

DbSession = Annotated[Session, Depends(get_db)]


@router.post("/upload", response_model=DocumentResponse,
             status_code=status.HTTP_201_CREATED)
def upload_document(
    file: Annotated[UploadFile, File(description="A .pdf or .txt file")],
    strategy: Annotated[ChunkingStrategy, Form()],
    db: DbSession,
    qdrant: Annotated[QdrantClient, Depends(get_qdrant)],
) -> Document:
    """Validate, chunk, embed and store an uploaded document."""
    max_bytes = get_settings().max_upload_size_mb * 1024 * 1024
    data = file.file.read(max_bytes + 1)  # +1 byte lets validation detect oversize
    try:
        return ingest_document(db, qdrant, file.filename or "",
                               file.content_type or "", data, strategy)
    except InvalidFileError as exc:
        raise HTTPException(status.HTTP_400_BAD_REQUEST, str(exc)) from exc
    except DuplicateDocumentError as exc:
        raise HTTPException(status.HTTP_409_CONFLICT, str(exc)) from exc
    except Exception as exc:
        logger.exception("Document ingestion failed")
        raise HTTPException(status.HTTP_500_INTERNAL_SERVER_ERROR,
                            "Could not process the document.") from exc


@router.get("", response_model=list[DocumentResponse])
def get_documents(db: DbSession) -> list[Document]:
    """List all ingested documents, newest first."""
    return list_documents(db)


@router.get("/{document_id}", response_model=DocumentResponse)
def get_document_by_id(document_id: uuid.UUID, db: DbSession) -> Document:
    """Return one document's metadata or 404."""
    document = get_document(db, document_id)
    if document is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Document not found.")
    return document