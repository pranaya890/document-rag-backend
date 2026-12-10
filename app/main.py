from collections.abc import AsyncIterator
from contextlib import asynccontextmanager

from fastapi import FastAPI

import app.models.booking  # noqa: F401
import app.models.document  # noqa: F401
from app.api.chat import router as chat_router
from app.api.health import router as health_router
from app.api.ingestion import router as ingestion_router
from app.database.postgres import Base, engine
from app.database.qdrant import ensure_collection, get_qdrant
from app.api.bookings import router as bookings_router


@asynccontextmanager
async def lifespan(_: FastAPI) -> AsyncIterator[None]:
    """Prepare PostgreSQL tables and the Qdrant collection at startup."""
    Base.metadata.create_all(engine)
    ensure_collection(get_qdrant())
    yield


app = FastAPI(
    title="Document RAG Backend",
    description="Document ingestion and conversational RAG with interview booking.",
    version="0.1.0",
    lifespan=lifespan,
)
app.include_router(health_router)
app.include_router(ingestion_router)
app.include_router(chat_router)
app.include_router(bookings_router)

@app.get("/health", tags=["health"])
def health_check() -> dict[str, str]:
    """Report that the API is running."""
    return {"status": "ok"}