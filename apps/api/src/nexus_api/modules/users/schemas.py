"""Pydantic schemas for user profile, password management, and encrypted settings."""

from typing import Any

from pydantic import BaseModel, Field


class ProfileUpdateRequest(BaseModel):
    """Editable user profile fields."""

    display_name: str | None = Field(default=None, min_length=1, max_length=120)
    bio: str | None = Field(default=None, max_length=1000)
    timezone: str | None = Field(default=None, min_length=1, max_length=64)


class PasswordChangeRequest(BaseModel):
    """Password change request requiring current password verification."""

    current_password: str = Field(min_length=1, max_length=128)
    new_password: str = Field(min_length=8, max_length=128)


class SettingsRead(BaseModel):
    """Serialized user settings with masked API key previews only."""

    default_provider: str
    default_model: str
    system_prompt: str | None
    configured_api_keys: dict[str, str]
    theme_prefs: dict[str, Any]
    privacy_prefs: dict[str, Any]


class SettingsUpdateRequest(BaseModel):
    """Partial update for user AI, theme, privacy, and API key settings."""

    default_provider: str | None = Field(default=None, min_length=1, max_length=64)
    default_model: str | None = Field(default=None, min_length=1, max_length=128)
    system_prompt: str | None = Field(default=None, max_length=4000)
    api_keys: dict[str, str] | None = None
    theme_prefs: dict[str, Any] | None = None
    privacy_prefs: dict[str, Any] | None = None
