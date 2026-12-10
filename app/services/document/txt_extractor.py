from app.core.exceptions import InvalidFileError


def extract_txt_text(data: bytes) -> str:
    """Decode a UTF-8 text file given as bytes."""
    try:
        text = data.decode("utf-8-sig")
    except UnicodeDecodeError:
        raise InvalidFileError("Text files must be UTF-8 encoded.") from None
    text = text.replace("\r\n", "\n").strip()
    if not text:
        raise InvalidFileError("The text file contains no text.")
    return text