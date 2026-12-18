"""FastAPI endpoints for Projects and Tasks."""

from uuid import UUID

from fastapi import APIRouter, Depends, Response, status
from sqlalchemy.ext.asyncio import AsyncSession

from nexus_api.core.database import get_db_session
from nexus_api.modules.audit.service import AuditService
from nexus_api.modules.auth.dependencies import get_audit_service, get_current_user
from nexus_api.modules.auth.models import User
from nexus_api.modules.tasks.repository import TasksRepository
from nexus_api.modules.tasks.schemas import (
    ProjectCreate,
    ProjectRead,
    ProjectUpdate,
    TaskCreate,
    TaskRead,
    TaskUpdate,
)
from nexus_api.modules.tasks.service import TasksService

router = APIRouter(tags=["tasks"])


def get_tasks_repository(
    session: AsyncSession = Depends(get_db_session),
) -> TasksRepository:
    return TasksRepository(session)


def get_tasks_service(
    repo: TasksRepository = Depends(get_tasks_repository),
    audit: AuditService = Depends(get_audit_service),
) -> TasksService:
    return TasksService(repo=repo, audit=audit)


@router.get("/projects", response_model=list[ProjectRead])
async def list_projects(
    current_user: User = Depends(get_current_user),
    service: TasksService = Depends(get_tasks_service),
) -> list[ProjectRead]:
    return await service.list_projects(user_id=current_user.id)


@router.post("/projects", response_model=ProjectRead, status_code=status.HTTP_201_CREATED)
async def create_project(
    payload: ProjectCreate,
    current_user: User = Depends(get_current_user),
    service: TasksService = Depends(get_tasks_service),
) -> ProjectRead:
    return await service.create_project(user_id=current_user.id, payload=payload)


@router.patch("/projects/{project_id}", response_model=ProjectRead)
async def update_project(
    project_id: UUID,
    payload: ProjectUpdate,
    current_user: User = Depends(get_current_user),
    service: TasksService = Depends(get_tasks_service),
) -> ProjectRead:
    return await service.update_project(
        user_id=current_user.id, project_id=project_id, payload=payload
    )


@router.delete("/projects/{project_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_project(
    project_id: UUID,
    current_user: User = Depends(get_current_user),
    service: TasksService = Depends(get_tasks_service),
) -> Response:
    await service.delete_project(user_id=current_user.id, project_id=project_id)
    return Response(status_code=status.HTTP_204_NO_CONTENT)


@router.get("/tasks", response_model=list[TaskRead])
async def list_tasks(
    status_filter: str | None = None,
    priority: str | None = None,
    project_id: UUID | None = None,
    search: str | None = None,
    current_user: User = Depends(get_current_user),
    service: TasksService = Depends(get_tasks_service),
) -> list[TaskRead]:
    tasks = await service.list_tasks(
        user_id=current_user.id,
        status=status_filter,
        priority=priority,
        project_id=project_id,
        search=search,
    )
    return [TaskRead.model_validate(t) for t in tasks]


@router.post("/tasks", response_model=TaskRead, status_code=status.HTTP_201_CREATED)
async def create_task(
    payload: TaskCreate,
    current_user: User = Depends(get_current_user),
    service: TasksService = Depends(get_tasks_service),
) -> TaskRead:
    task = await service.create_task(user_id=current_user.id, payload=payload)
    return TaskRead.model_validate(task)


@router.patch("/tasks/{task_id}", response_model=TaskRead)
async def update_task(
    task_id: UUID,
    payload: TaskUpdate,
    current_user: User = Depends(get_current_user),
    service: TasksService = Depends(get_tasks_service),
) -> TaskRead:
    task = await service.update_task(user_id=current_user.id, task_id=task_id, payload=payload)
    return TaskRead.model_validate(task)


@router.delete("/tasks/{task_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_task(
    task_id: UUID,
    current_user: User = Depends(get_current_user),
    service: TasksService = Depends(get_tasks_service),
) -> Response:
    await service.delete_task(user_id=current_user.id, task_id=task_id)
    return Response(status_code=status.HTTP_204_NO_CONTENT)
