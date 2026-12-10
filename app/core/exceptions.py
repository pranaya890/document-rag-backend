class InvalidFileError(Exception):
    """Raised when an uploaded file fails validation."""


class DuplicateDocumentError(Exception):
    """Raised when a file with the same SHA-256 hash was already ingested."""


class LLMUnavailableError(Exception):
    """Raised when the language model cannot produce a response."""
