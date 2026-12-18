"""Business logic for Data Vault secure uploads, indexing, search, and AI Q&A."""

from pathlib import Path
from typing import Protocol
from uuid import UUID

from nexus_api.ai.embedding_service import embedding_service
from nexus_api.ai.prompt_manager import RetrievedContextSnippet
from nexus_api.ai.providers.base import ChatMessageInput
from nexus_api.ai.providers.registry import provider_registry
from nexus_api.ai.retrieval_service import cosine_similarity
from nexus_api.core.config import get_settings
from nexus_api.core.exceptions import NexusError
from nexus_api.modules.audit.service import AuditService
from nexus_api.modules.memory.models import Note
from nexus_api.modules.vault.models import Document, DocumentChunk
from nexus_api.modules.vault.parsers.registry import parser_registry
from nexus_api.modules.vault.schemas import (
    DocumentAskResponse,
    DocumentChunkRead,
    DocumentCitation,
    DocumentDetailResponse,
    DocumentRead,
)
from nexus_api.modules.vault.storage import LocalStorageBackend, chunk_text

ALLOWED_EXTENSIONS = {".pdf", ".txt", ".md", ".markdown", ".docx"}


class VaultRepoProtocol(Protocol):
    """Contract for VaultRepository."""

    async def list_documents(
        self, *, user_id: UUID, folder: str | None = None, query: str | None = None
    ) -> list[Document]: ...

    async def get_document(self, *, user_id: UUID, document_id: UUID) -> Document | None: ...

    async def create_document(
        self,
        *,
        user_id: UUID,
        filename: str,
        original_filename: str,
        mime_type: str,
        size_bytes: int,
        storage_key: str,
        folder: str,
    ) -> Document: ...

    async def mark_indexed(
        self,
        *,
        doc: Document,
        metadata: dict[str, object],
        chunks: list[tuple[int, str, list[float], str]],
    ) -> Document: ...

    async def mark_failed(self, *, doc: Document, error_message: str) -> Document: ...

    async def list_chunks_for_document(
        self, *, user_id: UUID, document_id: UUID
    ) -> list[DocumentChunk]: ...

    async def list_chunks_for_user(
        self, *, user_id: UUID, document_id: UUID | None = None
    ) -> list[tuple[DocumentChunk, Document]]: ...

    async def delete_document(self, *, doc: Document) -> None: ...


class _VaultChunkAdapter:
    """Adapter exposing Vault chunks to RetrievalService."""

    def __init__(self, repo: VaultRepoProtocol) -> None:
        self._repo = repo

    async def list_notes_for_user(self, *, user_id: UUID) -> list[Note]:
        return []

    async def list_chunks_for_user(
        self, *, user_id: UUID, document_id: UUID | None = None
    ) -> list[tuple[DocumentChunk, Document]]:
        return await self._repo.list_chunks_for_user(user_id=user_id, document_id=document_id)


def _validate_magic_bytes(*, ext: str, data: bytes) -> None:
    if ext == ".pdf" and not data.startswith(b"%PDF"):
        raise NexusError("File content is not a valid PDF header.", "INVALID_FILE_CONTENT", 400)
    if ext == ".docx" and not data.startswith(b"PK"):
        raise NexusError("File content is not a valid DOCX archive.", "INVALID_FILE_CONTENT", 400)


class VaultService:
    """Manages secure file uploads, text/embedding indexing, previews, and AI Q&A."""

    def __init__(
        self,
        repo: VaultRepoProtocol,
        audit: AuditService,
        storage: LocalStorageBackend | None = None,
    ) -> None:
        self._repo = repo
        self._audit = audit
        self._storage = storage or LocalStorageBackend()

    async def list_documents(
        self, *, user_id: UUID, folder: str | None = None, query: str | None = None
    ) -> list[Document]:
        return await self._repo.list_documents(user_id=user_id, folder=folder, query=query)

    async def upload_and_index(
        self,
        *,
        user_id: UUID,
        filename: str,
        mime_type: str,
        data: bytes,
        folder: str = "root",
    ) -> Document:
        settings = get_settings()
        max_bytes = settings.max_upload_mb * 1024 * 1024
        if len(data) == 0:
            raise NexusError("Uploaded file is empty.", "EMPTY_FILE", 400)
        if len(data) > max_bytes:
            raise NexusError(
                f"File exceeds maximum size of {settings.max_upload_mb} MB.",
                "FILE_TOO_LARGE",
                413,
            )

        safe_name = Path(filename).name
        ext = Path(safe_name).suffix.lower()
        if ext not in ALLOWED_EXTENSIONS:
            raise NexusError(
                f"Unsupported file type '{ext}'. Allowed: PDF, TXT, MD, DOCX.",
                "UNSUPPORTED_FILE_TYPE",
                400,
            )
        _validate_magic_bytes(ext=ext, data=data)

        storage_key = self._storage.save(user_id=str(user_id), extension=ext, data=data)
        doc = await self._repo.create_document(
            user_id=user_id,
            filename=Path(storage_key).name,
            original_filename=safe_name,
            mime_type=mime_type or "application/octet-stream",
            size_bytes=len(data),
            storage_key=storage_key,
            folder=folder.strip() or "root",
        )

        try:
            parsed = parser_registry.parse(data=data, filename=safe_name)
            text_chunks = chunk_text(parsed.text)
            if text_chunks:
                vectors, used_model = await embedding_service.embed_many(texts=text_chunks)
            else:
                vectors, used_model = [], "mock-embed-1536"
            indexed_chunks = [
                (idx, text, vec, used_model)
                for idx, (text, vec) in enumerate(zip(text_chunks, vectors, strict=True))
            ]
            await self._repo.mark_indexed(doc=doc, metadata=parsed.metadata, chunks=indexed_chunks)
        except Exception as exc:
            await self._repo.mark_failed(doc=doc, error_message=str(exc))

        await self._audit.record(
            user_id=user_id,
            action="vault.document.upload",
            resource_type="document",
            resource_id=str(doc.id),
            summary=f"Uploaded '{safe_name}' ({doc.status})",
        )
        return doc

    async def get_document_detail(
        self, *, user_id: UUID, document_id: UUID
    ) -> DocumentDetailResponse:
        doc = await self._repo.get_document(user_id=user_id, document_id=document_id)
        if doc is None:
            raise NexusError("Document not found.", "DOCUMENT_NOT_FOUND", 404)
        chunks = await self._repo.list_chunks_for_document(user_id=user_id, document_id=doc.id)
        preview = "\n\n".join(c.content for c in chunks)
        return DocumentDetailResponse(
            document=DocumentRead.model_validate(doc),
            chunks=[DocumentChunkRead.model_validate(c) for c in chunks],
            preview_text=preview,
        )

    async def read_document_bytes(
        self, *, user_id: UUID, document_id: UUID
    ) -> tuple[Document, bytes]:
        doc = await self._repo.get_document(user_id=user_id, document_id=document_id)
        if doc is None:
            raise NexusError("Document not found.", "DOCUMENT_NOT_FOUND", 404)
        return doc, self._storage.read(doc.storage_key)

    async def delete_document(self, *, user_id: UUID, document_id: UUID) -> None:
        doc = await self._repo.get_document(user_id=user_id, document_id=document_id)
        if doc is None:
            raise NexusError("Document not found.", "DOCUMENT_NOT_FOUND", 404)
        self._storage.delete(doc.storage_key)
        await self._repo.delete_document(doc=doc)
        await self._audit.record(
            user_id=user_id,
            action="vault.document.delete",
            resource_type="document",
            resource_id=str(document_id),
            summary=f"Deleted document '{doc.original_filename}'",
        )

    async def search_chunks(
        self, *, user_id: UUID, query: str, limit: int = 8
    ) -> list[DocumentCitation]:
        rows = await self._repo.list_chunks_for_user(user_id=user_id)
        if not rows or not query.strip():
            return []
        q_vec, _ = await embedding_service.embed_one(text=query)
        q_terms = {w.lower() for w in query.split() if len(w) >= 2}
        scored: list[DocumentCitation] = []
        for chunk, doc in rows:
            vec_score = (
                cosine_similarity(q_vec, list(chunk.embedding))
                if chunk.embedding is not None
                else 0.0
            )
            kw_hits = sum(1 for t in q_terms if t in chunk.content.lower())
            kw_score = (kw_hits / max(1, len(q_terms))) if q_terms else 0.0
            score = round(0.65 * vec_score + 0.35 * kw_score, 4)
            if score > 0.02:
                scored.append(
                    DocumentCitation(
                        document_id=str(doc.id),
                        title=f"{doc.original_filename} (chunk {chunk.chunk_index + 1})",
                        excerpt=chunk.content[:320],
                        score=score,
                    )
                )
        scored.sort(key=lambda c: c.score, reverse=True)
        return scored[:limit]

    async def ask_document(
        self, *, user_id: UUID, document_id: UUID | None, question: str
    ) -> DocumentAskResponse:
        if document_id is not None:
            doc = await self._repo.get_document(user_id=user_id, document_id=document_id)
            if doc is None:
                raise NexusError("Document not found.", "DOCUMENT_NOT_FOUND", 404)

        rows = await self._repo.list_chunks_for_user(user_id=user_id, document_id=document_id)
        if not rows:
            return DocumentAskResponse(
                answer="No indexed document text is available yet for this query.",
                citations=[],
            )

        q_vec, _ = await embedding_service.embed_one(text=question)
        q_terms = {w.lower() for w in question.split() if len(w) >= 2}
        snippets: list[RetrievedContextSnippet] = []
        citations: list[DocumentCitation] = []

        scored: list[tuple[float, DocumentChunk, Document]] = []
        for chunk, doc in rows:
            vec_score = (
                cosine_similarity(q_vec, list(chunk.embedding))
                if chunk.embedding is not None
                else 0.0
            )
            kw_hits = sum(1 for t in q_terms if t in chunk.content.lower())
            kw_score = (kw_hits / max(1, len(q_terms))) if q_terms else 0.0
            score = round(0.65 * vec_score + 0.35 * kw_score, 4)
            scored.append((score, chunk, doc))
        scored.sort(key=lambda item: item[0], reverse=True)

        for score, chunk, doc in scored[:4]:
            title = f"{doc.original_filename} (chunk {chunk.chunk_index + 1})"
            snippets.append(
                RetrievedContextSnippet(
                    source_type="document",
                    source_id=str(doc.id),
                    title=title,
                    excerpt=chunk.content[:400],
                    score=score,
                )
            )
            citations.append(
                DocumentCitation(
                    document_id=str(doc.id),
                    title=title,
                    excerpt=chunk.content[:240],
                    score=score,
                )
            )

        context_text = "\n\n".join(f"[{s.title}]\n{s.excerpt}" for s in snippets)
        provider = provider_registry.get_llm(get_settings().ai_default_provider)
        chunks_out: list[str] = []
        async for ch in provider.stream_chat(
            messages=[
                ChatMessageInput(
                    role="system",
                    content=(
                        "Answer the user's question strictly from these document excerpts:\n"
                        f"{context_text}"
                    ),
                ),
                ChatMessageInput(role="user", content=question),
            ],
            model=get_settings().ai_default_model,
        ):
            if ch.text_delta:
                chunks_out.append(ch.text_delta)

        return DocumentAskResponse(answer="".join(chunks_out), citations=citations)
