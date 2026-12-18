"""Business logic for user profile, password updates, and encrypted settings."""

from typing import Any, Protocol
from uuid import UUID

from nexus_api.core.encryption import decrypt_secret, encrypt_secret, mask_secret
from nexus_api.core.exceptions import NexusError
from nexus_api.core.security import hash_password, verify_password
from nexus_api.modules.audit.service import AuditService
from nexus_api.modules.auth.models import User, UserSettings
from nexus_api.modules.users.schemas import (
    PasswordChangeRequest,
    ProfileUpdateRequest,
    SettingsRead,
    SettingsUpdateRequest,
)


class UsersRepoProtocol(Protocol):
    """Contract for UsersRepository."""

    async def get_settings_for_user(self, user_id: UUID) -> UserSettings: ...

    async def update_profile(
        self,
        *,
        user: User,
        display_name: str | None,
        bio: str | None,
        timezone: str | None,
    ) -> User: ...

    async def update_password_hash(self, *, user: User, password_hash: str) -> None: ...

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
    ) -> UserSettings: ...


class UsersService:
    """Service managing user profile, credentials, and encrypted settings."""

    def __init__(self, repo: UsersRepoProtocol, audit: AuditService) -> None:
        self._repo = repo
        self._audit = audit

    async def update_profile(
        self, *, user: User, payload: ProfileUpdateRequest, ip_address: str | None
    ) -> User:
        updated = await self._repo.update_profile(
            user=user,
            display_name=payload.display_name,
            bio=payload.bio,
            timezone=payload.timezone,
        )
        await self._audit.record(
            user_id=user.id,
            action="user.profile.update",
            resource_type="user",
            resource_id=str(user.id),
            summary="Updated user profile details",
            ip_address=ip_address,
        )
        return updated

    async def change_password(
        self, *, user: User, payload: PasswordChangeRequest, ip_address: str | None
    ) -> None:
        if not verify_password(payload.current_password, user.password_hash):
            raise NexusError(
                message="Current password is incorrect.",
                code="INVALID_PASSWORD",
                status_code=400,
            )
        await self._repo.update_password_hash(
            user=user, password_hash=hash_password(payload.new_password)
        )
        await self._audit.record(
            user_id=user.id,
            action="user.password.change",
            resource_type="user",
            resource_id=str(user.id),
            summary="Changed account password",
            ip_address=ip_address,
        )

    async def get_settings(self, *, user_id: UUID) -> SettingsRead:
        row = await self._repo.get_settings_for_user(user_id)
        return self._to_settings_read(row)

    async def update_settings(
        self,
        *,
        user_id: UUID,
        payload: SettingsUpdateRequest,
        ip_address: str | None,
    ) -> SettingsRead:
        row = await self._repo.get_settings_for_user(user_id)
        updated_keys: dict[str, str] | None = None
        if payload.api_keys is not None:
            merged = dict(row.encrypted_api_keys)
            for provider, raw_key in payload.api_keys.items():
                provider_key = provider.strip().lower()
                cleaned = raw_key.strip()
                if cleaned == "":
                    merged.pop(provider_key, None)
                else:
                    merged[provider_key] = encrypt_secret(cleaned)
            updated_keys = merged

        updated = await self._repo.update_settings(
            settings_row=row,
            default_provider=payload.default_provider,
            default_model=payload.default_model,
            system_prompt=payload.system_prompt,
            encrypted_api_keys=updated_keys,
            theme_prefs=payload.theme_prefs,
            privacy_prefs=payload.privacy_prefs,
        )
        await self._audit.record(
            user_id=user_id,
            action="user.settings.update",
            resource_type="user_settings",
            resource_id=str(updated.id),
            summary="Updated workspace and AI settings",
            ip_address=ip_address,
        )
        return self._to_settings_read(updated)

    @staticmethod
    def _to_settings_read(row: UserSettings) -> SettingsRead:
        masked_keys: dict[str, str] = {}
        for provider, ciphertext in row.encrypted_api_keys.items():
            try:
                masked_keys[provider] = mask_secret(decrypt_secret(ciphertext))
            except NexusError:
                masked_keys[provider] = "••••••••"
        return SettingsRead(
            default_provider=row.default_provider,
            default_model=row.default_model,
            system_prompt=row.system_prompt,
            configured_api_keys=masked_keys,
            theme_prefs=row.theme_prefs,
            privacy_prefs=row.privacy_prefs,
        )
