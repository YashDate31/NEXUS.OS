"""Business logic for Automation Studio workflows and execution runs."""

from typing import Any, Protocol
from uuid import UUID

from croniter import croniter

from nexus_api.core.exceptions import NexusError
from nexus_api.modules.audit.service import AuditService
from nexus_api.modules.automation.engine import WorkflowEngine, validate_dag
from nexus_api.modules.automation.models import Workflow, WorkflowRun
from nexus_api.modules.automation.schemas import WorkflowCreate, WorkflowUpdate
from nexus_api.modules.memory.service import MemoryService
from nexus_api.modules.tasks.service import TasksService


class AutomationRepoProtocol(Protocol):
    """Contract for AutomationRepository."""

    async def list_workflows(self, *, user_id: UUID) -> list[Workflow]: ...

    async def get_workflow(self, *, user_id: UUID, workflow_id: UUID) -> Workflow | None: ...

    async def create_workflow(
        self,
        *,
        user_id: UUID,
        name: str,
        description: str | None,
        trigger_type: str,
        schedule_cron: str | None,
        is_active: bool,
        nodes: list[dict[str, Any]],
        edges: list[dict[str, Any]],
    ) -> Workflow: ...

    async def update_workflow(
        self,
        *,
        wf: Workflow,
        name: str | None = None,
        description: str | None = None,
        trigger_type: str | None = None,
        schedule_cron: str | None = None,
        is_active: bool | None = None,
        nodes: list[dict[str, Any]] | None = None,
        edges: list[dict[str, Any]] | None = None,
    ) -> Workflow: ...

    async def delete_workflow(self, *, wf: Workflow) -> None: ...

    async def create_run(
        self, *, workflow: Workflow, user_id: UUID, trigger_source: str
    ) -> WorkflowRun: ...

    async def finalize_run(
        self,
        *,
        run: WorkflowRun,
        status: str,
        context: dict[str, Any],
        logs: list[dict[str, Any]],
        error_message: str | None = None,
    ) -> WorkflowRun: ...

    async def list_runs(self, *, user_id: UUID, workflow_id: UUID) -> list[WorkflowRun]: ...


class AutomationService:
    """Validates, persists, and executes user-owned Automation workflows."""

    def __init__(
        self,
        repo: AutomationRepoProtocol,
        audit: AuditService,
        tasks_service: TasksService,
        memory_service: MemoryService,
    ) -> None:
        self._repo = repo
        self._audit = audit
        self._engine = WorkflowEngine(tasks_service=tasks_service, memory_service=memory_service)

    @staticmethod
    def _validate_cron(trigger_type: str, schedule_cron: str | None) -> None:
        if trigger_type == "schedule" and (
            not schedule_cron or not croniter.is_valid(schedule_cron)
        ):
            raise NexusError(
                "Invalid cron expression for scheduled workflow.",
                "INVALID_CRON",
                400,
            )

    async def list_workflows(self, *, user_id: UUID) -> list[Workflow]:
        return await self._repo.list_workflows(user_id=user_id)

    async def get_workflow(self, *, user_id: UUID, workflow_id: UUID) -> Workflow:
        wf = await self._repo.get_workflow(user_id=user_id, workflow_id=workflow_id)
        if wf is None:
            raise NexusError("Workflow not found.", "WORKFLOW_NOT_FOUND", 404)
        return wf

    async def create_workflow(self, *, user_id: UUID, payload: WorkflowCreate) -> Workflow:
        validate_dag(payload.nodes, payload.edges)
        self._validate_cron(payload.trigger_type, payload.schedule_cron)
        wf = await self._repo.create_workflow(
            user_id=user_id,
            name=payload.name,
            description=payload.description,
            trigger_type=payload.trigger_type,
            schedule_cron=payload.schedule_cron,
            is_active=payload.is_active,
            nodes=payload.nodes,
            edges=payload.edges,
        )
        await self._audit.record(
            user_id=user_id,
            action="automation.workflow.create",
            resource_type="workflow",
            resource_id=str(wf.id),
            summary=f"Created workflow '{wf.name}'",
        )
        return wf

    async def update_workflow(
        self, *, user_id: UUID, workflow_id: UUID, payload: WorkflowUpdate
    ) -> Workflow:
        wf = await self.get_workflow(user_id=user_id, workflow_id=workflow_id)
        next_nodes = payload.nodes if payload.nodes is not None else wf.nodes
        next_edges = payload.edges if payload.edges is not None else wf.edges
        validate_dag(next_nodes, next_edges)

        next_trigger = payload.trigger_type or wf.trigger_type
        next_cron = payload.schedule_cron if payload.schedule_cron is not None else wf.schedule_cron
        self._validate_cron(next_trigger, next_cron)

        return await self._repo.update_workflow(
            wf=wf,
            name=payload.name,
            description=payload.description,
            trigger_type=payload.trigger_type,
            schedule_cron=payload.schedule_cron,
            is_active=payload.is_active,
            nodes=payload.nodes,
            edges=payload.edges,
        )

    async def delete_workflow(self, *, user_id: UUID, workflow_id: UUID) -> None:
        wf = await self.get_workflow(user_id=user_id, workflow_id=workflow_id)
        await self._repo.delete_workflow(wf=wf)

    async def run_workflow(
        self,
        *,
        user_id: UUID,
        workflow_id: UUID,
        trigger_source: str = "manual",
        input_payload: dict[str, Any] | None = None,
    ) -> WorkflowRun:
        wf = await self.get_workflow(user_id=user_id, workflow_id=workflow_id)
        run = await self._repo.create_run(
            workflow=wf, user_id=user_id, trigger_source=trigger_source
        )
        try:
            ctx, logs = await self._engine.execute_dag(
                user_id=user_id,
                nodes=wf.nodes,
                edges=wf.edges,
                input_payload=input_payload or {},
            )
            finalized = await self._repo.finalize_run(
                run=run, status="completed", context=ctx, logs=logs
            )
        except Exception as exc:
            finalized = await self._repo.finalize_run(
                run=run,
                status="failed",
                context={},
                logs=[],
                error_message=str(exc),
            )

        await self._audit.record(
            user_id=user_id,
            action="automation.workflow.run",
            resource_type="workflow_run",
            resource_id=str(finalized.id),
            summary=f"Executed workflow '{wf.name}' ({finalized.status})",
        )
        return finalized

    async def list_runs(self, *, user_id: UUID, workflow_id: UUID) -> list[WorkflowRun]:
        await self.get_workflow(user_id=user_id, workflow_id=workflow_id)
        return await self._repo.list_runs(user_id=user_id, workflow_id=workflow_id)
