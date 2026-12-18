"""User-scoped cross-module search repository."""

from uuid import UUID

from sqlalchemy import desc, or_, select
from sqlalchemy.ext.asyncio import AsyncSession

from nexus_api.modules.ai_chat.models import Conversation
from nexus_api.modules.automation.models import Workflow
from nexus_api.modules.memory.models import Note
from nexus_api.modules.search.schemas import GlobalSearchItem
from nexus_api.modules.tasks.models import Project, Task
from nexus_api.modules.vault.models import Document


class SearchRepository:
    """Queries Tasks, Projects, Notes, Documents, Conversations, and Workflows by user_id."""

    def __init__(self, session: AsyncSession) -> None:
        self._session = session

    async def search(
        self, *, user_id: UUID, query: str, limit_per_type: int = 5
    ) -> list[GlobalSearchItem]:
        pattern = f"%{query.strip()}%"
        results: list[GlobalSearchItem] = []

        tasks = (
            (
                await self._session.execute(
                    select(Task)
                    .where(Task.user_id == user_id, Task.title.ilike(pattern))
                    .order_by(desc(Task.updated_at))
                    .limit(limit_per_type)
                )
            )
            .scalars()
            .all()
        )
        results.extend(
            GlobalSearchItem(
                id=t.id,
                item_type="task",
                title=t.title,
                subtitle=f"Task • {t.status} • {t.priority}",
                target_path="/tasks",
            )
            for t in tasks
        )

        projects = (
            (
                await self._session.execute(
                    select(Project)
                    .where(Project.user_id == user_id, Project.name.ilike(pattern))
                    .order_by(desc(Project.updated_at))
                    .limit(limit_per_type)
                )
            )
            .scalars()
            .all()
        )
        results.extend(
            GlobalSearchItem(
                id=p.id,
                item_type="project",
                title=p.name,
                subtitle=f"Project • {p.status}",
                target_path="/tasks",
            )
            for p in projects
        )

        notes = (
            (
                await self._session.execute(
                    select(Note)
                    .where(
                        Note.user_id == user_id,
                        or_(Note.title.ilike(pattern), Note.content.ilike(pattern)),
                    )
                    .order_by(desc(Note.updated_at))
                    .limit(limit_per_type)
                )
            )
            .scalars()
            .all()
        )
        results.extend(
            GlobalSearchItem(
                id=n.id,
                item_type="note",
                title=n.title,
                subtitle=f"Neural Note • {n.category}",
                target_path="/memory",
            )
            for n in notes
        )

        docs = (
            (
                await self._session.execute(
                    select(Document)
                    .where(Document.user_id == user_id, Document.original_filename.ilike(pattern))
                    .order_by(desc(Document.created_at))
                    .limit(limit_per_type)
                )
            )
            .scalars()
            .all()
        )
        results.extend(
            GlobalSearchItem(
                id=d.id,
                item_type="document",
                title=d.original_filename,
                subtitle=f"Vault Document • {d.status}",
                target_path="/vault",
            )
            for d in docs
        )

        convs = (
            (
                await self._session.execute(
                    select(Conversation)
                    .where(Conversation.user_id == user_id, Conversation.title.ilike(pattern))
                    .order_by(desc(Conversation.updated_at))
                    .limit(limit_per_type)
                )
            )
            .scalars()
            .all()
        )
        results.extend(
            GlobalSearchItem(
                id=c.id,
                item_type="conversation",
                title=c.title,
                subtitle=f"NEXUS AI • {c.model}",
                target_path="/ai",
            )
            for c in convs
        )

        workflows = (
            (
                await self._session.execute(
                    select(Workflow)
                    .where(Workflow.user_id == user_id, Workflow.name.ilike(pattern))
                    .order_by(desc(Workflow.updated_at))
                    .limit(limit_per_type)
                )
            )
            .scalars()
            .all()
        )
        results.extend(
            GlobalSearchItem(
                id=w.id,
                item_type="workflow",
                title=w.name,
                subtitle=f"Automation • {w.trigger_type}",
                target_path="/automation",
            )
            for w in workflows
        )

        return results
