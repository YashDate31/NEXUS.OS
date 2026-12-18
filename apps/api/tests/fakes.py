"""In-memory repository test doubles strictly for fast, DB-free unit/API tests."""

from datetime import UTC, datetime
from typing import Any
from uuid import UUID, uuid4

from nexus_api.modules.audit.models import ActivityLog
from nexus_api.modules.auth.models import User, UserSession, UserSettings
from nexus_api.modules.dashboard.schemas import (
    DashboardStats,
    PendingTaskItem,
    RecentConversationItem,
    RecentDocumentItem,
)


class InMemoryAuditRepo:
    """In-memory ActivityLog repository for tests."""

    def __init__(self) -> None:
        self.logs: list[ActivityLog] = []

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
    ) -> ActivityLog:
        now = datetime.now(UTC)
        row = ActivityLog(
            id=uuid4(),
            user_id=user_id,
            action=action,
            resource_type=resource_type,
            resource_id=resource_id,
            summary=summary,
            metadata_json=metadata or {},
            ip_address=ip_address,
            created_at=now,
            updated_at=now,
        )
        self.logs.append(row)
        return row

    async def list_recent(self, *, user_id: UUID, limit: int = 20) -> list[ActivityLog]:
        items = [x for x in self.logs if x.user_id == user_id]
        items.sort(key=lambda x: x.created_at, reverse=True)
        return items[:limit]


class InMemoryAuthRepo:
    """In-memory Auth repository matching AuthRepoProtocol."""

    def __init__(self) -> None:
        self.users: dict[UUID, User] = {}
        self.settings: dict[UUID, UserSettings] = {}
        self.sessions: dict[UUID, UserSession] = {}

    async def get_user_by_id(self, user_id: UUID) -> User | None:
        return self.users.get(user_id)

    async def get_user_by_email_or_username(self, identifier: str) -> User | None:
        key = identifier.strip().lower()
        for u in self.users.values():
            if u.email == key or u.username == key:
                return u
        return None

    async def create_user(
        self,
        *,
        email: str,
        username: str,
        password_hash: str,
        display_name: str,
    ) -> User:
        now = datetime.now(UTC)
        user = User(
            id=uuid4(),
            email=email.strip().lower(),
            username=username.strip().lower(),
            password_hash=password_hash,
            display_name=display_name.strip(),
            bio=None,
            timezone="UTC",
            is_active=True,
            role="user",
            created_at=now,
            updated_at=now,
        )
        self.users[user.id] = user
        self.settings[user.id] = UserSettings(
            id=uuid4(),
            user_id=user.id,
            default_provider="mock",
            default_model="nexus-mock-v1",
            system_prompt=None,
            encrypted_api_keys={},
            theme_prefs={
                "accent_intensity": "balanced",
                "glassmorphism": True,
                "density": "comfortable",
            },
            privacy_prefs={
                "audit_logging": True,
                "ai_include_notes": True,
                "ai_include_vault": True,
            },
            created_at=now,
            updated_at=now,
        )
        return user

    async def create_session(
        self,
        *,
        user_id: UUID,
        refresh_token_hash: str,
        expires_at: datetime,
        user_agent: str | None,
        ip_address: str | None,
    ) -> UserSession:
        now = datetime.now(UTC)
        s = UserSession(
            id=uuid4(),
            user_id=user_id,
            refresh_token_hash=refresh_token_hash,
            expires_at=expires_at,
            user_agent=user_agent,
            ip_address=ip_address,
            revoked_at=None,
            last_used_at=now,
            created_at=now,
            updated_at=now,
        )
        self.sessions[s.id] = s
        return s

    async def get_session_by_id_for_user(
        self, *, session_id: UUID, user_id: UUID
    ) -> UserSession | None:
        s = self.sessions.get(session_id)
        if s is None or s.user_id != user_id:
            return None
        return s

    async def get_session_by_refresh_hash(self, refresh_token_hash: str) -> UserSession | None:
        for s in self.sessions.values():
            if s.refresh_token_hash == refresh_token_hash:
                return s
        return None

    async def rotate_session_token(
        self,
        *,
        session_row: UserSession,
        new_refresh_token_hash: str,
        new_expires_at: datetime,
    ) -> UserSession:
        session_row.refresh_token_hash = new_refresh_token_hash
        session_row.expires_at = new_expires_at
        session_row.last_used_at = datetime.now(UTC)
        return session_row

    async def list_sessions_for_user(self, user_id: UUID) -> list[UserSession]:
        items = [s for s in self.sessions.values() if s.user_id == user_id]
        items.sort(key=lambda s: s.created_at, reverse=True)
        return items

    async def revoke_session(self, *, session_id: UUID, user_id: UUID) -> bool:
        s = await self.get_session_by_id_for_user(session_id=session_id, user_id=user_id)
        if s is None:
            return False
        if s.revoked_at is None:
            s.revoked_at = datetime.now(UTC)
        return True

    async def revoke_other_sessions(self, *, user_id: UUID, current_session_id: UUID) -> int:
        count = 0
        now = datetime.now(UTC)
        for s in self.sessions.values():
            if s.user_id == user_id and s.id != current_session_id and s.revoked_at is None:
                s.revoked_at = now
                count += 1
        return count


class InMemoryUsersRepo:
    """In-memory Users & UserSettings repository matching UsersRepoProtocol."""

    def __init__(self, auth_repo: InMemoryAuthRepo) -> None:
        self._auth = auth_repo

    async def get_settings_for_user(self, user_id: UUID) -> UserSettings:
        row = self._auth.settings.get(user_id)
        if row is None:
            now = datetime.now(UTC)
            row = UserSettings(
                id=uuid4(),
                user_id=user_id,
                default_provider="mock",
                default_model="nexus-mock-v1",
                system_prompt=None,
                encrypted_api_keys={},
                theme_prefs={},
                privacy_prefs={},
                created_at=now,
                updated_at=now,
            )
            self._auth.settings[user_id] = row
        return row

    async def update_profile(
        self,
        *,
        user: User,
        display_name: str | None,
        bio: str | None,
        timezone: str | None,
    ) -> User:
        if display_name is not None:
            user.display_name = display_name.strip()
        if bio is not None:
            user.bio = bio.strip()
        if timezone is not None:
            user.timezone = timezone.strip()
        return user

    async def update_password_hash(self, *, user: User, password_hash: str) -> None:
        user.password_hash = password_hash

    async def update_settings(
        self,
        *,
        settings_row: UserSettings,
        default_provider: str | None = None,
        default_model: str | None = None,
        system_prompt: str | None = None,
        encrypted_api_keys: dict[str, str] | None = None,
        theme_prefs: dict[str, Any] | None = None,
        privacy_prefs: dict[str, Any] | None = None,
    ) -> UserSettings:
        if default_provider is not None:
            settings_row.default_provider = default_provider.strip()
        if default_model is not None:
            settings_row.default_model = default_model.strip()
        if system_prompt is not None:
            settings_row.system_prompt = system_prompt
        if encrypted_api_keys is not None:
            settings_row.encrypted_api_keys = encrypted_api_keys
        if theme_prefs is not None:
            settings_row.theme_prefs = {**settings_row.theme_prefs, **theme_prefs}
        if privacy_prefs is not None:
            settings_row.privacy_prefs = {**settings_row.privacy_prefs, **privacy_prefs}
        return settings_row


class InMemoryDashboardRepo:
    """In-memory Command Center repository matching DashboardRepoProtocol."""

    def __init__(
        self,
        auth_repo: InMemoryAuthRepo,
        audit_repo: InMemoryAuditRepo,
    ) -> None:
        self._auth = auth_repo
        self._audit = audit_repo
        self.pending_tasks_by_user: dict[UUID, list[PendingTaskItem]] = {}
        self.stats_overrides: dict[UUID, DashboardStats] = {}

    async def get_stats(self, *, user_id: UUID) -> DashboardStats:
        if user_id in self.stats_overrides:
            return self.stats_overrides[user_id]
        pending = len(self.pending_tasks_by_user.get(user_id, []))
        return DashboardStats(
            tasks_total=pending,
            tasks_pending=pending,
            tasks_completed_7d=0,
            active_projects=0,
            notes_count=0,
            documents_count=0,
            conversations_count=0,
            active_workflows=0,
        )

    async def get_pending_tasks(self, *, user_id: UUID, limit: int = 6) -> list[PendingTaskItem]:
        return self.pending_tasks_by_user.get(user_id, [])[:limit]

    async def get_recent_conversations(
        self, *, user_id: UUID, limit: int = 5
    ) -> list[RecentConversationItem]:
        return []

    async def get_recent_documents(
        self, *, user_id: UUID, limit: int = 5
    ) -> list[RecentDocumentItem]:
        return []

    async def get_recent_activities(self, *, user_id: UUID, limit: int = 8) -> list[ActivityLog]:
        return await self._audit.list_recent(user_id=user_id, limit=limit)

    async def get_ai_defaults(self, *, user_id: UUID) -> tuple[str, str]:
        row = self._auth.settings.get(user_id)
        if row is None:
            return ("mock", "nexus-mock-v1")
        return (row.default_provider, row.default_model)
