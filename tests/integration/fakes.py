import json
from types import SimpleNamespace


class FakeGemini:
    """Stands in for the Gemini client: JSON mode is the booking extractor."""

    def __init__(self) -> None:
        self.extraction: dict = {}
        self.prompts: list[str] = []
        self.error: Exception | None = None
        self.models = self

    def generate_content(self, model, contents, config):
        if self.error:
            raise self.error
        if config.response_mime_type == "application/json":
            return SimpleNamespace(text=json.dumps(self.extraction))
        self.prompts.append(contents)
        return SimpleNamespace(text="Mocked answer")
