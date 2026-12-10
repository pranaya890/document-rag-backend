from fastapi import FastAPI

from app.core.config import get_settings

settings = get_settings()

app = FastAPI(
    title="Document RAG Backend",
    description="Document ingestion and conversational RAG with interview booking.",
    version="0.1.0",
)


@app.get("/health", tags=["health"])
def health_check() -> dict[str, str]:
    """Report that the API is running."""
    return {"status": "ok"}