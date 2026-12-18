"""Command Center FastAPI endpoints."""

from fastapi import APIRouter, Depends
from sqlalchemy.ext.asyncio import AsyncSession

from nexus_api.core.database import get_db_session
from nexus_api.modules.auth.dependencies import get_current_user
from nexus_api.modules.auth.models import User
from nexus_api.modules.dashboard.repository import DashboardRepository
from nexus_api.modules.dashboard.schemas import DashboardSummaryResponse
from nexus_api.modules.dashboard.service import DashboardService

router = APIRouter(prefix="/dashboard", tags=["dashboard"])


def get_dashboard_repository(
    session: AsyncSession = Depends(get_db_session),
) -> DashboardRepository:
    return DashboardRepository(session)


def get_dashboard_service(
    repo: DashboardRepository = Depends(get_dashboard_repository),
) -> DashboardService:
    return DashboardService(repo=repo)


@router.get("", response_model=DashboardSummaryResponse)
async def get_dashboard_summary(
    current_user: User = Depends(get_current_user),
    service: DashboardService = Depends(get_dashboard_service),
) -> DashboardSummaryResponse:
    """Return user-scoped Command Center dashboard metrics and recent activity."""
    return await service.get_summary(user_id=current_user.id)
