"""User profile, settings, and activity log endpoints."""

from fastapi import APIRouter, Depends, Request, Response, status
from sqlalchemy.ext.asyncio import AsyncSession

from nexus_api.core.database import get_db_session
from nexus_api.modules.audit.schemas import ActivityLogRead
from nexus_api.modules.audit.service import AuditService
from nexus_api.modules.auth.dependencies import get_audit_service, get_current_user
from nexus_api.modules.auth.models import User
from nexus_api.modules.auth.schemas import UserSummary
from nexus_api.modules.users.repository import UsersRepository
from nexus_api.modules.users.schemas import (
    PasswordChangeRequest,
    ProfileUpdateRequest,
    SettingsRead,
    SettingsUpdateRequest,
)
from nexus_api.modules.users.service import UsersService

router = APIRouter(prefix="/users", tags=["users"])


def get_users_repository(
    session: AsyncSession = Depends(get_db_session),
) -> UsersRepository:
    return UsersRepository(session)


def get_users_service(
    repo: UsersRepository = Depends(get_users_repository),
    audit: AuditService = Depends(get_audit_service),
) -> UsersService:
    return UsersService(repo=repo, audit=audit)


@router.patch("/me/profile", response_model=UserSummary)
async def update_profile(
    payload: ProfileUpdateRequest,
    request: Request,
    current_user: User = Depends(get_current_user),
    service: UsersService = Depends(get_users_service),
) -> UserSummary:
    """Update authenticated user's profile."""
    user = await service.update_profile(
        user=current_user,
        payload=payload,
        ip_address=request.client.host if request.client else None,
    )
    return UserSummary.model_validate(user)


@router.post("/me/password", status_code=status.HTTP_204_NO_CONTENT)
async def change_password(
    payload: PasswordChangeRequest,
    request: Request,
    current_user: User = Depends(get_current_user),
    service: UsersService = Depends(get_users_service),
) -> Response:
    """Change authenticated user's password after verifying current password."""
    await service.change_password(
        user=current_user,
        payload=payload,
        ip_address=request.client.host if request.client else None,
    )
    return Response(status_code=status.HTTP_204_NO_CONTENT)


@router.get("/me/settings", response_model=SettingsRead)
async def get_settings_me(
    current_user: User = Depends(get_current_user),
    service: UsersService = Depends(get_users_service),
) -> SettingsRead:
    """Fetch user AI, theme, privacy, and masked API key settings."""
    return await service.get_settings(user_id=current_user.id)


@router.patch("/me/settings", response_model=SettingsRead)
async def update_settings_me(
    payload: SettingsUpdateRequest,
    request: Request,
    current_user: User = Depends(get_current_user),
    service: UsersService = Depends(get_users_service),
) -> SettingsRead:
    """Update user AI, theme, privacy, and encrypted API key settings."""
    return await service.update_settings(
        user_id=current_user.id,
        payload=payload,
        ip_address=request.client.host if request.client else None,
    )


@router.get("/me/activity", response_model=list[ActivityLogRead])
async def list_my_activity(
    limit: int = 20,
    current_user: User = Depends(get_current_user),
    audit: AuditService = Depends(get_audit_service),
) -> list[ActivityLogRead]:
    """List recent audit activity entries for the authenticated user."""
    logs = await audit.list_recent(user_id=current_user.id, limit=limit)
    return [ActivityLogRead.model_validate(item) for item in logs]
