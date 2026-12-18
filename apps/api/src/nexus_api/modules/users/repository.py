"""Repository for user profile and UserSettings persistence."""

from typing import Any
from uuid import UUID

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from nexus_api.modules.auth.models import User, UserSettings


class UsersRepository:
    """Data-access layer for user profile and UserSettings records."""

    def __init__(self, session: AsyncSession) -> None:
        self._session = session

    async def get_settings_for_user(self, user_id: UUID) -> UserSettings:
        stmt = select(UserSettings).where(UserSettings.user_id == user_id)
        result = await self._session.execute(stmt)
        settings_row = result.scalar_one_or_none()
        if settings_row is None:
            settings_row = UserSettings(user_id=user_id)
            self._session.add(settings_row)
            await self._session.flush()
        return settings_row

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
        await self._session.flush()
        return user

    async def update_password_hash(self, *, user: User, password_hash: str) -> None:
        user.password_hash = password_hash
        await self._session.flush()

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
        await self._session.flush()
        return settings_row
