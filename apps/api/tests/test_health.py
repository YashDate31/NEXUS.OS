"""Foundation health and error handling tests."""

from httpx import ASGITransport, AsyncClient

from nexus_api.main import app


async def test_health_endpoint_returns_ok() -> None:
    """Verify `/api/v1/health` returns service metadata and request ID header."""
    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
        response = await client.get("/api/v1/health")

    assert response.status_code == 200
    data = response.json()
    assert data["status"] == "ok"
    assert data["service"] == "NEXUS.OS"
    assert "X-Request-ID" in response.headers
