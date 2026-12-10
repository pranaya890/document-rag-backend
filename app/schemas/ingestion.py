import uuid
from enum import Enum
from datetime import datetime
from pydantic import BaseModel, ConfigDict


class ChunkingStrategy(str, Enum):
    """The two supported chunking strategies."""

    FIXED = "fixed"
    RECURSIVE = "recursive"


class Chunk(BaseModel):
    """A piece of a document, with the metadata stored alongside its vector."""

    document_id: uuid.UUID
    filename: str
    chunk_index: int
    strategy: ChunkingStrategy
    text: str




class DocumentResponse(BaseModel):
    """Public metadata for an ingested document."""

    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    filename: str
    content_type: str
    chunking_strategy: ChunkingStrategy
    chunk_count: int
    created_at: datetime