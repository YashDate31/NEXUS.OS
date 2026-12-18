"""FastAPI endpoints for NEXUS AI conversations, SSE streaming, and tool approvals."""

from uuid import UUID

from fastapi import APIRouter, Depends, Response, status
from fastapi.responses import StreamingResponse
from sqlalchemy.ext.asyncio import AsyncSession

from nexus_api.ai.providers.registry import provider_registry
from nexus_api.ai.retrieval_service import RetrievalService
from nexus_api.core.database import get_db_session
from nexus_api.modules.ai_chat.repository import AIChatRepository
from nexus_api.modules.ai_chat.schemas import (
    ChatSendRequest,
    ConversationCreate,
    ConversationRead,
    ConversationUpdate,
    MessageRead,
    ToolConfirmResponse,
)
from nexus_api.modules.ai_chat.service import AIChatService
from nexus_api.modules.audit.service import AuditService
from nexus_api.modules.auth.dependencies import get_audit_service, get_current_user
from nexus_api.modules.auth.models import User
from nexus_api.modules.memory.router import get_memory_repository
from nexus_api.modules.memory.service import MemoryService
from nexus_api.modules.tasks.router import get_tasks_repository
from nexus_api.modules.tasks.service import TasksService
from nexus_api.modules.users.router import get_users_repository
from nexus_api.modules.users.service import UsersRepoProtocol

router = APIRouter(prefix="/ai", tags=["ai"])


def get_ai_chat_repository(
    session: AsyncSession = Depends(get_db_session),
) -> AIChatRepository:
    return AIChatRepository(session)


def get_ai_chat_service(
    repo: AIChatRepository = Depends(get_ai_chat_repository),
    users_repo: UsersRepoProtocol = Depends(get_users_repository),
    audit: AuditService = Depends(get_audit_service),
    tasks_repo: object = Depends(get_tasks_repository),
    memory_repo: object = Depends(get_memory_repository),
) -> AIChatService:
    tasks_svc = TasksService(repo=tasks_repo, audit=audit)  # type: ignore[arg-type]
    memory_svc = MemoryService(repo=memory_repo, audit=audit)  # type: ignore[arg-type]
    rag_retriever = RetrievalService(memory_repo)  # type: ignore[arg-type]
    return AIChatService(
        repo=repo,
        users_repo=users_repo,
        audit=audit,
        tasks_service=tasks_svc,
        memory_service=memory_svc,
        rag_retriever=rag_retriever,
    )


@router.get("/providers", response_model=list[str])
async def list_providers() -> list[str]:
    """Return registered AI provider IDs."""
    return provider_registry.list_llm_ids()


@router.get("/conversations", response_model=list[ConversationRead])
async def list_conversations(
    current_user: User = Depends(get_current_user),
    service: AIChatService = Depends(get_ai_chat_service),
) -> list[ConversationRead]:
    items = await service.list_conversations(user_id=current_user.id)
    return [ConversationRead.model_validate(c) for c in items]


@router.post(
    "/conversations",
    response_model=ConversationRead,
    status_code=status.HTTP_201_CREATED,
)
async def create_conversation(
    payload: ConversationCreate,
    current_user: User = Depends(get_current_user),
    service: AIChatService = Depends(get_ai_chat_service),
) -> ConversationRead:
    conv = await service.create_conversation(user_id=current_user.id, payload=payload)
    return ConversationRead.model_validate(conv)


@router.patch("/conversations/{conversation_id}", response_model=ConversationRead)
async def update_conversation(
    conversation_id: UUID,
    payload: ConversationUpdate,
    current_user: User = Depends(get_current_user),
    service: AIChatService = Depends(get_ai_chat_service),
) -> ConversationRead:
    conv = await service.update_conversation(
        user_id=current_user.id, conversation_id=conversation_id, payload=payload
    )
    return ConversationRead.model_validate(conv)


@router.delete("/conversations/{conversation_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_conversation(
    conversation_id: UUID,
    current_user: User = Depends(get_current_user),
    service: AIChatService = Depends(get_ai_chat_service),
) -> Response:
    await service.delete_conversation(user_id=current_user.id, conversation_id=conversation_id)
    return Response(status_code=status.HTTP_204_NO_CONTENT)


@router.get("/conversations/{conversation_id}/messages", response_model=list[MessageRead])
async def list_messages(
    conversation_id: UUID,
    current_user: User = Depends(get_current_user),
    service: AIChatService = Depends(get_ai_chat_service),
) -> list[MessageRead]:
    msgs = await service.list_messages(user_id=current_user.id, conversation_id=conversation_id)
    return [MessageRead.model_validate(m) for m in msgs]


@router.post("/conversations/{conversation_id}/messages/stream")
async def stream_message(
    conversation_id: UUID,
    payload: ChatSendRequest,
    current_user: User = Depends(get_current_user),
    service: AIChatService = Depends(get_ai_chat_service),
) -> StreamingResponse:
    """Persist user prompt and stream assistant response over SSE."""
    return StreamingResponse(
        service.stream_reply(
            user_id=current_user.id,
            conversation_id=conversation_id,
            user_content=payload.content,
            use_rag=payload.use_rag,
            enable_tools=payload.enable_tools,
        ),
        media_type="text/event-stream",
    )


@router.post("/conversations/{conversation_id}/regenerate")
async def regenerate_reply(
    conversation_id: UUID,
    current_user: User = Depends(get_current_user),
    service: AIChatService = Depends(get_ai_chat_service),
) -> StreamingResponse:
    """Regenerate an assistant reply from the latest conversation turn."""
    return StreamingResponse(
        service.stream_reply(
            user_id=current_user.id,
            conversation_id=conversation_id,
            user_content=None,
        ),
        media_type="text/event-stream",
    )


@router.post(
    "/conversations/{conversation_id}/tool-calls/{call_id}/confirm",
    response_model=ToolConfirmResponse,
)
async def confirm_tool_call(
    conversation_id: UUID,
    call_id: str,
    current_user: User = Depends(get_current_user),
    service: AIChatService = Depends(get_ai_chat_service),
) -> ToolConfirmResponse:
    """Explicitly approve and execute a pending AI write tool call."""
    return await service.handle_tool_confirmation(
        user_id=current_user.id,
        conversation_id=conversation_id,
        call_id=call_id,
        approve=True,
    )


@router.post(
    "/conversations/{conversation_id}/tool-calls/{call_id}/reject",
    response_model=ToolConfirmResponse,
)
async def reject_tool_call(
    conversation_id: UUID,
    call_id: str,
    current_user: User = Depends(get_current_user),
    service: AIChatService = Depends(get_ai_chat_service),
) -> ToolConfirmResponse:
    """Reject a pending AI write tool call without modifying state."""
    return await service.handle_tool_confirmation(
        user_id=current_user.id,
        conversation_id=conversation_id,
        call_id=call_id,
        approve=False,
    )
