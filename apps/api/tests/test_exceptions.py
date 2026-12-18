"""Tests for structured NexusError and validation error responses."""

from fastapi import APIRouter
from httpx import ASGITransport, AsyncClient

from nexus_api.core.exceptions import NexusError
from nexus_api.main import create_app


async def test_nexus_error_returns_structured_payload() -> None:
    """Verify NexusError serializes into standard error envelope with request_id."""
    test_app = create_app()
    router = APIRouter()

    @router.get("/api/v1/_test-error")
    async def trigger_error() -> None:
        raise NexusError(
            message="Resource not accessible",
            code="FORBIDDEN_RESOURCE",
            status_code=403,
            details={"resource": "note"},
        )

    test_app.include_router(router)

    async with AsyncClient(transport=ASGITransport(app=test_app), base_url="http://test") as client:
        response = await client.get("/api/v1/_test-error", headers={"X-Request-ID": "req-123"})

    assert response.status_code == 403
    assert response.headers["X-Request-ID"] == "req-123"
    body = response.json()
    assert body["error"]["code"] == "FORBIDDEN_RESOURCE"
    assert body["error"]["message"] == "Resource not accessible"
    assert body["error"]["details"] == {"resource": "note"}
    assert body["error"]["request_id"] == "req-123"
