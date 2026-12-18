"""Tests for Projects and Tasks CRUD, progress rollups, and cross-user isolation."""

from fastapi import FastAPI
from httpx import ASGITransport, AsyncClient

from nexus_api.main import create_app
from nexus_api.modules.audit.service import AuditService
from nexus_api.modules.auth.dependencies import (
    get_audit_service,
    get_auth_repository,
)
from nexus_api.modules.tasks.router import get_tasks_repository
from tests.fakes import InMemoryAuditRepo, InMemoryAuthRepo, InMemoryTasksRepo


def build_tasks_test_app() -> FastAPI:
    app = create_app()
    auth_repo = InMemoryAuthRepo()
    audit_svc = AuditService(InMemoryAuditRepo())
    tasks_repo = InMemoryTasksRepo()

    app.dependency_overrides[get_auth_repository] = lambda: auth_repo
    app.dependency_overrides[get_audit_service] = lambda: audit_svc
    app.dependency_overrides[get_tasks_repository] = lambda: tasks_repo
    return app


async def test_projects_tasks_crud_rollup_and_isolation() -> None:
    app = build_tasks_test_app()

    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
        reg_a = await client.post(
            "/api/v1/auth/register",
            json={
                "email": "alpha@nexus.os",
                "username": "alpha",
                "password": "StrongPassword123!",
                "display_name": "Alpha",
            },
        )
        reg_b = await client.post(
            "/api/v1/auth/register",
            json={
                "email": "beta@nexus.os",
                "username": "beta",
                "password": "StrongPassword123!",
                "display_name": "Beta",
            },
        )
        headers_a = {"Authorization": f"Bearer {reg_a.json()['access_token']}"}
        headers_b = {"Authorization": f"Bearer {reg_b.json()['access_token']}"}

        # 1. User A creates a project and 2 tasks
        p_res = await client.post(
            "/api/v1/projects",
            headers=headers_a,
            json={"name": "NEXUS Core", "description": "OS kernel", "color": "#A855F7"},
        )
        assert p_res.status_code == 201
        project_id = p_res.json()["id"]

        t1 = await client.post(
            "/api/v1/tasks",
            headers=headers_a,
            json={"title": "Build Kanban", "project_id": project_id, "priority": "high"},
        )
        t2 = await client.post(
            "/api/v1/tasks",
            headers=headers_a,
            json={"title": "Build Calendar", "project_id": project_id, "priority": "medium"},
        )
        assert t1.status_code == 201
        assert t2.status_code == 201
        task1_id = t1.json()["id"]

        # 2. Complete task 1 and check project progress rollup == 50%
        upd = await client.patch(
            f"/api/v1/tasks/{task1_id}",
            headers=headers_a,
            json={"status": "done"},
        )
        assert upd.status_code == 200
        assert upd.json()["completed_at"] is not None

        projs = (await client.get("/api/v1/projects", headers=headers_a)).json()
        assert projs[0]["total_tasks"] == 2
        assert projs[0]["completed_tasks"] == 1
        assert projs[0]["progress_pct"] == 50

        # 3. Filter tasks
        high_tasks = (await client.get("/api/v1/tasks?priority=high", headers=headers_a)).json()
        assert len(high_tasks) == 1

        # 4. Cross-user isolation: User B cannot touch User A's project or task
        assert (
            await client.patch(
                f"/api/v1/tasks/{task1_id}", headers=headers_b, json={"status": "todo"}
            )
        ).status_code == 404
        assert (
            await client.post(
                "/api/v1/tasks",
                headers=headers_b,
                json={"title": "Hijack", "project_id": project_id},
            )
        ).status_code == 404
        assert (
            await client.delete(f"/api/v1/projects/{project_id}", headers=headers_b)
        ).status_code == 404
