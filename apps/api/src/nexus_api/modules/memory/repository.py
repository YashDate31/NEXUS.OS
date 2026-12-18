"""SQLAlchemy async repository for Neural Memory Notes and Tags."""

from uuid import UUID

from sqlalchemy import desc, func, select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from nexus_api.modules.memory.models import Note, Tag
from nexus_api.modules.vault.models import Document, DocumentChunk


class MemoryRepository:
    """Data-access layer for user-owned notes and tags with PostgreSQL FTS."""

    def __init__(self, session: AsyncSession) -> None:
        self._session = session

    async def list_tags(self, *, user_id: UUID) -> list[Tag]:
        stmt = select(Tag).where(Tag.user_id == user_id).order_by(Tag.name.asc())
        return list((await self._session.execute(stmt)).scalars().all())

    async def upsert_tags(self, *, user_id: UUID, names: list[str]) -> list[Tag]:
        cleaned = list(dict.fromkeys(n.strip().lower() for n in names if n.strip()))
        if not cleaned:
            return []
        stmt = select(Tag).where(Tag.user_id == user_id, Tag.name.in_(cleaned))
        existing = {t.name: t for t in (await self._session.execute(stmt)).scalars().all()}
        result: list[Tag] = []
        for name in cleaned:
            tag = existing.get(name)
            if tag is None:
                tag = Tag(user_id=user_id, name=name)
                self._session.add(tag)
                await self._session.flush()
            result.append(tag)
        return result

    async def list_notes(
        self,
        *,
        user_id: UUID,
        category: str | None = None,
        tag_name: str | None = None,
        query: str | None = None,
    ) -> list[Note]:
        stmt = select(Note).options(selectinload(Note.tags)).where(Note.user_id == user_id)
        if category:
            stmt = stmt.where(Note.category == category)
        if tag_name:
            stmt = stmt.join(Note.tags).where(Tag.name == tag_name.strip().lower())
        if query and query.strip():
            ts_query = func.plainto_tsquery("english", query.strip())
            stmt = stmt.where(Note.search_vector.op("@@")(ts_query))
        stmt = stmt.order_by(desc(Note.is_pinned), desc(Note.updated_at))
        return list((await self._session.execute(stmt)).scalars().unique().all())

    async def get_note(self, *, user_id: UUID, note_id: UUID) -> Note | None:
        stmt = (
            select(Note)
            .options(selectinload(Note.tags))
            .where(Note.id == note_id, Note.user_id == user_id)
        )
        return (await self._session.execute(stmt)).scalar_one_or_none()

    async def create_note(
        self,
        *,
        user_id: UUID,
        title: str,
        content: str,
        category: str,
        is_pinned: bool,
        tag_names: list[str],
    ) -> Note:
        tags = await self.upsert_tags(user_id=user_id, names=tag_names)
        note = Note(
            user_id=user_id,
            title=title.strip(),
            content=content,
            category=category.strip(),
            is_pinned=is_pinned,
            tags=tags,
            search_vector=func.to_tsvector("english", f"{title.strip()} {content}"),
        )
        self._session.add(note)
        await self._session.flush()
        return note

    async def update_note(
        self,
        *,
        note: Note,
        user_id: UUID,
        title: str | None = None,
        content: str | None = None,
        category: str | None = None,
        is_pinned: bool | None = None,
        tag_names: list[str] | None = None,
    ) -> Note:
        if title is not None:
            note.title = title.strip()
        if content is not None:
            note.content = content
        if category is not None:
            note.category = category.strip()
        if is_pinned is not None:
            note.is_pinned = is_pinned
        if tag_names is not None:
            note.tags = await self.upsert_tags(user_id=user_id, names=tag_names)
        note.search_vector = func.to_tsvector("english", f"{note.title} {note.content}")
        await self._session.flush()
        return note

    async def delete_note(self, *, note: Note) -> None:
        await self._session.delete(note)
        await self._session.flush()

    async def set_note_embedding(
        self, *, note: Note, embedding: list[float], embedding_model: str
    ) -> Note:
        note.embedding = embedding
        note.embedding_model = embedding_model
        await self._session.flush()
        return note

    async def list_notes_for_user(self, *, user_id: UUID) -> list[Note]:
        return await self.list_notes(user_id=user_id)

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
