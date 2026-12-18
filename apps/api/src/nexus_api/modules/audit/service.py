"""Service layer for recording and retrieving user audit trails."""

from typing import Any, Protocol
from uuid import UUID

from nexus_api.modules.audit.models import ActivityLog


class AuditRepoProtocol(Protocol):
    """Contract for ActivityLog persistence."""

    async def create(
        self,
        *,
        user_id: UUID,
        action: str,
        resource_type: str,
        summary: str,
        resource_id: str | None = None,
        metadata: dict[str, Any] | None = None,
        ip_address: str | None = None,
    ) -> ActivityLog: ...

    async def list_recent(self, *, user_id: UUID, limit: int = 20) -> list[ActivityLog]: ...


class AuditService:
    """Emits structured audit events for security and productivity actions."""

    def __init__(self, repo: AuditRepoProtocol) -> None:
        self._repo = repo

    async def record(
        self,
        *,
        user_id: UUID,
        action: str,
        resource_type: str,
        summary: str,
        resource_id: str | None = None,
        metadata: dict[str, Any] | None = None,
        ip_address: str | None = None,
    ) -> ActivityLog:
        return await self._repo.create(
            user_id=user_id,
            action=action,
            resource_type=resource_type,
            summary=summary,
            resource_id=resource_id,
            metadata=metadata,
            ip_address=ip_address,
        )

    async def list_recent(self, *, user_id: UUID, limit: int = 20) -> list[ActivityLog]:
        bounded = max(1, min(limit, 100))
        return await self._repo.list_recent(user_id=user_id, limit=bounded)
