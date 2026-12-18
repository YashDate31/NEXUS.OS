"""FastAPI endpoints for Data Vault uploads, previews, search, downloads, and AI Q&A."""

from uuid import UUID

from fastapi import APIRouter, Depends, File, Form, Response, UploadFile, status
from sqlalchemy.ext.asyncio import AsyncSession

from nexus_api.core.database import get_db_session
from nexus_api.modules.audit.service import AuditService
from nexus_api.modules.auth.dependencies import get_audit_service, get_current_user
from nexus_api.modules.auth.models import User
from nexus_api.modules.vault.repository import VaultRepository
from nexus_api.modules.vault.schemas import (
    DocumentAskRequest,
    DocumentAskResponse,
    DocumentCitation,
    DocumentDetailResponse,
    DocumentRead,
)
from nexus_api.modules.vault.service import VaultService

router = APIRouter(prefix="/vault", tags=["vault"])


def get_vault_repository(
    session: AsyncSession = Depends(get_db_session),
) -> VaultRepository:
    return VaultRepository(session)


def get_vault_service(
    repo: VaultRepository = Depends(get_vault_repository),
    audit: AuditService = Depends(get_audit_service),
) -> VaultService:
    return VaultService(repo=repo, audit=audit)


@router.get("/documents", response_model=list[DocumentRead])
async def list_documents(
    folder: str | None = None,
    q: str | None = None,
    current_user: User = Depends(get_current_user),
    service: VaultService = Depends(get_vault_service),
) -> list[DocumentRead]:
    docs = await service.list_documents(user_id=current_user.id, folder=folder, query=q)
    return [DocumentRead.model_validate(d) for d in docs]


@router.post(
    "/documents",
    response_model=DocumentRead,
    status_code=status.HTTP_201_CREATED,
)
async def upload_document(
    file: UploadFile = File(...),
    folder: str = Form(default="root"),
    current_user: User = Depends(get_current_user),
    service: VaultService = Depends(get_vault_service),
) -> DocumentRead:
    data = await file.read()
    doc = await service.upload_and_index(
        user_id=current_user.id,
        filename=file.filename or "untitled.txt",
        mime_type=file.content_type or "application/octet-stream",
        data=data,
        folder=folder,
    )
    return DocumentRead.model_validate(doc)


@router.get("/search", response_model=list[DocumentCitation])
async def search_vault(
    q: str,
    limit: int = 8,
    current_user: User = Depends(get_current_user),
    service: VaultService = Depends(get_vault_service),
) -> list[DocumentCitation]:
    return await service.search_chunks(user_id=current_user.id, query=q, limit=limit)


@router.get("/documents/{document_id}", response_model=DocumentDetailResponse)
async def get_document_detail(
    document_id: UUID,
    current_user: User = Depends(get_current_user),
    service: VaultService = Depends(get_vault_service),
) -> DocumentDetailResponse:
    return await service.get_document_detail(user_id=current_user.id, document_id=document_id)


@router.get("/documents/{document_id}/download")
async def download_document(
    document_id: UUID,
    current_user: User = Depends(get_current_user),
    service: VaultService = Depends(get_vault_service),
) -> Response:
    doc, raw = await service.read_document_bytes(user_id=current_user.id, document_id=document_id)
    return Response(
        content=raw,
        media_type=doc.mime_type,
        headers={"Content-Disposition": f'attachment; filename="{doc.original_filename}"'},
    )


@router.post("/documents/{document_id}/ask", response_model=DocumentAskResponse)
async def ask_document(
    document_id: UUID,
    payload: DocumentAskRequest,
    current_user: User = Depends(get_current_user),
    service: VaultService = Depends(get_vault_service),
) -> DocumentAskResponse:
    return await service.ask_document(
        user_id=current_user.id,
        document_id=document_id,
        question=payload.question,
    )


@router.delete("/documents/{document_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_document(
    document_id: UUID,
    current_user: User = Depends(get_current_user),
    service: VaultService = Depends(get_vault_service),
) -> Response:
    await service.delete_document(user_id=current_user.id, document_id=document_id)
    return Response(status_code=status.HTTP_204_NO_CONTENT)
