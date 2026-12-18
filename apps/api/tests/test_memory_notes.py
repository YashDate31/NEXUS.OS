"""Tests for Neural Memory Notes & Tags CRUD, filtering, and cross-user isolation."""

from fastapi import FastAPI
from httpx import ASGITransport, AsyncClient

from nexus_api.main import create_app
from nexus_api.modules.audit.service import AuditService
from nexus_api.modules.auth.dependencies import (
    get_audit_service,
    get_auth_repository,
)
from nexus_api.modules.memory.router import get_memory_repository
from tests.fakes import InMemoryAuditRepo, InMemoryAuthRepo, InMemoryMemoryRepo


def build_memory_test_app() -> FastAPI:
    app = create_app()
    auth_repo = InMemoryAuthRepo()
    audit_svc = AuditService(InMemoryAuditRepo())
    memory_repo = InMemoryMemoryRepo()

    app.dependency_overrides[get_auth_repository] = lambda: auth_repo
    app.dependency_overrides[get_audit_service] = lambda: audit_svc
    app.dependency_overrides[get_memory_repository] = lambda: memory_repo
    return app


async def test_notes_tags_search_and_isolation() -> None:
    app = build_memory_test_app()

    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
        reg_a = await client.post(
            "/api/v1/auth/register",
            json={
                "email": "memuser1@nexus.os",
                "username": "memuser1",
                "password": "StrongPassword123!",
                "display_name": "M1",
            },
        )
        reg_b = await client.post(
            "/api/v1/auth/register",
            json={
                "email": "memuser2@nexus.os",
                "username": "memuser2",
                "password": "StrongPassword123!",
                "display_name": "M2",
            },
        )
        headers_a = {"Authorization": f"Bearer {reg_a.json()['access_token']}"}
        headers_b = {"Authorization": f"Bearer {reg_b.json()['access_token']}"}

        n1 = await client.post(
            "/api/v1/memory/notes",
            headers=headers_a,
            json={
                "title": "Vector Embeddings Architecture",
                "content": "Using pgvector HNSW cosine distance for semantic recall.",
                "category": "architecture",
                "is_pinned": True,
                "tag_names": ["pgvector", "ai"],
            },
        )
        assert n1.status_code == 201
        note_id = n1.json()["id"]
        assert {t["name"] for t in n1.json()["tags"]} == {"pgvector", "ai"}

        # Search by tag & query
        by_tag = (await client.get("/api/v1/memory/notes?tag=pgvector", headers=headers_a)).json()
        assert len(by_tag) == 1

        by_query = (await client.get("/api/v1/memory/notes?q=cosine", headers=headers_a)).json()
        assert len(by_query) == 1

        # Cross-user isolation
        assert (
            await client.get(f"/api/v1/memory/notes/{note_id}", headers=headers_b)
        ).status_code == 404
        assert (
            await client.delete(f"/api/v1/memory/notes/{note_id}", headers=headers_b)
        ).status_code == 404
