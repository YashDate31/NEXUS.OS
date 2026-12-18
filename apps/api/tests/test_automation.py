"""Tests for Automation Studio DAG validation, execution engine, logs, and isolation."""

from fastapi import FastAPI
from httpx import ASGITransport, AsyncClient

from nexus_api.main import create_app
from nexus_api.modules.audit.service import AuditService
from nexus_api.modules.auth.dependencies import (
    get_audit_service,
    get_auth_repository,
)
from nexus_api.modules.automation.router import get_automation_repository
from nexus_api.modules.memory.router import get_memory_repository
from nexus_api.modules.tasks.router import get_tasks_repository
from tests.fakes import (
    InMemoryAuditRepo,
    InMemoryAuthRepo,
    InMemoryAutomationRepo,
    InMemoryMemoryRepo,
    InMemoryTasksRepo,
)


def build_automation_test_app() -> tuple[FastAPI, InMemoryTasksRepo, InMemoryMemoryRepo]:
    app = create_app()
    auth_repo = InMemoryAuthRepo()
    audit_svc = AuditService(InMemoryAuditRepo())
    tasks_repo = InMemoryTasksRepo()
    memory_repo = InMemoryMemoryRepo()
    auto_repo = InMemoryAutomationRepo()

    app.dependency_overrides[get_auth_repository] = lambda: auth_repo
    app.dependency_overrides[get_audit_service] = lambda: audit_svc
    app.dependency_overrides[get_tasks_repository] = lambda: tasks_repo
    app.dependency_overrides[get_memory_repository] = lambda: memory_repo
    app.dependency_overrides[get_automation_repository] = lambda: auto_repo
    return app, tasks_repo, memory_repo


async def test_automation_dag_validation_execution_and_isolation() -> None:
    app, tasks_repo, memory_repo = build_automation_test_app()

    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
        reg_a = await client.post(
            "/api/v1/auth/register",
            json={
                "email": "autoa@nexus.os",
                "username": "autoa",
                "password": "StrongPassword123!",
                "display_name": "Auto A",
            },
        )
        reg_b = await client.post(
            "/api/v1/auth/register",
            json={
                "email": "autob@nexus.os",
                "username": "autob",
                "password": "StrongPassword123!",
                "display_name": "Auto B",
            },
        )
        headers_a = {"Authorization": f"Bearer {reg_a.json()['access_token']}"}
        headers_b = {"Authorization": f"Bearer {reg_b.json()['access_token']}"}

        # 1. Node catalog lists all 6 core node types
        node_types = (await client.get("/api/v1/automation/node-types")).json()
        assert len(node_types) == 6

        # 2. Cycle rejection
        cyc = await client.post(
            "/api/v1/automation/workflows",
            headers=headers_a,
            json={
                "name": "Cyclic Flow",
                "nodes": [
                    {"id": "n1", "type": "trigger.manual", "config": {}},
                    {"id": "n2", "type": "ai.prompt", "config": {"prompt": "hi"}},
                ],
                "edges": [
                    {"source": "n1", "target": "n2"},
                    {"source": "n2", "target": "n1"},
                ],
            },
        )
        assert cyc.status_code == 400
        assert cyc.json()["error"]["code"] == "WORKFLOW_CYCLE"

        # 3. Valid DAG with AI -> Condition -> Task (true) and Note (false)
        wf_res = await client.post(
            "/api/v1/automation/workflows",
            headers=headers_a,
            json={
                "name": "AI Triage Pipeline",
                "trigger_type": "manual",
                "nodes": [
                    {"id": "trig_1", "type": "trigger.manual", "config": {}},
                    {
                        "id": "ai_1",
                        "type": "ai.prompt",
                        "config": {"prompt": "Summarize deployment readiness"},
                    },
                    {
                        "id": "cond_1",
                        "type": "condition.branch",
                        "config": {
                            "left": "{{ai_1.output}}",
                            "operator": "contains",
                            "right": "operational",
                        },
                    },
                    {
                        "id": "task_1",
                        "type": "task.create",
                        "config": {"title": "Ship Release: {{ai_1.output}}", "priority": "high"},
                    },
                    {
                        "id": "note_1",
                        "type": "note.save",
                        "config": {"title": "Skipped Branch", "content": "Not run"},
                    },
                ],
                "edges": [
                    {"source": "trig_1", "target": "ai_1"},
                    {"source": "ai_1", "target": "cond_1"},
                    {"source": "cond_1", "target": "task_1", "sourceHandle": "true"},
                    {"source": "cond_1", "target": "note_1", "sourceHandle": "false"},
                ],
            },
        )
        assert wf_res.status_code == 201
        wf_id = wf_res.json()["id"]

        # 4. Run workflow and verify step logs + task created + false branch skipped
        run_res = await client.post(
            f"/api/v1/automation/workflows/{wf_id}/run",
            headers=headers_a,
            json={"input_payload": {"env": "prod"}},
        )
        assert run_res.status_code == 200
        run_data = run_res.json()
        assert run_data["status"] == "completed"
        statuses = {log["node_id"]: log["status"] for log in run_data["logs"]}
        assert statuses["task_1"] == "completed"
        assert statuses["note_1"] == "skipped"
        assert len(tasks_repo.tasks) == 1
        assert len(memory_repo.notes) == 0

        # 5. Cross-user isolation
        assert (
            await client.post(f"/api/v1/automation/workflows/{wf_id}/run", headers=headers_b)
        ).status_code == 404
