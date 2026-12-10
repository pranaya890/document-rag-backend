from collections.abc import Callable

from app.core.exceptions import InvalidFileError
from app.services.document.pdf_extractor import extract_pdf_text
from app.services.document.txt_extractor import extract_txt_text

EXTRACTORS: dict[str, Callable[[bytes], str]] = {
    "pdf": extract_pdf_text,
    "txt": extract_txt_text,
}


def extract_text(file_type: str, data: bytes) -> str:
    """Extract text from file bytes using the extractor for the file type."""
    extractor = EXTRACTORS.get(file_type)
    if extractor is None:
        raise InvalidFileError("Unsupported file type.")
    return extractor(data)