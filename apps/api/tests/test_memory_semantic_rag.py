"""Tests for Neural Memory semantic search, related notes, Knowledge Graph, and AI RAG."""

from fastapi import FastAPI
from httpx import ASGITransport, AsyncClient

from nexus_api.main import create_app
from nexus_api.modules.ai_chat.router import get_ai_chat_repository
from nexus_api.modules.audit.service import AuditService
from nexus_api.modules.auth.dependencies import (
    get_audit_service,
    get_auth_repository,
)
from nexus_api.modules.memory.router import get_memory_repository
from nexus_api.modules.tasks.router import get_tasks_repository
from nexus_api.modules.users.router import get_users_repository
from tests.fakes import (
    InMemoryAIChatRepo,
    InMemoryAuditRepo,
    InMemoryAuthRepo,
    InMemoryMemoryRepo,
    InMemoryTasksRepo,
    InMemoryUsersRepo,
)


def build_rag_test_app() -> FastAPI:
    app = create_app()
    auth_repo = InMemoryAuthRepo()
    users_repo = InMemoryUsersRepo(auth_repo)
    audit_svc = AuditService(InMemoryAuditRepo())
    tasks_repo = InMemoryTasksRepo()
    memory_repo = InMemoryMemoryRepo()
    ai_repo = InMemoryAIChatRepo()

    app.dependency_overrides[get_auth_repository] = lambda: auth_repo
    app.dependency_overrides[get_users_repository] = lambda: users_repo
    app.dependency_overrides[get_audit_service] = lambda: audit_svc
    app.dependency_overrides[get_tasks_repository] = lambda: tasks_repo
    app.dependency_overrides[get_memory_repository] = lambda: memory_repo
    app.dependency_overrides[get_ai_chat_repository] = lambda: ai_repo
    return app


async def test_semantic_search_graph_and_isolated_ai_rag() -> None:
    app = build_rag_test_app()

    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
        reg_a = await client.post(
            "/api/v1/auth/register",
            json={
                "email": "raga@nexus.os",
                "username": "raga_user",
                "password": "StrongPassword123!",
                "display_name": "Rag A",
            },
        )
        reg_b = await client.post(
            "/api/v1/auth/register",
            json={
                "email": "ragb@nexus.os",
                "username": "ragb_user",
                "password": "StrongPassword123!",
                "display_name": "Rag B",
            },
        )
        headers_a = {"Authorization": f"Bearer {reg_a.json()['access_token']}"}
        headers_b = {"Authorization": f"Bearer {reg_b.json()['access_token']}"}

        # 1. Create two related notes for User A
        n1 = await client.post(
            "/api/v1/memory/notes",
            headers=headers_a,
            json={
                "title": "PostgreSQL pgvector HNSW Index",
                "content": "Using cosine similarity in PostgreSQL pgvector for fast recall.",
                "category": "database",
                "tag_names": ["postgres", "vector"],
            },
        )
        n2 = await client.post(
            "/api/v1/memory/notes",
            headers=headers_a,
            json={
                "title": "Hybrid Semantic Retrieval",
                "content": "Combining PostgreSQL full-text search with pgvector cosine vectors.",
                "category": "ai",
                "tag_names": ["vector", "rag"],
            },
        )
        assert n1.status_code == 201 and n2.status_code == 201
        note1_id = n1.json()["id"]

        # 2. Semantic search finds matching notes
        sem = await client.get("/api/v1/memory/search?q=pgvector cosine", headers=headers_a)
        assert sem.status_code == 200
        assert len(sem.json()) >= 1

        # 3. Related notes & Knowledge Graph
        rel = await client.get(f"/api/v1/memory/notes/{note1_id}/related", headers=headers_a)
        assert rel.status_code == 200
        assert any(hit["note"]["id"] == n2.json()["id"] for hit in rel.json())

        graph = await client.get("/api/v1/memory/graph", headers=headers_a)
        assert graph.status_code == 200
        g_data = graph.json()
        assert len(g_data["nodes"]) >= 5  # 2 notes + 3 tags
        assert len(g_data["edges"]) >= 4

        # 4. NEXUS AI streams RAG citations for User A, NOT User B
        conv_a = (
            await client.post(
                "/api/v1/ai/conversations",
                headers=headers_a,
                json={"title": "RAG Test"},
            )
        ).json()["id"]
        stream_a = await client.post(
            f"/api/v1/ai/conversations/{conv_a}/messages/stream",
            headers=headers_a,
            json={"content": "How do we use pgvector cosine similarity?", "use_rag": True},
        )
        assert "event: citation" in stream_a.text
        assert "PostgreSQL pgvector HNSW Index" in stream_a.text

        conv_b = (
            await client.post(
                "/api/v1/ai/conversations",
                headers=headers_b,
                json={"title": "User B Chat"},
            )
        ).json()["id"]
        stream_b = await client.post(
            f"/api/v1/ai/conversations/{conv_b}/messages/stream",
            headers=headers_b,
            json={"content": "pgvector cosine", "use_rag": True},
        )
        assert "PostgreSQL pgvector HNSW Index" not in stream_b.text
