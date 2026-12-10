import uuid
from enum import Enum

from pydantic import BaseModel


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