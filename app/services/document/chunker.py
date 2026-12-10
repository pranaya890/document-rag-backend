from langchain_text_splitters import (
    CharacterTextSplitter,
    RecursiveCharacterTextSplitter,
)

import uuid
from collections.abc import Callable

from langchain_text_splitters import (
    CharacterTextSplitter,
    RecursiveCharacterTextSplitter,
)

from app.schemas.ingestion import Chunk, ChunkingStrategy


def _check_sizes(chunk_size: int, overlap: int) -> None:
    """Raise ValueError unless 0 <= overlap < chunk_size."""
    if chunk_size <= 0 or not 0 <= overlap < chunk_size:
        raise ValueError("overlap must be >= 0 and smaller than chunk_size > 0")


def chunk_fixed(text: str, chunk_size: int = 500, overlap: int = 50) -> list[str]:
    """Split text into fixed-size character chunks with overlap."""
    _check_sizes(chunk_size, overlap)
    splitter = CharacterTextSplitter(
        separator="",
        chunk_size=chunk_size,
        chunk_overlap=overlap,
        keep_separator=False,
        strip_whitespace=False,
    )
    return splitter.split_text(text)


def chunk_recursive(text: str, chunk_size: int = 500, overlap: int = 50) -> list[str]:
    """Split text on paragraph, line, then word boundaries where possible."""
    _check_sizes(chunk_size, overlap)
    splitter = RecursiveCharacterTextSplitter(
        chunk_size=chunk_size, chunk_overlap=overlap
    )
    return splitter.split_text(text)

SPLITTERS: dict[ChunkingStrategy, Callable[[str], list[str]]] = {
    ChunkingStrategy.FIXED: chunk_fixed,
    ChunkingStrategy.RECURSIVE: chunk_recursive,
}


def build_chunks(
    text: str, strategy: ChunkingStrategy, document_id: uuid.UUID, filename: str
) -> list[Chunk]:
    """Split text with the chosen strategy and attach metadata to each chunk."""
    pieces = [piece for piece in SPLITTERS[strategy](text) if piece.strip()]
    return [
        Chunk(
            document_id=document_id,
            filename=filename,
            chunk_index=index,
            strategy=strategy,
            text=piece,
        )
        for index, piece in enumerate(pieces)
    ]