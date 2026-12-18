"""Tests for sliding-window rate limiter dependency."""

from fastapi import APIRouter, Depends
from httpx import ASGITransport, AsyncClient

from nexus_api.core.rate_limit import rate_limit
from nexus_api.main import create_app


async def test_rate_limit_blocks_excess_requests() -> None:
    app = create_app()
    router = APIRouter()

    @router.get(
        "/api/v1/_rl-test",
        dependencies=[Depends(rate_limit(limit=2, window_seconds=60, scope="unit-test"))],
    )
    async def limited_endpoint() -> dict[str, bool]:
        return {"ok": True}

    app.include_router(router)

    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
        r1 = await client.get("/api/v1/_rl-test")
        r2 = await client.get("/api/v1/_rl-test")
        r3 = await client.get("/api/v1/_rl-test")

    assert r1.status_code == 200
    assert r2.status_code == 200
    assert r3.status_code == 429
    assert r3.json()["error"]["code"] == "RATE_LIMIT_EXCEEDED"
