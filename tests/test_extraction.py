import pymupdf
import pytest

from app.core.exceptions import InvalidFileError
from app.services.document.extractor import extract_text


def _pdf(*pages: str, **save_args: object) -> bytes:
    doc = pymupdf.open()
    for text in pages:
        page = doc.new_page()
        if text:
            page.insert_text((72, 72), text)
    return doc.tobytes(**save_args)


def test_pdf_pages_are_joined() -> None:
    data = _pdf("Hello from page one.", "Second page text.")
    assert extract_text("pdf", data) == "Hello from page one.\n\nSecond page text."


def test_pdf_without_text_is_rejected() -> None:
    with pytest.raises(InvalidFileError):
        extract_text("pdf", _pdf(""))


def test_encrypted_pdf_is_rejected() -> None:
    locked = _pdf(
        "secret",
        encryption=pymupdf.PDF_ENCRYPT_AES_256,
        user_pw="pw",
        owner_pw="pw",
    )
    with pytest.raises(InvalidFileError):
        extract_text("pdf", locked)


def test_corrupt_pdf_is_rejected() -> None:
    with pytest.raises(InvalidFileError):
        extract_text("pdf", b"%PDF-1.4 garbage")


@pytest.mark.parametrize(
    ("data", "expected"),
    [
        (b"Hello world.", "Hello world."),
        (b"\xef\xbb\xbfBOM text", "BOM text"),
        (b"line1\r\nline2\r\n", "line1\nline2"),
    ],
)
def test_txt_decoding(data: bytes, expected: str) -> None:
    assert extract_text("txt", data) == expected


@pytest.mark.parametrize("data", [b"   \n\n  ", b"\xff\xfe\xfa"])
def test_bad_txt_is_rejected(data: bytes) -> None:
    with pytest.raises(InvalidFileError):
        extract_text("txt", data)


def test_unknown_type_is_rejected() -> None:
    with pytest.raises(InvalidFileError):
        extract_text("docx", b"anything")