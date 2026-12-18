"""Tests for Command Center /api/v1/dashboard endpoint and user scoping."""

from uuid import UUID, uuid4

from fastapi import FastAPI
from httpx import ASGITransport, AsyncClient

from nexus_api.main import create_app
from nexus_api.modules.audit.service import AuditService
from nexus_api.modules.auth.dependencies import (
    get_audit_service,
    get_auth_repository,
)
from nexus_api.modules.dashboard.router import get_dashboard_repository
from nexus_api.modules.dashboard.schemas import PendingTaskItem
from tests.fakes import InMemoryAuditRepo, InMemoryAuthRepo, InMemoryDashboardRepo


def build_dashboard_test_app() -> tuple[FastAPI, InMemoryDashboardRepo]:
    app = create_app()
    auth_repo = InMemoryAuthRepo()
    audit_repo = InMemoryAuditRepo()
    audit_svc = AuditService(audit_repo)
    dash_repo = InMemoryDashboardRepo(auth_repo=auth_repo, audit_repo=audit_repo)

    app.dependency_overrides[get_auth_repository] = lambda: auth_repo
    app.dependency_overrides[get_audit_service] = lambda: audit_svc
    app.dependency_overrides[get_dashboard_repository] = lambda: dash_repo
    return app, dash_repo


async def test_dashboard_requires_auth_and_isolates_users() -> None:
    app, dash_repo = build_dashboard_test_app()

    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
        unauth = await client.get("/api/v1/dashboard")
        assert unauth.status_code == 401

        reg_a = await client.post(
            "/api/v1/auth/register",
            json={
                "email": "usera@nexus.os",
                "username": "usera",
                "password": "StrongPassword123!",
                "display_name": "User A",
            },
        )
        reg_b = await client.post(
            "/api/v1/auth/register",
            json={
                "email": "userb@nexus.os",
                "username": "userb",
                "password": "StrongPassword123!",
                "display_name": "User B",
            },
        )
        token_a = reg_a.json()["access_token"]
        user_a_id = UUID(reg_a.json()["user"]["id"])
        token_b = reg_b.json()["access_token"]

        dash_repo.pending_tasks_by_user[user_a_id] = [
            PendingTaskItem(
                id=uuid4(),
                title="Deploy pgvector cluster",
                status="todo",
                priority="high",
                due_date=None,
                project_id=None,
            )
        ]

        res_a = await client.get(
            "/api/v1/dashboard", headers={"Authorization": f"Bearer {token_a}"}
        )
        assert res_a.status_code == 200
        data_a = res_a.json()
        assert data_a["stats"]["tasks_pending"] == 1
        assert data_a["pending_tasks"][0]["title"] == "Deploy pgvector cluster"
        assert len(data_a["recent_activities"]) >= 1

        res_b = await client.get(
            "/api/v1/dashboard", headers={"Authorization": f"Bearer {token_b}"}
        )
        assert res_b.status_code == 200
        data_b = res_b.json()
        assert data_b["stats"]["tasks_pending"] == 0
        assert data_b["pending_tasks"] == []
