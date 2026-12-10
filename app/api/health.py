from fastapi import APIRouter, Depends, Response, status
from qdrant_client import QdrantClient
from redis import Redis
from sqlalchemy import text
from sqlalchemy.orm import Session

from app.database.postgres import get_db
from app.database.qdrant import get_qdrant
from app.database.redis import get_redis

router = APIRouter(tags=["health"])


@router.get("/health/ready")
def readiness_check(
    response: Response,
    db: Session = Depends(get_db),
    redis_client: Redis = Depends(get_redis),
    qdrant: QdrantClient = Depends(get_qdrant),
) -> dict[str, str]:
    """Report whether PostgreSQL, Redis and Qdrant are reachable."""
    checks = {
        "postgres": lambda: db.execute(text("SELECT 1")),
        "redis": redis_client.ping,
        "qdrant": qdrant.get_collections,
    }
    result: dict[str, str] = {}
    for name, check in checks.items():
        try:
            check()
            result[name] = "up"
        except Exception:
            result[name] = "down"
    if "down" in result.values():
        response.status_code = status.HTTP_503_SERVICE_UNAVAILABLE
    return result