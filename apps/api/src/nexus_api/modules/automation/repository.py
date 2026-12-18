"""SQLAlchemy async repository for Automation workflows, runs, and step logs."""

from datetime import UTC, datetime
from typing import Any
from uuid import UUID

from sqlalchemy import desc, select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from nexus_api.modules.automation.models import Workflow, WorkflowLog, WorkflowRun


class AutomationRepository:
    """Data-access layer for user-owned Automation Studio records."""

    def __init__(self, session: AsyncSession) -> None:
        self._session = session

    async def list_workflows(self, *, user_id: UUID) -> list[Workflow]:
        stmt = (
            select(Workflow).where(Workflow.user_id == user_id).order_by(desc(Workflow.updated_at))
        )
        return list((await self._session.execute(stmt)).scalars().all())

    async def get_workflow(self, *, user_id: UUID, workflow_id: UUID) -> Workflow | None:
        stmt = select(Workflow).where(Workflow.id == workflow_id, Workflow.user_id == user_id)
        return (await self._session.execute(stmt)).scalar_one_or_none()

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
    ) -> Workflow:
        wf = Workflow(
            user_id=user_id,
            name=name.strip(),
            description=description.strip() if description else None,
            trigger_type=trigger_type,
            schedule_cron=schedule_cron,
            is_active=is_active,
            nodes=nodes,
            edges=edges,
        )
        self._session.add(wf)
        await self._session.flush()
        return wf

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
    ) -> Workflow:
        if name is not None:
            wf.name = name.strip()
        if description is not None:
            wf.description = description.strip() or None
        if trigger_type is not None:
            wf.trigger_type = trigger_type
        if schedule_cron is not None:
            wf.schedule_cron = schedule_cron
        if is_active is not None:
            wf.is_active = is_active
        if nodes is not None:
            wf.nodes = nodes
        if edges is not None:
            wf.edges = edges
        wf.updated_at = datetime.now(UTC)
        await self._session.flush()
        return wf

    async def delete_workflow(self, *, wf: Workflow) -> None:
        await self._session.delete(wf)
        await self._session.flush()

    async def create_run(
        self,
        *,
        workflow: Workflow,
        user_id: UUID,
        trigger_source: str,
    ) -> WorkflowRun:
        run = WorkflowRun(
            workflow_id=workflow.id,
            user_id=user_id,
            status="running",
            trigger_source=trigger_source,
            started_at=datetime.now(UTC),
            context={},
        )
        self._session.add(run)
        await self._session.flush()
        return run

    async def finalize_run(
        self,
        *,
        run: WorkflowRun,
        status: str,
        context: dict[str, Any],
        logs: list[dict[str, Any]],
        error_message: str | None = None,
    ) -> WorkflowRun:
        run.status = status
        run.finished_at = datetime.now(UTC)
        run.context = context
        run.error_message = error_message
        created_logs: list[WorkflowLog] = []
        for entry in logs:
            log_row = WorkflowLog(
                run_id=run.id,
                user_id=run.user_id,
                node_id=str(entry["node_id"]),
                node_type=str(entry["node_type"]),
                status=str(entry["status"]),
                input_data=dict(entry.get("input_data", {})),
                output_data=dict(entry.get("output_data", {})),
                error_message=entry.get("error_message"),
                duration_ms=int(entry.get("duration_ms", 0)),
            )
            self._session.add(log_row)
            created_logs.append(log_row)
        run.logs = created_logs
        await self._session.flush()
        return run

    async def list_runs(self, *, user_id: UUID, workflow_id: UUID) -> list[WorkflowRun]:
        stmt = (
            select(WorkflowRun)
            .options(selectinload(WorkflowRun.logs))
            .where(
                WorkflowRun.workflow_id == workflow_id,
                WorkflowRun.user_id == user_id,
            )
            .order_by(desc(WorkflowRun.created_at))
            .limit(20)
        )
        return list((await self._session.execute(stmt)).scalars().all())
