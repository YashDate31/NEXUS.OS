"""Authentication and session lifecycle service."""

from datetime import UTC, datetime, timedelta
from typing import Protocol
from uuid import UUID

from nexus_api.core.config import get_settings
from nexus_api.core.exceptions import NexusError
from nexus_api.core.security import (
    create_access_token,
    generate_refresh_token,
    hash_password,
    hash_refresh_token,
    verify_password,
)
from nexus_api.modules.audit.service import AuditService
from nexus_api.modules.auth.models import User, UserSession
from nexus_api.modules.auth.schemas import AuthTokenResponse, SessionRead, UserSummary


class AuthRepoProtocol(Protocol):
    """Repository contract for authentication & session persistence."""

    async def get_user_by_id(self, user_id: UUID) -> User | None: ...

    async def get_user_by_email_or_username(self, identifier: str) -> User | None: ...

    async def create_user(
        self,
        *,
        email: str,
        username: str,
        password_hash: str,
        display_name: str,
    ) -> User: ...

    async def create_session(
        self,
        *,
        user_id: UUID,
        refresh_token_hash: str,
        expires_at: datetime,
        user_agent: str | None,
        ip_address: str | None,
    ) -> UserSession: ...

    async def get_session_by_id_for_user(
        self, *, session_id: UUID, user_id: UUID
    ) -> UserSession | None: ...

    async def get_session_by_refresh_hash(self, refresh_token_hash: str) -> UserSession | None: ...

    async def rotate_session_token(
        self,
        *,
        session_row: UserSession,
        new_refresh_token_hash: str,
        new_expires_at: datetime,
    ) -> UserSession: ...

    async def list_sessions_for_user(self, user_id: UUID) -> list[UserSession]: ...

    async def revoke_session(self, *, session_id: UUID, user_id: UUID) -> bool: ...

    async def revoke_other_sessions(self, *, user_id: UUID, current_session_id: UUID) -> int: ...


class AuthService:
    """Orchestrates account registration, login, token rotation, and session revocation."""

    def __init__(self, repo: AuthRepoProtocol, audit: AuditService) -> None:
        self._repo = repo
        self._audit = audit

    async def register(
        self,
        *,
        email: str,
        username: str,
        password: str,
        display_name: str,
        user_agent: str | None,
        ip_address: str | None,
    ) -> AuthTokenResponse:
        existing_email = await self._repo.get_user_by_email_or_username(email)
        if existing_email is not None:
            raise NexusError(
                message="An account with this email already exists.",
                code="EMAIL_TAKEN",
                status_code=409,
            )
        existing_username = await self._repo.get_user_by_email_or_username(username)
        if existing_username is not None:
            raise NexusError(
                message="This username is already taken.",
                code="USERNAME_TAKEN",
                status_code=409,
            )

        user = await self._repo.create_user(
            email=email,
            username=username,
            password_hash=hash_password(password),
            display_name=display_name,
        )
        tokens = await self._issue_session(user=user, user_agent=user_agent, ip_address=ip_address)
        await self._audit.record(
            user_id=user.id,
            action="auth.register",
            resource_type="user",
            resource_id=str(user.id),
            summary="Account registered and initial session created",
            ip_address=ip_address,
        )
        return tokens

    async def login(
        self,
        *,
        identifier: str,
        password: str,
        user_agent: str | None,
        ip_address: str | None,
    ) -> AuthTokenResponse:
        user = await self._repo.get_user_by_email_or_username(identifier)
        if user is None or not verify_password(password, user.password_hash):
            raise NexusError(
                message="Invalid credentials.",
                code="INVALID_CREDENTIALS",
                status_code=401,
            )
        if not user.is_active:
            raise NexusError(
                message="This account is inactive.",
                code="ACCOUNT_DISABLED",
                status_code=403,
            )

        tokens = await self._issue_session(user=user, user_agent=user_agent, ip_address=ip_address)
        await self._audit.record(
            user_id=user.id,
            action="auth.login",
            resource_type="user",
            resource_id=str(user.id),
            summary="User signed in",
            ip_address=ip_address,
        )
        return tokens

    async def refresh(self, *, refresh_token: str) -> AuthTokenResponse:
        token_hash = hash_refresh_token(refresh_token)
        session_row = await self._repo.get_session_by_refresh_hash(token_hash)
        now = datetime.now(UTC)
        if (
            session_row is None
            or session_row.revoked_at is not None
            or session_row.expires_at <= now
        ):
            raise NexusError(
                message="Refresh token is invalid or expired.",
                code="INVALID_REFRESH_TOKEN",
                status_code=401,
            )

        user = await self._repo.get_user_by_id(session_row.user_id)
        if user is None or not user.is_active:
            raise NexusError(
                message="Account unavailable.",
                code="INVALID_REFRESH_TOKEN",
                status_code=401,
            )

        new_raw_refresh = generate_refresh_token()
        new_expires = now + timedelta(days=get_settings().refresh_token_expire_days)
        await self._repo.rotate_session_token(
            session_row=session_row,
            new_refresh_token_hash=hash_refresh_token(new_raw_refresh),
            new_expires_at=new_expires,
        )
        access_token, ttl = create_access_token(user.id, session_row.id)
        return AuthTokenResponse(
            access_token=access_token,
            refresh_token=new_raw_refresh,
            expires_in=ttl,
            user=UserSummary.model_validate(user),
        )

    async def logout(self, *, user_id: UUID, session_id: UUID, ip_address: str | None) -> None:
        await self._repo.revoke_session(session_id=session_id, user_id=user_id)
        await self._audit.record(
            user_id=user_id,
            action="auth.logout",
            resource_type="user_session",
            resource_id=str(session_id),
            summary="Signed out of active session",
            ip_address=ip_address,
        )

    async def list_sessions(self, *, user_id: UUID, current_session_id: UUID) -> list[SessionRead]:
        rows = await self._repo.list_sessions_for_user(user_id)
        items: list[SessionRead] = []
        for row in rows:
            item = SessionRead.model_validate(row)
            item.is_current = row.id == current_session_id
            items.append(item)
        return items

    async def revoke_session(
        self,
        *,
        user_id: UUID,
        target_session_id: UUID,
        ip_address: str | None,
    ) -> None:
        revoked = await self._repo.revoke_session(session_id=target_session_id, user_id=user_id)
        if not revoked:
            raise NexusError(
                message="Session not found.",
                code="SESSION_NOT_FOUND",
                status_code=404,
            )
        await self._audit.record(
            user_id=user_id,
            action="auth.session.revoke",
            resource_type="user_session",
            resource_id=str(target_session_id),
            summary="Revoked an authenticated session",
            ip_address=ip_address,
        )

    async def revoke_other_sessions(
        self, *, user_id: UUID, current_session_id: UUID, ip_address: str | None
    ) -> int:
        count = await self._repo.revoke_other_sessions(
            user_id=user_id, current_session_id=current_session_id
        )
        await self._audit.record(
            user_id=user_id,
            action="auth.session.revoke_others",
            resource_type="user_session",
            summary=f"Revoked {count} other active session(s)",
            ip_address=ip_address,
        )
        return count

    async def _issue_session(
        self, *, user: User, user_agent: str | None, ip_address: str | None
    ) -> AuthTokenResponse:
        raw_refresh = generate_refresh_token()
        expires_at = datetime.now(UTC) + timedelta(days=get_settings().refresh_token_expire_days)
        session_row = await self._repo.create_session(
            user_id=user.id,
            refresh_token_hash=hash_refresh_token(raw_refresh),
            expires_at=expires_at,
            user_agent=user_agent,
            ip_address=ip_address,
        )
        access_token, ttl = create_access_token(user.id, session_row.id)
        return AuthTokenResponse(
            access_token=access_token,
            refresh_token=raw_refresh,
            expires_in=ttl,
            user=UserSummary.model_validate(user),
        )
