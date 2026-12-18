"""Global search service."""

from typing import Protocol
from uuid import UUID

from nexus_api.modules.search.schemas import GlobalSearchItem, GlobalSearchResponse


class SearchRepoProtocol(Protocol):
    async def search(
        self, *, user_id: UUID, query: str, limit_per_type: int = 5
    ) -> list[GlobalSearchItem]: ...


class SearchService:
    """Executes user-scoped cross-module search for Command Palette."""

    def __init__(self, repo: SearchRepoProtocol) -> None:
        self._repo = repo

    async def search(self, *, user_id: UUID, query: str) -> GlobalSearchResponse:
        cleaned = query.strip()
        if not cleaned:
            return GlobalSearchResponse(query="", results=[])
        items = await self._repo.search(user_id=user_id, query=cleaned, limit_per_type=5)
        return GlobalSearchResponse(query=cleaned, results=items)
