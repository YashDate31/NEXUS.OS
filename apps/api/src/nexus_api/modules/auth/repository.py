"""Repository for user accounts, default settings, and revocable sessions."""

from datetime import UTC, datetime
from typing import Any, cast
from uuid import UUID

from sqlalchemy import desc, or_, select, update
from sqlalchemy.engine import CursorResult
from sqlalchemy.ext.asyncio import AsyncSession

from nexus_api.modules.auth.models import User, UserSession, UserSettings


class AuthRepository:
    """Pure SQLAlchemy async data access for auth and sessions."""

    def __init__(self, session: AsyncSession) -> None:
        self._session = session

    async def get_user_by_id(self, user_id: UUID) -> User | None:
        stmt = select(User).where(User.id == user_id)
        result = await self._session.execute(stmt)
        return result.scalar_one_or_none()

    async def get_user_by_email_or_username(self, identifier: str) -> User | None:
        normalized = identifier.strip().lower()
        stmt = select(User).where(or_(User.email == normalized, User.username == normalized))
        result = await self._session.execute(stmt)
        return result.scalar_one_or_none()

    async def create_user(
        self,
        *,
        email: str,
        username: str,
        password_hash: str,
        display_name: str,
    ) -> User:
        user = User(
            email=email.strip().lower(),
            username=username.strip().lower(),
            password_hash=password_hash,
            display_name=display_name.strip(),
        )
        self._session.add(user)
        await self._session.flush()

        default_settings = UserSettings(
            user_id=user.id,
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
        )
        self._session.add(default_settings)
        await self._session.flush()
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
        session_row = UserSession(
            user_id=user_id,
            refresh_token_hash=refresh_token_hash,
            expires_at=expires_at,
            user_agent=user_agent,
            ip_address=ip_address,
            last_used_at=datetime.now(UTC),
        )
        self._session.add(session_row)
        await self._session.flush()
        return session_row

    async def get_session_by_id_for_user(
        self, *, session_id: UUID, user_id: UUID
    ) -> UserSession | None:
        stmt = select(UserSession).where(
            UserSession.id == session_id, UserSession.user_id == user_id
        )
        result = await self._session.execute(stmt)
        return result.scalar_one_or_none()

    async def get_session_by_refresh_hash(self, refresh_token_hash: str) -> UserSession | None:
        stmt = select(UserSession).where(UserSession.refresh_token_hash == refresh_token_hash)
        result = await self._session.execute(stmt)
        return result.scalar_one_or_none()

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
        await self._session.flush()
        return session_row

    async def list_sessions_for_user(self, user_id: UUID) -> list[UserSession]:
        stmt = (
            select(UserSession)
            .where(UserSession.user_id == user_id)
            .order_by(desc(UserSession.created_at))
        )
        result = await self._session.execute(stmt)
        return list(result.scalars().all())

    async def revoke_session(self, *, session_id: UUID, user_id: UUID) -> bool:
        session_row = await self.get_session_by_id_for_user(session_id=session_id, user_id=user_id)
        if session_row is None:
            return False
        if session_row.revoked_at is None:
            session_row.revoked_at = datetime.now(UTC)
            await self._session.flush()
        return True

    async def revoke_other_sessions(self, *, user_id: UUID, current_session_id: UUID) -> int:
        stmt = (
            update(UserSession)
            .where(
                UserSession.user_id == user_id,
                UserSession.id != current_session_id,
                UserSession.revoked_at.is_(None),
            )
            .values(revoked_at=datetime.now(UTC))
        )
        result = await self._session.execute(stmt)
        cursor = cast(CursorResult[Any], result)
        return int(cursor.rowcount or 0)
