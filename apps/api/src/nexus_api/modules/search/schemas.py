"""Schemas for Global Search results."""

from typing import Literal
from uuid import UUID

from pydantic import BaseModel

SearchItemType = Literal["task", "project", "note", "document", "conversation", "workflow"]


class GlobalSearchItem(BaseModel):
    """Unified search result entry for Ctrl+K Command Palette."""

    id: UUID
    item_type: SearchItemType
    title: str
    subtitle: str
    target_path: str


class GlobalSearchResponse(BaseModel):
    """Grouped/flat global search results."""

    query: str
    results: list[GlobalSearchItem]
