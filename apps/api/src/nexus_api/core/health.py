"""System liveness and dependency readiness endpoints."""

from datetime import UTC, datetime

from fastapi import APIRouter
from redis.asyncio import Redis
from sqlalchemy import text

from nexus_api import __version__
from nexus_api.core.config import get_settings
from nexus_api.core.database import get_engine

router = APIRouter(tags=["system"])


@router.get("/health")
async def health_check() -> dict[str, str]:
    """Fast liveness check."""
    settings = get_settings()
    return {
        "status": "ok",
        "service": settings.app_name,
        "version": __version__,
        "environment": settings.app_env,
        "timestamp": datetime.now(UTC).isoformat(),
    }


@router.get("/health/ready")
async def readiness_check() -> dict[str, object]:
    """Check PostgreSQL and Redis reachability without crashing when offline."""
    settings = get_settings()
    db_status = "disconnected"
    redis_status = "disconnected"

    try:
        async with get_engine().connect() as conn:
            await conn.execute(text("SELECT 1"))
            db_status = "connected"
    except Exception:
        db_status = "disconnected"

    try:
        client: Redis = Redis.from_url(settings.redis_url, socket_connect_timeout=1.0)
        try:
            if await client.ping():
                redis_status = "connected"
        finally:
            await client.aclose()
    except Exception:
        redis_status = "disconnected"

    overall = "ready" if db_status == "connected" and redis_status == "connected" else "degraded"
    return {
        "status": overall,
        "postgres": db_status,
        "redis": redis_status,
        "ai_default_provider": settings.ai_default_provider,
        "timestamp": datetime.now(UTC).isoformat(),
    }
