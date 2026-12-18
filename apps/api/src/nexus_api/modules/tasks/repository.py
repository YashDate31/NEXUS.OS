"""SQLAlchemy async repository for Projects and Tasks with strict user_id scoping."""

from datetime import UTC, datetime
from uuid import UUID

from sqlalchemy import case, desc, func, select
from sqlalchemy.ext.asyncio import AsyncSession

from nexus_api.modules.tasks.models import Project, Task


class TasksRepository:
    """Data-access layer for user-owned projects and tasks."""

    def __init__(self, session: AsyncSession) -> None:
        self._session = session

    async def list_projects(self, *, user_id: UUID) -> list[tuple[Project, int, int]]:
        stmt = (
            select(
                Project,
                func.count(Task.id).label("total_tasks"),
                func.coalesce(func.sum(case((Task.status == "done", 1), else_=0)), 0).label(
                    "completed_tasks"
                ),
            )
            .outerjoin(Task, (Task.project_id == Project.id) & (Task.user_id == user_id))
            .where(Project.user_id == user_id)
            .group_by(Project.id)
            .order_by(desc(Project.created_at))
        )
        rows = (await self._session.execute(stmt)).all()
        return [(row[0], int(row[1] or 0), int(row[2] or 0)) for row in rows]

    async def get_project(self, *, user_id: UUID, project_id: UUID) -> Project | None:
        stmt = select(Project).where(Project.id == project_id, Project.user_id == user_id)
        return (await self._session.execute(stmt)).scalar_one_or_none()

    async def create_project(
        self,
        *,
        user_id: UUID,
        name: str,
        description: str | None,
        color: str,
    ) -> Project:
        project = Project(
            user_id=user_id,
            name=name.strip(),
            description=description.strip() if description else None,
            color=color,
        )
        self._session.add(project)
        await self._session.flush()
        return project

    async def update_project(
        self,
        *,
        project: Project,
        name: str | None = None,
        description: str | None = None,
        color: str | None = None,
        status: str | None = None,
    ) -> Project:
        if name is not None:
            project.name = name.strip()
        if description is not None:
            project.description = description.strip() or None
        if color is not None:
            project.color = color
        if status is not None:
            project.status = status
        await self._session.flush()
        return project

    async def delete_project(self, *, project: Project) -> None:
        await self._session.delete(project)
        await self._session.flush()

    async def list_tasks(
        self,
        *,
        user_id: UUID,
        status: str | None = None,
        priority: str | None = None,
        project_id: UUID | None = None,
        search: str | None = None,
    ) -> list[Task]:
        stmt = select(Task).where(Task.user_id == user_id)
        if status is not None:
            stmt = stmt.where(Task.status == status)
        if priority is not None:
            stmt = stmt.where(Task.priority == priority)
        if project_id is not None:
            stmt = stmt.where(Task.project_id == project_id)
        if search:
            pattern = f"%{search.strip()}%"
            stmt = stmt.where(Task.title.ilike(pattern))
        stmt = stmt.order_by(Task.position.asc(), desc(Task.created_at))
        return list((await self._session.execute(stmt)).scalars().all())

    async def get_task(self, *, user_id: UUID, task_id: UUID) -> Task | None:
        stmt = select(Task).where(Task.id == task_id, Task.user_id == user_id)
        return (await self._session.execute(stmt)).scalar_one_or_none()

    async def create_task(
        self,
        *,
        user_id: UUID,
        title: str,
        description: str | None,
        project_id: UUID | None,
        status: str,
        priority: str,
        due_date: datetime | None,
    ) -> Task:
        completed_at = datetime.now(UTC) if status == "done" else None
        task = Task(
            user_id=user_id,
            project_id=project_id,
            title=title.strip(),
            description=description.strip() if description else None,
            status=status,
            priority=priority,
            due_date=due_date,
            completed_at=completed_at,
        )
        self._session.add(task)
        await self._session.flush()
        return task

    async def update_task(
        self,
        *,
        task: Task,
        title: str | None = None,
        description: str | None = None,
        project_id: UUID | None = None,
        update_project_id: bool = False,
        status: str | None = None,
        priority: str | None = None,
        due_date: datetime | None = None,
        update_due_date: bool = False,
        position: int | None = None,
    ) -> Task:
        if title is not None:
            task.title = title.strip()
        if description is not None:
            task.description = description.strip() or None
        if update_project_id:
            task.project_id = project_id
        if status is not None:
            task.status = status
            task.completed_at = datetime.now(UTC) if status == "done" else None
        if priority is not None:
            task.priority = priority
        if update_due_date:
            task.due_date = due_date
        if position is not None:
            task.position = position
        await self._session.flush()
        return task

    async def delete_task(self, *, task: Task) -> None:
        await self._session.delete(task)
        await self._session.flush()
