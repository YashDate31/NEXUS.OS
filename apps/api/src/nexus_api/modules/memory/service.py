"""Business logic for Neural Memory notes, embeddings, semantic search, and graph."""

from typing import Protocol
from uuid import UUID

from nexus_api.ai.embedding_service import embedding_service
from nexus_api.ai.retrieval_service import (
    RetrievalService,
    cosine_similarity,
)
from nexus_api.core.exceptions import NexusError
from nexus_api.modules.audit.service import AuditService
from nexus_api.modules.memory.models import Note, Tag
from nexus_api.modules.memory.schemas import (
    KnowledgeGraphEdge,
    KnowledgeGraphNode,
    KnowledgeGraphResponse,
    NoteCreate,
    NoteRead,
    NoteUpdate,
    SemanticSearchHit,
)
from nexus_api.modules.vault.models import Document, DocumentChunk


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

    async def set_note_embedding(
        self, *, note: Note, embedding: list[float], embedding_model: str
    ) -> Note: ...

    async def list_notes_for_user(self, *, user_id: UUID) -> list[Note]: ...

    async def list_chunks_for_user(
        self, *, user_id: UUID, document_id: UUID | None = None
    ) -> list[tuple[DocumentChunk, Document]]: ...


class MemoryService:
    """Service managing Neural Memory notes, embeddings, semantic search, and graph."""

    def __init__(self, repo: MemoryRepoProtocol, audit: AuditService) -> None:
        self._repo = repo
        self._audit = audit
        self._retrieval = RetrievalService(repo)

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
        vec, used_model = await embedding_service.embed_one(text=f"{note.title}\n{note.content}")
        await self._repo.set_note_embedding(note=note, embedding=vec, embedding_model=used_model)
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
        vec, used_model = await embedding_service.embed_one(
            text=f"{updated.title}\n{updated.content}"
        )
        await self._repo.set_note_embedding(note=updated, embedding=vec, embedding_model=used_model)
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

    async def semantic_search(
        self, *, user_id: UUID, query: str, limit: int = 10
    ) -> list[SemanticSearchHit]:
        hits = await self._retrieval.search_notes_hybrid(user_id=user_id, query=query, limit=limit)
        return [
            SemanticSearchHit(note=NoteRead.model_validate(h.note), score=h.score) for h in hits
        ]

    async def get_related_notes(
        self, *, user_id: UUID, note_id: UUID, limit: int = 5
    ) -> list[SemanticSearchHit]:
        target = await self.get_note(user_id=user_id, note_id=note_id)
        hits = await self._retrieval.related_notes(user_id=user_id, target_note=target, limit=limit)
        return [
            SemanticSearchHit(note=NoteRead.model_validate(h.note), score=h.score) for h in hits
        ]

    async def build_knowledge_graph(self, *, user_id: UUID) -> KnowledgeGraphResponse:
        notes = await self._repo.list_notes_for_user(user_id=user_id)
        tags = await self._repo.list_tags(user_id=user_id)

        nodes: list[KnowledgeGraphNode] = [
            KnowledgeGraphNode(
                id=f"note:{n.id}",
                node_type="note",
                label=n.title,
                category=n.category,
            )
            for n in notes
        ]
        nodes.extend(
            KnowledgeGraphNode(
                id=f"tag:{t.id}",
                node_type="tag",
                label=f"#{t.name}",
                category="tag",
            )
            for t in tags
        )

        edges: list[KnowledgeGraphEdge] = []
        for n in notes:
            for t in n.tags:
                edges.append(
                    KnowledgeGraphEdge(
                        source=f"note:{n.id}",
                        target=f"tag:{t.id}",
                        relation="tagged_with",
                        weight=1.0,
                    )
                )

        for i, a in enumerate(notes):
            if a.embedding is None:
                continue
            for b in notes[i + 1 :]:
                if b.embedding is None:
                    continue
                sim = cosine_similarity(list(a.embedding), list(b.embedding))
                if sim >= 0.25:
                    edges.append(
                        KnowledgeGraphEdge(
                            source=f"note:{a.id}",
                            target=f"note:{b.id}",
                            relation="semantically_related",
                            weight=round(sim, 3),
                        )
                    )

        return KnowledgeGraphResponse(nodes=nodes, edges=edges)
