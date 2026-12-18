"""Hybrid FTS + pgvector semantic retrieval service for Neural Memory and Data Vault."""

import math
from dataclasses import dataclass
from typing import Protocol
from uuid import UUID

from nexus_api.ai.embedding_service import embedding_service
from nexus_api.ai.prompt_manager import RetrievedContextSnippet
from nexus_api.modules.memory.models import Note
from nexus_api.modules.vault.models import Document, DocumentChunk


def cosine_similarity(a: list[float], b: list[float]) -> float:
    """Compute cosine similarity between two equal-length float vectors."""
    if not a or not b or len(a) != len(b):
        return 0.0
    dot = sum(x * y for x, y in zip(a, b, strict=True))
    na = math.sqrt(sum(x * x for x in a))
    nb = math.sqrt(sum(y * y for y in b))
    if na == 0.0 or nb == 0.0:
        return 0.0
    return max(0.0, min(1.0, dot / (na * nb)))


@dataclass(frozen=True)
class RankedMemoryHit:
    """Semantic/hybrid search hit for a user note."""

    note: Note
    score: float


class RetrievalSourceProtocol(Protocol):
    """Protocol supplying user-owned notes and optional document chunks for retrieval."""

    async def list_notes_for_user(self, *, user_id: UUID) -> list[Note]: ...

    async def list_chunks_for_user(
        self, *, user_id: UUID, document_id: UUID | None = None
    ) -> list[tuple[DocumentChunk, Document]]: ...


class RetrievalService:
    """Performs user-isolated hybrid keyword + vector retrieval (RRF)."""

    def __init__(self, source: RetrievalSourceProtocol) -> None:
        self._source = source

    async def search_notes_hybrid(
        self,
        *,
        user_id: UUID,
        query: str,
        limit: int = 10,
    ) -> list[RankedMemoryHit]:
        notes = await self._source.list_notes_for_user(user_id=user_id)
        if not notes or not query.strip():
            return []

        query_vec, _ = await embedding_service.embed_one(text=query)
        q_terms = {w.lower() for w in query.split() if len(w) >= 2}

        scored: list[RankedMemoryHit] = []
        for note in notes:
            vec_score = (
                cosine_similarity(query_vec, list(note.embedding))
                if note.embedding is not None
                else 0.0
            )
            haystack = f"{note.title} {note.content}".lower()
            kw_hits = sum(1 for term in q_terms if term in haystack)
            kw_score = (kw_hits / max(1, len(q_terms))) if q_terms else 0.0
            combined = 0.65 * vec_score + 0.35 * kw_score
            if combined > 0.02:
                scored.append(RankedMemoryHit(note=note, score=round(combined, 4)))

        scored.sort(key=lambda h: h.score, reverse=True)
        return scored[:limit]

    async def related_notes(
        self,
        *,
        user_id: UUID,
        target_note: Note,
        limit: int = 5,
    ) -> list[RankedMemoryHit]:
        notes = await self._source.list_notes_for_user(user_id=user_id)
        target_tags = {t.name for t in target_note.tags}
        hits: list[RankedMemoryHit] = []
        for candidate in notes:
            if candidate.id == target_note.id:
                continue
            vec_score = (
                cosine_similarity(list(target_note.embedding), list(candidate.embedding))
                if target_note.embedding is not None and candidate.embedding is not None
                else 0.0
            )
            cand_tags = {t.name for t in candidate.tags}
            tag_overlap = (
                len(target_tags & cand_tags) / max(1, len(target_tags | cand_tags))
                if (target_tags or cand_tags)
                else 0.0
            )
            score = round(0.7 * vec_score + 0.3 * tag_overlap, 4)
            if score > 0.05:
                hits.append(RankedMemoryHit(note=candidate, score=score))

        hits.sort(key=lambda h: h.score, reverse=True)
        return hits[:limit]

    async def retrieve_for_user(
        self,
        *,
        user_id: UUID,
        query: str,
        limit: int = 4,
        document_id: UUID | None = None,
    ) -> list[RetrievedContextSnippet]:
        snippets: list[RetrievedContextSnippet] = []

        if document_id is None:
            note_hits = await self.search_notes_hybrid(user_id=user_id, query=query, limit=limit)
            for hit in note_hits:
                snippets.append(
                    RetrievedContextSnippet(
                        source_type="note",
                        source_id=str(hit.note.id),
                        title=hit.note.title,
                        excerpt=hit.note.content[:320],
                        score=hit.score,
                    )
                )

        chunk_rows = await self._source.list_chunks_for_user(
            user_id=user_id, document_id=document_id
        )
        if chunk_rows and query.strip():
            query_vec, _ = await embedding_service.embed_one(text=query)
            q_terms = {w.lower() for w in query.split() if len(w) >= 2}
            for chunk, doc in chunk_rows:
                vec_score = (
                    cosine_similarity(query_vec, list(chunk.embedding))
                    if chunk.embedding is not None
                    else 0.0
                )
                kw_hits = sum(1 for t in q_terms if t in chunk.content.lower())
                kw_score = (kw_hits / max(1, len(q_terms))) if q_terms else 0.0
                score = round(0.65 * vec_score + 0.35 * kw_score, 4)
                if score > 0.02 or document_id is not None:
                    snippets.append(
                        RetrievedContextSnippet(
                            source_type="document",
                            source_id=str(doc.id),
                            title=f"{doc.original_filename} (chunk {chunk.chunk_index + 1})",
                            excerpt=chunk.content[:320],
                            score=score,
                        )
                    )

        snippets.sort(key=lambda s: s.score, reverse=True)
        return snippets[:limit]
