"""Tests for Global Search /api/v1/search across user-owned records."""

from fastapi import FastAPI
from httpx import ASGITransport, AsyncClient

from nexus_api.main import create_app
from nexus_api.modules.audit.service import AuditService
from nexus_api.modules.auth.dependencies import (
    get_audit_service,
    get_auth_repository,
)
from nexus_api.modules.memory.router import get_memory_repository
from nexus_api.modules.search.router import get_search_repository
from nexus_api.modules.tasks.router import get_tasks_repository
from tests.fakes import (
    InMemoryAuditRepo,
    InMemoryAuthRepo,
    InMemoryMemoryRepo,
    InMemorySearchRepo,
    InMemoryTasksRepo,
)


def build_search_test_app() -> FastAPI:
    app = create_app()
    auth_repo = InMemoryAuthRepo()
    audit_svc = AuditService(InMemoryAuditRepo())
    tasks_repo = InMemoryTasksRepo()
    memory_repo = InMemoryMemoryRepo()
    search_repo = InMemorySearchRepo(tasks_repo=tasks_repo, memory_repo=memory_repo)

    app.dependency_overrides[get_auth_repository] = lambda: auth_repo
    app.dependency_overrides[get_audit_service] = lambda: audit_svc
    app.dependency_overrides[get_tasks_repository] = lambda: tasks_repo
    app.dependency_overrides[get_memory_repository] = lambda: memory_repo
    app.dependency_overrides[get_search_repository] = lambda: search_repo
    return app


async def test_global_search_returns_only_authorized_user_records() -> None:
    app = build_search_test_app()

    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
        reg_a = await client.post(
            "/api/v1/auth/register",
            json={
                "email": "searcha@nexus.os",
                "username": "searcha",
                "password": "StrongPassword123!",
                "display_name": "Search A",
            },
        )
        reg_b = await client.post(
            "/api/v1/auth/register",
            json={
                "email": "searchb@nexus.os",
                "username": "searchb",
                "password": "StrongPassword123!",
                "display_name": "Search B",
            },
        )
        headers_a = {"Authorization": f"Bearer {reg_a.json()['access_token']}"}
        headers_b = {"Authorization": f"Bearer {reg_b.json()['access_token']}"}

        await client.post(
            "/api/v1/tasks",
            headers=headers_a,
            json={"title": "Cyberpunk UI Polish"},
        )
        await client.post(
            "/api/v1/memory/notes",
            headers=headers_a,
            json={"title": "Cyberpunk Tokens", "content": "Neon purple #A855F7"},
        )

        res_a = await client.get("/api/v1/search?q=Cyberpunk", headers=headers_a)
        assert res_a.status_code == 200
        types_a = {item["item_type"] for item in res_a.json()["results"]}
        assert types_a == {"task", "note"}

        res_b = await client.get("/api/v1/search?q=Cyberpunk", headers=headers_b)
        assert res_b.status_code == 200
        assert res_b.json()["results"] == []
