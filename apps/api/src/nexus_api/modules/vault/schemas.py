"""Pydantic schemas for Data Vault documents, previews, search, and AI Q&A."""

from datetime import datetime
from typing import Any
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field


class DocumentRead(BaseModel):
    """Serialized Data Vault document metadata."""

    model_config = ConfigDict(from_attributes=True)

    id: UUID
    filename: str
    original_filename: str
    mime_type: str
    size_bytes: int
    folder: str
    status: str
    extracted_metadata: dict[str, Any]
    error_message: str | None
    created_at: datetime
    updated_at: datetime


class DocumentChunkRead(BaseModel):
    """Indexed document chunk preview."""

    model_config = ConfigDict(from_attributes=True)

    id: UUID
    chunk_index: int
    content: str
    token_count: int


class DocumentDetailResponse(BaseModel):
    """Full document preview with extracted chunks."""

    document: DocumentRead
    chunks: list[DocumentChunkRead]
    preview_text: str


class DocumentAskRequest(BaseModel):
    """Question posed against a specific document or the entire vault."""

    question: str = Field(min_length=2, max_length=4000)


class DocumentCitation(BaseModel):
    """Chunk-level source reference returned by Vault AI Q&A."""

    document_id: str
    title: str
    excerpt: str
    score: float


class DocumentAskResponse(BaseModel):
    """Grounded AI answer with chunk-level source references."""

    answer: str
    citations: list[DocumentCitation]
