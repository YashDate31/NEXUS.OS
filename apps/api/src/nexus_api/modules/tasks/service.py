"""Business logic for Projects and Tasks with ownership enforcement."""

from datetime import datetime
from typing import Protocol
from uuid import UUID

from nexus_api.core.exceptions import NexusError
from nexus_api.modules.audit.service import AuditService
from nexus_api.modules.tasks.models import Project, Task
from nexus_api.modules.tasks.schemas import (
    ProjectCreate,
    ProjectRead,
    ProjectUpdate,
    TaskCreate,
    TaskUpdate,
)


class TasksRepoProtocol(Protocol):
    """Contract for TasksRepository."""

    async def list_projects(self, *, user_id: UUID) -> list[tuple[Project, int, int]]: ...

    async def get_project(self, *, user_id: UUID, project_id: UUID) -> Project | None: ...

    async def create_project(
        self, *, user_id: UUID, name: str, description: str | None, color: str
    ) -> Project: ...

    async def update_project(
        self,
        *,
        project: Project,
        name: str | None = None,
        description: str | None = None,
        color: str | None = None,
        status: str | None = None,
    ) -> Project: ...

    async def delete_project(self, *, project: Project) -> None: ...

    async def list_tasks(
        self,
        *,
        user_id: UUID,
        status: str | None = None,
        priority: str | None = None,
        project_id: UUID | None = None,
        search: str | None = None,
    ) -> list[Task]: ...

    async def get_task(self, *, user_id: UUID, task_id: UUID) -> Task | None: ...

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
    ) -> Task: ...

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
    ) -> Task: ...

    async def delete_task(self, *, task: Task) -> None: ...


class TasksService:
    """Service managing user-owned projects and tasks."""

    def __init__(self, repo: TasksRepoProtocol, audit: AuditService) -> None:
        self._repo = repo
        self._audit = audit

    async def list_projects(self, *, user_id: UUID) -> list[ProjectRead]:
        rows = await self._repo.list_projects(user_id=user_id)
        items: list[ProjectRead] = []
        for proj, total, completed in rows:
            pct = round((completed / total) * 100) if total > 0 else 0
            dto = ProjectRead.model_validate(proj)
            dto.total_tasks = total
            dto.completed_tasks = completed
            dto.progress_pct = pct
            items.append(dto)
        return items

    async def create_project(self, *, user_id: UUID, payload: ProjectCreate) -> ProjectRead:
        proj = await self._repo.create_project(
            user_id=user_id,
            name=payload.name,
            description=payload.description,
            color=payload.color,
        )
        await self._audit.record(
            user_id=user_id,
            action="project.create",
            resource_type="project",
            resource_id=str(proj.id),
            summary=f"Created project '{proj.name}'",
        )
        return ProjectRead.model_validate(proj)

    async def update_project(
        self, *, user_id: UUID, project_id: UUID, payload: ProjectUpdate
    ) -> ProjectRead:
        proj = await self._repo.get_project(user_id=user_id, project_id=project_id)
        if proj is None:
            raise NexusError("Project not found.", "PROJECT_NOT_FOUND", 404)
        updated = await self._repo.update_project(
            project=proj,
            name=payload.name,
            description=payload.description,
            color=payload.color,
            status=payload.status,
        )
        return ProjectRead.model_validate(updated)

    async def delete_project(self, *, user_id: UUID, project_id: UUID) -> None:
        proj = await self._repo.get_project(user_id=user_id, project_id=project_id)
        if proj is None:
            raise NexusError("Project not found.", "PROJECT_NOT_FOUND", 404)
        await self._repo.delete_project(project=proj)

    async def list_tasks(
        self,
        *,
        user_id: UUID,
        status: str | None = None,
        priority: str | None = None,
        project_id: UUID | None = None,
        search: str | None = None,
    ) -> list[Task]:
        return await self._repo.list_tasks(
            user_id=user_id,
            status=status,
            priority=priority,
            project_id=project_id,
            search=search,
        )

    async def create_task(self, *, user_id: UUID, payload: TaskCreate) -> Task:
        if payload.project_id is not None:
            proj = await self._repo.get_project(user_id=user_id, project_id=payload.project_id)
            if proj is None:
                raise NexusError("Project not found.", "PROJECT_NOT_FOUND", 404)

        task = await self._repo.create_task(
            user_id=user_id,
            title=payload.title,
            description=payload.description,
            project_id=payload.project_id,
            status=payload.status,
            priority=payload.priority,
            due_date=payload.due_date,
        )
        await self._audit.record(
            user_id=user_id,
            action="task.create",
            resource_type="task",
            resource_id=str(task.id),
            summary=f"Created task '{task.title}'",
        )
        return task

    async def update_task(self, *, user_id: UUID, task_id: UUID, payload: TaskUpdate) -> Task:
        task = await self._repo.get_task(user_id=user_id, task_id=task_id)
        if task is None:
            raise NexusError("Task not found.", "TASK_NOT_FOUND", 404)

        fields_set = payload.model_fields_set
        if "project_id" in fields_set and payload.project_id is not None:
            proj = await self._repo.get_project(user_id=user_id, project_id=payload.project_id)
            if proj is None:
                raise NexusError("Project not found.", "PROJECT_NOT_FOUND", 404)

        updated = await self._repo.update_task(
            task=task,
            title=payload.title,
            description=payload.description,
            project_id=payload.project_id,
            update_project_id="project_id" in fields_set,
            status=payload.status,
            priority=payload.priority,
            due_date=payload.due_date,
            update_due_date="due_date" in fields_set,
            position=payload.position,
        )
        await self._audit.record(
            user_id=user_id,
            action="task.update",
            resource_type="task",
            resource_id=str(updated.id),
            summary=f"Updated task '{updated.title}' ({updated.status})",
        )
        return updated

    async def delete_task(self, *, user_id: UUID, task_id: UUID) -> None:
        task = await self._repo.get_task(user_id=user_id, task_id=task_id)
        if task is None:
            raise NexusError("Task not found.", "TASK_NOT_FOUND", 404)
        await self._repo.delete_task(task=task)
        await self._audit.record(
            user_id=user_id,
            action="task.delete",
            resource_type="task",
            resource_id=str(task_id),
            summary=f"Deleted task '{task.title}'",
        )
