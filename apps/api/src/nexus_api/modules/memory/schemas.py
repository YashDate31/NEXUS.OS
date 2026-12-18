"""Pydantic schemas for Neural Memory Notes and Tags."""

from datetime import datetime
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field


class TagCreate(BaseModel):
    """Create or upsert tag payload."""

    name: str = Field(min_length=1, max_length=64)
    color: str = Field(default="#A855F7", pattern=r"^#[0-9A-Fa-f]{6}$")


class TagRead(BaseModel):
    """Serialized tag record."""

    model_config = ConfigDict(from_attributes=True)

    id: UUID
    name: str
    color: str


class NoteCreate(BaseModel):
    """Create note payload."""

    title: str = Field(min_length=1, max_length=300)
    content: str = Field(default="", max_length=100000)
    category: str = Field(default="general", min_length=1, max_length=64)
    is_pinned: bool = False
    tag_names: list[str] = Field(default_factory=list)


class NoteUpdate(BaseModel):
    """Partial update for a note."""

    title: str | None = Field(default=None, min_length=1, max_length=300)
    content: str | None = Field(default=None, max_length=100000)
    category: str | None = Field(default=None, min_length=1, max_length=64)
    is_pinned: bool | None = None
    tag_names: list[str] | None = None


class NoteRead(BaseModel):
    """Serialized note with linked tags."""

    model_config = ConfigDict(from_attributes=True)

    id: UUID
    title: str
    content: str
    category: str
    is_pinned: bool
    tags: list[TagRead]
    created_at: datetime
    updated_at: datetime


class SemanticSearchHit(BaseModel):
    """Ranked semantic/hybrid note search result."""

    note: NoteRead
    score: float


class KnowledgeGraphNode(BaseModel):
    """Node in the Neural Memory knowledge graph."""

    id: str
    node_type: str
    label: str
    category: str | None = None


class KnowledgeGraphEdge(BaseModel):
    """Edge connecting notes and tags by relationship or semantic similarity."""

    source: str
    target: str
    relation: str
    weight: float = 1.0


class KnowledgeGraphResponse(BaseModel):
    """User-scoped knowledge graph payload."""

    nodes: list[KnowledgeGraphNode]
    edges: list[KnowledgeGraphEdge]
