"""ARQ worker entrypoint for scheduled workflows and async background jobs."""

from datetime import UTC, datetime
from typing import Any

from arq.connections import RedisSettings
from arq.cron import cron
from croniter import croniter
from sqlalchemy import select

from nexus_api.core.config import get_settings
from nexus_api.core.database import get_session_factory
from nexus_api.modules.audit.repository import AuditRepository
from nexus_api.modules.audit.service import AuditService
from nexus_api.modules.automation.models import Workflow
from nexus_api.modules.automation.repository import AutomationRepository
from nexus_api.modules.automation.service import AutomationService
from nexus_api.modules.memory.repository import MemoryRepository
from nexus_api.modules.memory.service import MemoryService
from nexus_api.modules.tasks.repository import TasksRepository
from nexus_api.modules.tasks.service import TasksService


async def run_scheduled_workflows(ctx: dict[str, Any]) -> int:
    """Poll active scheduled workflows whose cron matches the current minute."""
    now = datetime.now(UTC).replace(second=0, microsecond=0)
    factory = get_session_factory()
    executed = 0

    async with factory() as session:
        stmt = select(Workflow).where(
            Workflow.is_active.is_(True),
            Workflow.trigger_type == "schedule",
            Workflow.schedule_cron.is_not(None),
        )
        workflows = (await session.execute(stmt)).scalars().all()
        audit = AuditService(AuditRepository(session))
        tasks_svc = TasksService(TasksRepository(session), audit)
        memory_svc = MemoryService(MemoryRepository(session), audit)
        auto_svc = AutomationService(AutomationRepository(session), audit, tasks_svc, memory_svc)

        for wf in workflows:
            if wf.schedule_cron and croniter.match(wf.schedule_cron, now):
                await auto_svc.run_workflow(
                    user_id=wf.user_id,
                    workflow_id=wf.id,
                    trigger_source="schedule",
                )
                executed += 1
        await session.commit()

    return executed


class WorkerSettings:
    """ARQ worker configuration reading Redis connection from NEXUS.OS settings."""

    functions = [run_scheduled_workflows]
    cron_jobs = [cron(run_scheduled_workflows, second=0)]
    redis_settings = RedisSettings.from_dsn(get_settings().redis_url)
