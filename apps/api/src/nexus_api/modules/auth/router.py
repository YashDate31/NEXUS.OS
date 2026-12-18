"""Authentication and session management FastAPI endpoints."""

from uuid import UUID

from fastapi import APIRouter, Depends, Request, Response, status

from nexus_api.core.rate_limit import rate_limit
from nexus_api.modules.auth.dependencies import (
    AuthContext,
    get_auth_context,
    get_auth_service,
)
from nexus_api.modules.auth.schemas import (
    AuthTokenResponse,
    LoginRequest,
    RefreshRequest,
    RegisterRequest,
    SessionRead,
    UserSummary,
)
from nexus_api.modules.auth.service import AuthService

router = APIRouter(prefix="/auth", tags=["auth"])


@router.post(
    "/register",
    response_model=AuthTokenResponse,
    status_code=status.HTTP_201_CREATED,
    dependencies=[Depends(rate_limit(limit=20, window_seconds=60, scope="auth-register"))],
)
async def register(
    payload: RegisterRequest,
    request: Request,
    service: AuthService = Depends(get_auth_service),
) -> AuthTokenResponse:
    """Register a new user account and issue access + refresh tokens."""
    return await service.register(
        email=payload.email,
        username=payload.username,
        password=payload.password,
        display_name=payload.display_name,
        user_agent=request.headers.get("user-agent"),
        ip_address=request.client.host if request.client else None,
    )


@router.post(
    "/login",
    response_model=AuthTokenResponse,
    dependencies=[Depends(rate_limit(limit=30, window_seconds=60, scope="auth-login"))],
)
async def login(
    payload: LoginRequest,
    request: Request,
    service: AuthService = Depends(get_auth_service),
) -> AuthTokenResponse:
    """Sign in with email or username and password."""
    return await service.login(
        identifier=payload.identifier,
        password=payload.password,
        user_agent=request.headers.get("user-agent"),
        ip_address=request.client.host if request.client else None,
    )


@router.post("/refresh", response_model=AuthTokenResponse)
async def refresh(
    payload: RefreshRequest,
    service: AuthService = Depends(get_auth_service),
) -> AuthTokenResponse:
    """Rotate a valid refresh token for a fresh access/refresh token pair."""
    return await service.refresh(refresh_token=payload.refresh_token)


@router.post("/logout", status_code=status.HTTP_204_NO_CONTENT)
async def logout(
    request: Request,
    ctx: AuthContext = Depends(get_auth_context),
    service: AuthService = Depends(get_auth_service),
) -> Response:
    """Revoke the current authenticated session."""
    await service.logout(
        user_id=ctx.user.id,
        session_id=ctx.session_id,
        ip_address=request.client.host if request.client else None,
    )
    return Response(status_code=status.HTTP_204_NO_CONTENT)


@router.get("/me", response_model=UserSummary)
async def me(ctx: AuthContext = Depends(get_auth_context)) -> UserSummary:
    """Return the currently authenticated user profile."""
    return UserSummary.model_validate(ctx.user)


@router.get("/sessions", response_model=list[SessionRead])
async def list_sessions(
    ctx: AuthContext = Depends(get_auth_context),
    service: AuthService = Depends(get_auth_service),
) -> list[SessionRead]:
    """List all authenticated sessions for the current user."""
    return await service.list_sessions(
        user_id=ctx.user.id,
        current_session_id=ctx.session_id,
    )


@router.delete("/sessions/others")
async def revoke_other_sessions(
    request: Request,
    ctx: AuthContext = Depends(get_auth_context),
    service: AuthService = Depends(get_auth_service),
) -> dict[str, int]:
    """Revoke all active sessions except the current one."""
    count = await service.revoke_other_sessions(
        user_id=ctx.user.id,
        current_session_id=ctx.session_id,
        ip_address=request.client.host if request.client else None,
    )
    return {"revoked_count": count}


@router.delete("/sessions/{session_id}", status_code=status.HTTP_204_NO_CONTENT)
async def revoke_session(
    session_id: UUID,
    request: Request,
    ctx: AuthContext = Depends(get_auth_context),
    service: AuthService = Depends(get_auth_service),
) -> Response:
    """Revoke a specific session owned by the current user."""
    await service.revoke_session(
        user_id=ctx.user.id,
        target_session_id=session_id,
        ip_address=request.client.host if request.client else None,
    )
    return Response(status_code=status.HTTP_204_NO_CONTENT)
