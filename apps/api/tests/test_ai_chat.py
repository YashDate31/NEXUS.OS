"""Tests for NEXUS AI streaming, confirmation-gated tool execution, and isolation."""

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


def build_ai_test_app() -> tuple[FastAPI, InMemoryTasksRepo, InMemoryMemoryRepo]:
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
    return app, tasks_repo, memory_repo


async def test_ai_streaming_tool_confirmation_and_isolation() -> None:
    app, tasks_repo, memory_repo = build_ai_test_app()

    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
        reg_a = await client.post(
            "/api/v1/auth/register",
            json={
                "email": "aia@nexus.os",
                "username": "aia_user",
                "password": "StrongPassword123!",
                "display_name": "AI A",
            },
        )
        reg_b = await client.post(
            "/api/v1/auth/register",
            json={
                "email": "aib@nexus.os",
                "username": "aib_user",
                "password": "StrongPassword123!",
                "display_name": "AI B",
            },
        )
        headers_a = {"Authorization": f"Bearer {reg_a.json()['access_token']}"}
        headers_b = {"Authorization": f"Bearer {reg_b.json()['access_token']}"}

        providers = (await client.get("/api/v1/ai/providers")).json()
        assert "mock" in providers

        # 1. Create conversation and stream reply
        conv_res = await client.post(
            "/api/v1/ai/conversations",
            headers=headers_a,
            json={"title": "New Conversation", "provider": "mock", "model": "nexus-mock-v1"},
        )
        assert conv_res.status_code == 201
        conv_id = conv_res.json()["id"]

        stream_res = await client.post(
            f"/api/v1/ai/conversations/{conv_id}/messages/stream",
            headers=headers_a,
            json={"content": "Explain pgvector indexing"},
        )
        assert stream_res.status_code == 200
        assert "event: token" in stream_res.text
        assert "event: done" in stream_res.text

        # 2. Write tool proposal pauses for confirmation before mutating tasks
        tool_stream = await client.post(
            f"/api/v1/ai/conversations/{conv_id}/messages/stream",
            headers=headers_a,
            json={"content": "create task Deploy Vector Index"},
        )
        assert "event: tool_confirmation_required" in tool_stream.text
        assert len(tasks_repo.tasks) == 0

        # 3. Confirming executes the write tool
        conf = await client.post(
            f"/api/v1/ai/conversations/{conv_id}/tool-calls/call_mock_create_task/confirm",
            headers=headers_a,
        )
        assert conf.status_code == 200
        assert conf.json()["status"] == "executed"
        assert len(tasks_repo.tasks) == 1

        # 4. Rejecting a write tool leaves memory untouched
        rej_stream = await client.post(
            f"/api/v1/ai/conversations/{conv_id}/messages/stream",
            headers=headers_a,
            json={"content": "save note Do not store this"},
        )
        assert "event: tool_confirmation_required" in rej_stream.text
        rej = await client.post(
            f"/api/v1/ai/conversations/{conv_id}/tool-calls/call_mock_save_note/reject",
            headers=headers_a,
        )
        assert rej.status_code == 200
        assert rej.json()["status"] == "rejected"
        assert len(memory_repo.notes) == 0

        # 5. Missing API key returns clean SSE error event
        await client.patch(
            f"/api/v1/ai/conversations/{conv_id}",
            headers=headers_a,
            json={"provider": "openai", "model": "gpt-4o-mini"},
        )
        err_stream = await client.post(
            f"/api/v1/ai/conversations/{conv_id}/messages/stream",
            headers=headers_a,
            json={"content": "Hello OpenAI"},
        )
        assert "AI_KEY_MISSING" in err_stream.text

        # 6. Cross-user isolation
        assert (
            await client.get(f"/api/v1/ai/conversations/{conv_id}/messages", headers=headers_b)
        ).status_code == 404
