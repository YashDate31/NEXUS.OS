"""Business logic for Neural Memory notes and tags."""

from typing import Protocol
from uuid import UUID

from nexus_api.core.exceptions import NexusError
from nexus_api.modules.audit.service import AuditService
from nexus_api.modules.memory.models import Note, Tag
from nexus_api.modules.memory.schemas import NoteCreate, NoteUpdate


class MemoryRepoProtocol(Protocol):
    """Contract for MemoryRepository."""

    async def list_tags(self, *, user_id: UUID) -> list[Tag]: ...

    async def list_notes(
        self,
        *,
        user_id: UUID,
        category: str | None = None,
        tag_name: str | None = None,
        query: str | None = None,
    ) -> list[Note]: ...

    async def get_note(self, *, user_id: UUID, note_id: UUID) -> Note | None: ...

    async def create_note(
        self,
        *,
        user_id: UUID,
        title: str,
        content: str,
        category: str,
        is_pinned: bool,
        tag_names: list[str],
    ) -> Note: ...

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
    ) -> Note: ...

    async def delete_note(self, *, note: Note) -> None: ...


class MemoryService:
    """Service managing user-owned Neural Memory notes and tags."""

    def __init__(self, repo: MemoryRepoProtocol, audit: AuditService) -> None:
        self._repo = repo
        self._audit = audit

    async def list_tags(self, *, user_id: UUID) -> list[Tag]:
        return await self._repo.list_tags(user_id=user_id)

    async def list_notes(
        self,
        *,
        user_id: UUID,
        category: str | None = None,
        tag_name: str | None = None,
        query: str | None = None,
    ) -> list[Note]:
        return await self._repo.list_notes(
            user_id=user_id, category=category, tag_name=tag_name, query=query
        )

    async def get_note(self, *, user_id: UUID, note_id: UUID) -> Note:
        note = await self._repo.get_note(user_id=user_id, note_id=note_id)
        if note is None:
            raise NexusError("Note not found.", "NOTE_NOT_FOUND", 404)
        return note

    async def create_note(self, *, user_id: UUID, payload: NoteCreate) -> Note:
        note = await self._repo.create_note(
            user_id=user_id,
            title=payload.title,
            content=payload.content,
            category=payload.category,
            is_pinned=payload.is_pinned,
            tag_names=payload.tag_names,
        )
        await self._audit.record(
            user_id=user_id,
            action="memory.note.create",
            resource_type="note",
            resource_id=str(note.id),
            summary=f"Created note '{note.title}'",
        )
        return note

    async def update_note(self, *, user_id: UUID, note_id: UUID, payload: NoteUpdate) -> Note:
        note = await self.get_note(user_id=user_id, note_id=note_id)
        updated = await self._repo.update_note(
            note=note,
            user_id=user_id,
            title=payload.title,
            content=payload.content,
            category=payload.category,
            is_pinned=payload.is_pinned,
            tag_names=payload.tag_names,
        )
        await self._audit.record(
            user_id=user_id,
            action="memory.note.update",
            resource_type="note",
            resource_id=str(updated.id),
            summary=f"Updated note '{updated.title}'",
        )
        return updated

    async def delete_note(self, *, user_id: UUID, note_id: UUID) -> None:
        note = await self.get_note(user_id=user_id, note_id=note_id)
        await self._repo.delete_note(note=note)
        await self._audit.record(
            user_id=user_id,
            action="memory.note.delete",
            resource_type="note",
            resource_id=str(note_id),
            summary=f"Deleted note '{note.title}'",
        )
