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


async def test_readiness_endpoint_reports_dependency_status() -> None:
    """Verify `/api/v1/health/ready` returns structured status for postgres and redis."""
    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
        response = await client.get("/api/v1/health/ready")

    assert response.status_code == 200
    data = response.json()
    assert data["status"] in {"ready", "degraded"}
    assert "postgres" in data
    assert "redis" in data
    assert "ai_default_provider" in data
