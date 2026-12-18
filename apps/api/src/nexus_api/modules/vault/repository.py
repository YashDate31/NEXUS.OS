"""SQLAlchemy async repository for Data Vault documents and chunks."""

from uuid import UUID

from sqlalchemy import desc, func, or_, select
from sqlalchemy.ext.asyncio import AsyncSession

from nexus_api.modules.vault.models import Document, DocumentChunk


class VaultRepository:
    """Data-access layer for user-owned documents and indexed chunks."""

    def __init__(self, session: AsyncSession) -> None:
        self._session = session

    async def list_documents(
        self,
        *,
        user_id: UUID,
        folder: str | None = None,
        query: str | None = None,
    ) -> list[Document]:
        stmt = select(Document).where(Document.user_id == user_id)
        if folder and folder != "all":
            stmt = stmt.where(Document.folder == folder)
        if query and query.strip():
            pattern = f"%{query.strip()}%"
            stmt = stmt.where(
                or_(
                    Document.original_filename.ilike(pattern),
                    Document.folder.ilike(pattern),
                )
            )
        stmt = stmt.order_by(desc(Document.created_at))
        return list((await self._session.execute(stmt)).scalars().all())

    async def get_document(self, *, user_id: UUID, document_id: UUID) -> Document | None:
        stmt = select(Document).where(Document.id == document_id, Document.user_id == user_id)
        return (await self._session.execute(stmt)).scalar_one_or_none()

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
    ) -> Document:
        doc = Document(
            user_id=user_id,
            filename=filename,
            original_filename=original_filename,
            mime_type=mime_type,
            size_bytes=size_bytes,
            storage_key=storage_key,
            folder=folder,
            status="pending",
        )
        self._session.add(doc)
        await self._session.flush()
        return doc

    async def mark_indexed(
        self,
        *,
        doc: Document,
        metadata: dict[str, object],
        chunks: list[tuple[int, str, list[float], str]],
    ) -> Document:
        doc.status = "indexed"
        doc.extracted_metadata = dict(metadata)
        doc.error_message = None
        for idx, text, vec, model in chunks:
            chunk = DocumentChunk(
                document_id=doc.id,
                user_id=doc.user_id,
                chunk_index=idx,
                content=text,
                token_count=len(text.split()),
                search_vector=func.to_tsvector("english", text),
                embedding=vec,
                embedding_model=model,
            )
            self._session.add(chunk)
        await self._session.flush()
        return doc

    async def mark_failed(self, *, doc: Document, error_message: str) -> Document:
        doc.status = "failed"
        doc.error_message = error_message[:1000]
        await self._session.flush()
        return doc

    async def list_chunks_for_document(
        self, *, user_id: UUID, document_id: UUID
    ) -> list[DocumentChunk]:
        stmt = (
            select(DocumentChunk)
            .where(
                DocumentChunk.document_id == document_id,
                DocumentChunk.user_id == user_id,
            )
            .order_by(DocumentChunk.chunk_index.asc())
        )
        return list((await self._session.execute(stmt)).scalars().all())

    async def list_chunks_for_user(
        self, *, user_id: UUID, document_id: UUID | None = None
    ) -> list[tuple[DocumentChunk, Document]]:
        stmt = (
            select(DocumentChunk, Document)
            .join(Document, DocumentChunk.document_id == Document.id)
            .where(DocumentChunk.user_id == user_id, Document.user_id == user_id)
        )
        if document_id is not None:
            stmt = stmt.where(Document.id == document_id)
        rows = (await self._session.execute(stmt)).all()
        return [(row[0], row[1]) for row in rows]

    async def delete_document(self, *, doc: Document) -> None:
        await self._session.delete(doc)
        await self._session.flush()
