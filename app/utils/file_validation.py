from pathlib import Path
from app.core.exceptions import InvalidFileError

ALLOWED_TYPES: dict[str, str] = {
    ".pdf": "application/pdf",
    ".txt": "text/plain",
}


def validate_file(
    filename: str, content_type: str, data: bytes, max_size_mb: int
) -> str:
    """Validate an upload and return its file type ("pdf" or "txt")."""
    extension = Path(filename).suffix.lower()
    if extension not in ALLOWED_TYPES:
        raise InvalidFileError("Only .pdf and .txt files are allowed.")
    if content_type.split(";")[0].strip() != ALLOWED_TYPES[extension]:
        raise InvalidFileError("Content type does not match the file extension.")
    if not data:
        raise InvalidFileError("The file is empty.")
    if len(data) > max_size_mb * 1024 * 1024:
        raise InvalidFileError(f"File is larger than {max_size_mb} MB.")
    if extension == ".pdf" and not data.startswith(b"%PDF-"):
        raise InvalidFileError("File content is not a valid PDF.")
    if extension == ".txt":
        _check_text(data)
    return extension.lstrip(".")


def _check_text(data: bytes) -> None:
    """Reject binary data and non-UTF-8 text."""
    if b"\x00" in data:
        raise InvalidFileError("File content is not plain text.")
    try:
        data.decode("utf-8")
    except UnicodeDecodeError:
        raise InvalidFileError("Text files must be UTF-8 encoded.") from None