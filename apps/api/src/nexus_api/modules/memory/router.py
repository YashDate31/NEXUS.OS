"""FastAPI endpoints for Neural Memory Notes and Tags."""

from uuid import UUID

from fastapi import APIRouter, Depends, Response, status
from sqlalchemy.ext.asyncio import AsyncSession

from nexus_api.core.database import get_db_session
from nexus_api.modules.audit.service import AuditService
from nexus_api.modules.auth.dependencies import get_audit_service, get_current_user
from nexus_api.modules.auth.models import User
from nexus_api.modules.memory.repository import MemoryRepository
from nexus_api.modules.memory.schemas import (
    KnowledgeGraphResponse,
    NoteCreate,
    NoteRead,
    NoteUpdate,
    SemanticSearchHit,
    TagRead,
)
from nexus_api.modules.memory.service import MemoryService

router = APIRouter(prefix="/memory", tags=["memory"])


def get_memory_repository(
    session: AsyncSession = Depends(get_db_session),
) -> MemoryRepository:
    return MemoryRepository(session)


def get_memory_service(
    repo: MemoryRepository = Depends(get_memory_repository),
    audit: AuditService = Depends(get_audit_service),
) -> MemoryService:
    return MemoryService(repo=repo, audit=audit)


@router.get("/tags", response_model=list[TagRead])
async def list_tags(
    current_user: User = Depends(get_current_user),
    service: MemoryService = Depends(get_memory_service),
) -> list[TagRead]:
    tags = await service.list_tags(user_id=current_user.id)
    return [TagRead.model_validate(t) for t in tags]


@router.get("/search", response_model=list[SemanticSearchHit])
async def semantic_search_notes(
    q: str,
    limit: int = 10,
    current_user: User = Depends(get_current_user),
    service: MemoryService = Depends(get_memory_service),
) -> list[SemanticSearchHit]:
    """Hybrid keyword + pgvector semantic search over user's Neural Memory notes."""
    return await service.semantic_search(user_id=current_user.id, query=q, limit=limit)


@router.get("/graph", response_model=KnowledgeGraphResponse)
async def get_knowledge_graph(
    current_user: User = Depends(get_current_user),
    service: MemoryService = Depends(get_memory_service),
) -> KnowledgeGraphResponse:
    """Return user's Knowledge Graph nodes (notes, tags) and semantic/tag edges."""
    return await service.build_knowledge_graph(user_id=current_user.id)


@router.get("/notes/{note_id}/related", response_model=list[SemanticSearchHit])
async def get_related_notes(
    note_id: UUID,
    limit: int = 5,
    current_user: User = Depends(get_current_user),
    service: MemoryService = Depends(get_memory_service),
) -> list[SemanticSearchHit]:
    """Return semantically and tag-related notes for a specific note."""
    return await service.get_related_notes(user_id=current_user.id, note_id=note_id, limit=limit)


@router.get("/notes", response_model=list[NoteRead])
async def list_notes(
    category: str | None = None,
    tag: str | None = None,
    q: str | None = None,
    current_user: User = Depends(get_current_user),
    service: MemoryService = Depends(get_memory_service),
) -> list[NoteRead]:
    notes = await service.list_notes(
        user_id=current_user.id, category=category, tag_name=tag, query=q
    )
    return [NoteRead.model_validate(n) for n in notes]


@router.post("/notes", response_model=NoteRead, status_code=status.HTTP_201_CREATED)
async def create_note(
    payload: NoteCreate,
    current_user: User = Depends(get_current_user),
    service: MemoryService = Depends(get_memory_service),
) -> NoteRead:
    note = await service.create_note(user_id=current_user.id, payload=payload)
    return NoteRead.model_validate(note)


@router.get("/notes/{note_id}", response_model=NoteRead)
async def get_note(
    note_id: UUID,
    current_user: User = Depends(get_current_user),
    service: MemoryService = Depends(get_memory_service),
) -> NoteRead:
    note = await service.get_note(user_id=current_user.id, note_id=note_id)
    return NoteRead.model_validate(note)


@router.patch("/notes/{note_id}", response_model=NoteRead)
async def update_note(
    note_id: UUID,
    payload: NoteUpdate,
    current_user: User = Depends(get_current_user),
    service: MemoryService = Depends(get_memory_service),
) -> NoteRead:
    note = await service.update_note(user_id=current_user.id, note_id=note_id, payload=payload)
    return NoteRead.model_validate(note)


@router.delete("/notes/{note_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_note(
    note_id: UUID,
    current_user: User = Depends(get_current_user),
    service: MemoryService = Depends(get_memory_service),
) -> Response:
    await service.delete_note(user_id=current_user.id, note_id=note_id)
    return Response(status_code=status.HTTP_204_NO_CONTENT)
