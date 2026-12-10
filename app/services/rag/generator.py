"""Generate grounded answers with the Gemini API (google-genai)."""

import logging
from functools import lru_cache

import httpx
from google import genai
from google.genai import errors, types

from app.core.config import get_settings
from app.core.exceptions import LLMUnavailableError
from app.services.rag.prompt_builder import SYSTEM_INSTRUCTION

logger = logging.getLogger(__name__)

TIMEOUT_MS = 30_000
RETRY_ATTEMPTS = 3  # retries transient errors such as 503 "high demand"
UNAVAILABLE_MESSAGE = "The language model is temporarily unavailable. Please try again."
EMPTY_ANSWER = "I could not generate an answer. Please rephrase your question."


@lru_cache
def get_genai_client() -> genai.Client:
    """Return a shared Gemini client with a timeout and retries."""
    settings = get_settings()
    return genai.Client(
        api_key=settings.gemini_api_key.get_secret_value(),
        http_options=types.HttpOptions(
            timeout=TIMEOUT_MS,
            retry_options=types.HttpRetryOptions(attempts=RETRY_ATTEMPTS),
        ),
    )


def generate_answer(prompt: str) -> str:
    """Send the prompt to Gemini and return the answer text."""
    settings = get_settings()
    try:
        response = get_genai_client().models.generate_content(
            model=settings.gemini_model,
            contents=prompt,
            config=types.GenerateContentConfig(system_instruction=SYSTEM_INSTRUCTION),
        )
    except (errors.APIError, httpx.HTTPError) as exc:
        code = getattr(exc, "code", "n/a")
        logger.warning("Gemini request failed: %s (code %s)", type(exc).__name__, code)
        raise LLMUnavailableError(UNAVAILABLE_MESSAGE) from exc
    return (response.text or "").strip() or EMPTY_ANSWER
