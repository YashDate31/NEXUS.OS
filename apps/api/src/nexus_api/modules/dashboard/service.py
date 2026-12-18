"""Service layer assembling Command Center dashboard payload."""

from typing import Protocol
from uuid import UUID

from nexus_api.modules.audit.models import ActivityLog
from nexus_api.modules.audit.schemas import ActivityLogRead
from nexus_api.modules.dashboard.schemas import (
    DashboardStats,
    DashboardSummaryResponse,
    PendingTaskItem,
    RecentConversationItem,
    RecentDocumentItem,
    SystemStatusSummary,
)


class DashboardRepoProtocol(Protocol):
    """Contract for Command Center read-only aggregate queries."""

    async def get_stats(self, *, user_id: UUID) -> DashboardStats: ...

    async def get_pending_tasks(
        self, *, user_id: UUID, limit: int = 6
    ) -> list[PendingTaskItem]: ...

    async def get_recent_conversations(
        self, *, user_id: UUID, limit: int = 5
    ) -> list[RecentConversationItem]: ...

    async def get_recent_documents(
        self, *, user_id: UUID, limit: int = 5
    ) -> list[RecentDocumentItem]: ...

    async def get_recent_activities(
        self, *, user_id: UUID, limit: int = 8
    ) -> list[ActivityLog]: ...

    async def get_ai_defaults(self, *, user_id: UUID) -> tuple[str, str]: ...


class DashboardService:
    """Composes Command Center metrics, pending tasks, AI/vault feeds, and status."""

    def __init__(self, repo: DashboardRepoProtocol) -> None:
        self._repo = repo

    async def get_summary(self, *, user_id: UUID) -> DashboardSummaryResponse:
        stats = await self._repo.get_stats(user_id=user_id)
        pending_tasks = await self._repo.get_pending_tasks(user_id=user_id, limit=6)
        recent_conversations = await self._repo.get_recent_conversations(user_id=user_id, limit=5)
        recent_documents = await self._repo.get_recent_documents(user_id=user_id, limit=5)
        activities = await self._repo.get_recent_activities(user_id=user_id, limit=8)
        ai_provider, ai_model = await self._repo.get_ai_defaults(user_id=user_id)

        return DashboardSummaryResponse(
            stats=stats,
            pending_tasks=pending_tasks,
            recent_conversations=recent_conversations,
            recent_documents=recent_documents,
            recent_activities=[ActivityLogRead.model_validate(a) for a in activities],
            system_status=SystemStatusSummary(
                api_status="ok",
                ai_provider=ai_provider,
                ai_model=ai_model,
            ),
        )
