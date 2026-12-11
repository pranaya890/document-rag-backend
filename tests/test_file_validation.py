import pytest

from app.core.exceptions import InvalidFileError
from app.utils.file_validation import validate_file

MB = 1024 * 1024


@pytest.mark.parametrize(
    ("name", "ctype", "data", "expected"),
    [
        ("a.pdf", "application/pdf", b"%PDF-1.4 x", "pdf"),
        ("A.PDF", "application/pdf", b"%PDF-1.7", "pdf"),
        ("a.txt", "text/plain", "héllo".encode(), "txt"),
        ("a.txt", "text/plain; charset=utf-8", b"hi", "txt"),
        ("../../etc/x.txt", "text/plain", b"hi", "txt"),
    ],
)
def test_accepts_valid_files(name: str, ctype: str, data: bytes, expected: str) -> None:
    assert validate_file(name, ctype, data, 10) == expected


@pytest.mark.parametrize(
    ("name", "ctype", "data", "max_mb"),
    [
        ("a.exe", "application/octet-stream", b"MZ", 10),
        ("a.pdf", "text/plain", b"%PDF-1.4", 10),
        ("a.txt", "text/plain", b"", 10),
        ("a.txt", "text/plain", b"x" * (2 * MB), 1),
        ("a.pdf", "application/pdf", b"not a pdf", 10),
        ("a.txt", "text/plain", b"ab\x00cd", 10),
        ("a.txt", "text/plain", b"\xff\xfe\xfa", 10),
    ],
)
def test_rejects_invalid_files(name: str, ctype: str, data: bytes, max_mb: int) -> None:
    with pytest.raises(InvalidFileError):
        validate_file(name, ctype, data, max_mb)