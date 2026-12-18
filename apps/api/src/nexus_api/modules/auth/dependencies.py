"""FastAPI dependencies for resolving authenticated user and active session."""

from dataclasses import dataclass
from uuid import UUID

from fastapi import Depends
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from sqlalchemy.ext.asyncio import AsyncSession

from nexus_api.core.database import get_db_session
from nexus_api.core.exceptions import NexusError
from nexus_api.core.security import decode_access_token
from nexus_api.modules.audit.repository import AuditRepository
from nexus_api.modules.audit.service import AuditService
from nexus_api.modules.auth.models import User
from nexus_api.modules.auth.repository import AuthRepository
from nexus_api.modules.auth.service import AuthService

_bearer_scheme = HTTPBearer(auto_error=False)


@dataclass(frozen=True)
class AuthContext:
    """Verified authenticated user and session ID for the current request."""

    user: User
    session_id: UUID


def get_auth_repository(
    session: AsyncSession = Depends(get_db_session),
) -> AuthRepository:
    return AuthRepository(session)


def get_audit_service(
    session: AsyncSession = Depends(get_db_session),
) -> AuditService:
    return AuditService(AuditRepository(session))


def get_auth_service(
    repo: AuthRepository = Depends(get_auth_repository),
    audit: AuditService = Depends(get_audit_service),
) -> AuthService:
    return AuthService(repo=repo, audit=audit)


async def get_auth_context(
    credentials: HTTPAuthorizationCredentials | None = Depends(_bearer_scheme),
    repo: AuthRepository = Depends(get_auth_repository),
) -> AuthContext:
    """Authenticate Bearer JWT and verify the session has not been revoked."""
    if credentials is None or credentials.scheme.lower() != "bearer":
        raise NexusError(
            message="Authentication required.",
            code="UNAUTHORIZED",
            status_code=401,
        )

    payload = decode_access_token(credentials.credentials)
    try:
        user_id = UUID(str(payload["sub"]))
        session_id = UUID(str(payload["sid"]))
    except ValueError as exc:
        raise NexusError(
            message="Invalid token identifiers.",
            code="INVALID_TOKEN",
            status_code=401,
        ) from exc

    user = await repo.get_user_by_id(user_id)
    if user is None or not user.is_active:
        raise NexusError(
            message="User account not found or inactive.",
            code="UNAUTHORIZED",
            status_code=401,
        )

    session_row = await repo.get_session_by_id_for_user(session_id=session_id, user_id=user.id)
    if session_row is None or session_row.revoked_at is not None:
        raise NexusError(
            message="Session has been revoked.",
            code="SESSION_REVOKED",
            status_code=401,
        )

    return AuthContext(user=user, session_id=session_id)


async def get_current_user(
    ctx: AuthContext = Depends(get_auth_context),
) -> User:
    """Convenience dependency returning the authenticated User ORM entity."""
    return ctx.user
