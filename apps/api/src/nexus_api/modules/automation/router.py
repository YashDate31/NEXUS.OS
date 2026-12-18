"""FastAPI endpoints for Automation Studio workflows, node catalog, runs, and logs."""

from uuid import UUID

from fastapi import APIRouter, Depends, Response, status
from sqlalchemy.ext.asyncio import AsyncSession

from nexus_api.core.database import get_db_session
from nexus_api.modules.audit.service import AuditService
from nexus_api.modules.auth.dependencies import get_audit_service, get_current_user
from nexus_api.modules.auth.models import User
from nexus_api.modules.automation.nodes.registry import node_registry
from nexus_api.modules.automation.repository import AutomationRepository
from nexus_api.modules.automation.schemas import (
    NodeTypeRead,
    WorkflowCreate,
    WorkflowRead,
    WorkflowRunRead,
    WorkflowRunTriggerRequest,
    WorkflowUpdate,
)
from nexus_api.modules.automation.service import AutomationService
from nexus_api.modules.memory.router import get_memory_repository
from nexus_api.modules.memory.service import MemoryService
from nexus_api.modules.tasks.router import get_tasks_repository
from nexus_api.modules.tasks.service import TasksService

router = APIRouter(prefix="/automation", tags=["automation"])


def get_automation_repository(
    session: AsyncSession = Depends(get_db_session),
) -> AutomationRepository:
    return AutomationRepository(session)


def get_automation_service(
    repo: AutomationRepository = Depends(get_automation_repository),
    audit: AuditService = Depends(get_audit_service),
    tasks_repo: object = Depends(get_tasks_repository),
    memory_repo: object = Depends(get_memory_repository),
) -> AutomationService:
    tasks_svc = TasksService(repo=tasks_repo, audit=audit)  # type: ignore[arg-type]
    memory_svc = MemoryService(repo=memory_repo, audit=audit)  # type: ignore[arg-type]
    return AutomationService(
        repo=repo, audit=audit, tasks_service=tasks_svc, memory_service=memory_svc
    )


@router.get("/node-types", response_model=list[NodeTypeRead])
async def list_node_types() -> list[NodeTypeRead]:
    """Return registered Automation Studio node types and JSON config schemas."""
    return [
        NodeTypeRead(
            node_type=n.node_type,
            label=n.label,
            category=n.category,
            description=n.description,
            config_schema=n.config_schema,
        )
        for n in node_registry.list_types()
    ]


@router.get("/workflows", response_model=list[WorkflowRead])
async def list_workflows(
    current_user: User = Depends(get_current_user),
    service: AutomationService = Depends(get_automation_service),
) -> list[WorkflowRead]:
    items = await service.list_workflows(user_id=current_user.id)
    return [WorkflowRead.model_validate(w) for w in items]


@router.post(
    "/workflows",
    response_model=WorkflowRead,
    status_code=status.HTTP_201_CREATED,
)
async def create_workflow(
    payload: WorkflowCreate,
    current_user: User = Depends(get_current_user),
    service: AutomationService = Depends(get_automation_service),
) -> WorkflowRead:
    wf = await service.create_workflow(user_id=current_user.id, payload=payload)
    return WorkflowRead.model_validate(wf)


@router.patch("/workflows/{workflow_id}", response_model=WorkflowRead)
async def update_workflow(
    workflow_id: UUID,
    payload: WorkflowUpdate,
    current_user: User = Depends(get_current_user),
    service: AutomationService = Depends(get_automation_service),
) -> WorkflowRead:
    wf = await service.update_workflow(
        user_id=current_user.id, workflow_id=workflow_id, payload=payload
    )
    return WorkflowRead.model_validate(wf)


@router.delete("/workflows/{workflow_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_workflow(
    workflow_id: UUID,
    current_user: User = Depends(get_current_user),
    service: AutomationService = Depends(get_automation_service),
) -> Response:
    await service.delete_workflow(user_id=current_user.id, workflow_id=workflow_id)
    return Response(status_code=status.HTTP_204_NO_CONTENT)


@router.post("/workflows/{workflow_id}/run", response_model=WorkflowRunRead)
async def trigger_workflow_run(
    workflow_id: UUID,
    payload: WorkflowRunTriggerRequest | None = None,
    current_user: User = Depends(get_current_user),
    service: AutomationService = Depends(get_automation_service),
) -> WorkflowRunRead:
    run = await service.run_workflow(
        user_id=current_user.id,
        workflow_id=workflow_id,
        trigger_source="manual",
        input_payload=payload.input_payload if payload else None,
    )
    return WorkflowRunRead.model_validate(run)


@router.get("/workflows/{workflow_id}/runs", response_model=list[WorkflowRunRead])
async def list_workflow_runs(
    workflow_id: UUID,
    current_user: User = Depends(get_current_user),
    service: AutomationService = Depends(get_automation_service),
) -> list[WorkflowRunRead]:
    runs = await service.list_runs(user_id=current_user.id, workflow_id=workflow_id)
    return [WorkflowRunRead.model_validate(r) for r in runs]
