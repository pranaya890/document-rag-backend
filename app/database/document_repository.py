"""Database operations for the documents table."""

import uuid

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models.document import Document


def create_document(
    db: Session,
    document_id: uuid.UUID,
    filename: str,
    content_type: str,
    file_hash: str,
    chunking_strategy: str,
    chunk_count: int,
) -> Document:
    """Insert a document row and commit; roll back and re-raise on failure."""
    document = Document(
        id=document_id,
        filename=filename,
        content_type=content_type,
        file_hash=file_hash,
        chunking_strategy=chunking_strategy,
        chunk_count=chunk_count,
    )
    db.add(document)
    try:
        db.commit()
    except Exception:
        db.rollback()
        raise
    db.refresh(document)
    return document


def get_document(db: Session, document_id: uuid.UUID) -> Document | None:
    """Return the document with this id, or None."""
    return db.get(Document, document_id)


def list_documents(db: Session) -> list[Document]:
    """Return all documents, newest first."""
    stmt = select(Document).order_by(Document.created_at.desc())
    return list(db.scalars(stmt).all())


def get_by_hash(db: Session, file_hash: str) -> Document | None:
    """Return the document with this SHA-256 hash, or None."""
    stmt = select(Document).where(Document.file_hash == file_hash)
    return db.scalars(stmt).one_or_none()