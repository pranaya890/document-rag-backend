import pymupdf

from app.core.exceptions import InvalidFileError


def extract_pdf_text(data: bytes) -> str:
    """Extract the text of every page of a PDF given as bytes."""
    try:
        with pymupdf.open(stream=data, filetype="pdf") as pdf:
            if pdf.needs_pass:
                raise InvalidFileError("Password-protected PDFs are not supported.")
            pages = [page.get_text().strip() for page in pdf]
    except InvalidFileError:
        raise
    except Exception:
        raise InvalidFileError("The PDF could not be read.") from None
    text = "\n\n".join(page for page in pages if page)
    if not text:
        raise InvalidFileError("The PDF contains no extractable text.")
    return text