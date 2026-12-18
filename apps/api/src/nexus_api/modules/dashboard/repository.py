"""Repository aggregating user-scoped Command Center telemetry from PostgreSQL."""

from datetime import UTC, datetime, timedelta
from uuid import UUID

from sqlalchemy import case, desc, func, select
from sqlalchemy.ext.asyncio import AsyncSession

from nexus_api.modules.ai_chat.models import Conversation
from nexus_api.modules.audit.models import ActivityLog
from nexus_api.modules.auth.models import UserSettings
from nexus_api.modules.automation.models import Workflow
from nexus_api.modules.dashboard.schemas import (
    DashboardStats,
    PendingTaskItem,
    RecentConversationItem,
    RecentDocumentItem,
)
from nexus_api.modules.memory.models import Note
from nexus_api.modules.tasks.models import Project, Task
from nexus_api.modules.vault.models import Document


class DashboardRepository:
    """Read-only user-scoped aggregate queries for Command Center."""

    def __init__(self, session: AsyncSession) -> None:
        self._session = session

    async def get_stats(self, *, user_id: UUID) -> DashboardStats:
        seven_days_ago = datetime.now(UTC) - timedelta(days=7)

        task_stmt = select(
            func.count(Task.id).label("total"),
            func.coalesce(func.sum(case((Task.status != "done", 1), else_=0)), 0).label("pending"),
            func.coalesce(
                func.sum(
                    case(
                        (
                            (Task.status == "done") & (Task.completed_at >= seven_days_ago),
                            1,
                        ),
                        else_=0,
                    )
                ),
                0,
            ).label("completed_7d"),
        ).where(Task.user_id == user_id)
        task_row = (await self._session.execute(task_stmt)).one()

        active_projects = int(
            (
                await self._session.scalar(
                    select(func.count(Project.id)).where(
                        Project.user_id == user_id, Project.status == "active"
                    )
                )
            )
            or 0
        )
        notes_count = int(
            (await self._session.scalar(select(func.count(Note.id)).where(Note.user_id == user_id)))
            or 0
        )
        docs_count = int(
            (
                await self._session.scalar(
                    select(func.count(Document.id)).where(Document.user_id == user_id)
                )
            )
            or 0
        )
        conv_count = int(
            (
                await self._session.scalar(
                    select(func.count(Conversation.id)).where(
                        Conversation.user_id == user_id, Conversation.is_archived.is_(False)
                    )
                )
            )
            or 0
        )
        active_wf = int(
            (
                await self._session.scalar(
                    select(func.count(Workflow.id)).where(
                        Workflow.user_id == user_id, Workflow.is_active.is_(True)
                    )
                )
            )
            or 0
        )

        return DashboardStats(
            tasks_total=int(task_row.total or 0),
            tasks_pending=int(task_row.pending or 0),
            tasks_completed_7d=int(task_row.completed_7d or 0),
            active_projects=active_projects,
            notes_count=notes_count,
            documents_count=docs_count,
            conversations_count=conv_count,
            active_workflows=active_wf,
        )

    async def get_pending_tasks(self, *, user_id: UUID, limit: int = 6) -> list[PendingTaskItem]:
        priority_rank = case(
            (Task.priority == "urgent", 0),
            (Task.priority == "high", 1),
            (Task.priority == "medium", 2),
            else_=3,
        )
        stmt = (
            select(Task)
            .where(Task.user_id == user_id, Task.status != "done")
            .order_by(priority_rank, Task.due_date.asc().nulls_last(), desc(Task.created_at))
            .limit(limit)
        )
        rows = (await self._session.execute(stmt)).scalars().all()
        return [
            PendingTaskItem(
                id=t.id,
                title=t.title,
                status=t.status,
                priority=t.priority,
                due_date=t.due_date,
                project_id=t.project_id,
            )
            for t in rows
        ]

    async def get_recent_conversations(
        self, *, user_id: UUID, limit: int = 5
    ) -> list[RecentConversationItem]:
        stmt = (
            select(Conversation)
            .where(Conversation.user_id == user_id, Conversation.is_archived.is_(False))
            .order_by(desc(Conversation.updated_at))
            .limit(limit)
        )
        rows = (await self._session.execute(stmt)).scalars().all()
        return [
            RecentConversationItem(
                id=c.id,
                title=c.title,
                provider=c.provider,
                model=c.model,
                updated_at=c.updated_at,
            )
            for c in rows
        ]

    async def get_recent_documents(
        self, *, user_id: UUID, limit: int = 5
    ) -> list[RecentDocumentItem]:
        stmt = (
            select(Document)
            .where(Document.user_id == user_id)
            .order_by(desc(Document.created_at))
            .limit(limit)
        )
        rows = (await self._session.execute(stmt)).scalars().all()
        return [
            RecentDocumentItem(
                id=d.id,
                original_filename=d.original_filename,
                mime_type=d.mime_type,
                size_bytes=d.size_bytes,
                status=d.status,
                created_at=d.created_at,
            )
            for d in rows
        ]

    async def get_recent_activities(self, *, user_id: UUID, limit: int = 8) -> list[ActivityLog]:
        stmt = (
            select(ActivityLog)
            .where(ActivityLog.user_id == user_id)
            .order_by(desc(ActivityLog.created_at))
            .limit(limit)
        )
        return list((await self._session.execute(stmt)).scalars().all())

    async def get_ai_defaults(self, *, user_id: UUID) -> tuple[str, str]:
        stmt = select(UserSettings).where(UserSettings.user_id == user_id)
        settings_row = (await self._session.execute(stmt)).scalar_one_or_none()
        if settings_row is None:
            return ("mock", "nexus-mock-v1")
        return (settings_row.default_provider, settings_row.default_model)
