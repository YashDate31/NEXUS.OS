"""Global search FastAPI router."""

from fastapi import APIRouter, Depends, Query
from sqlalchemy.ext.asyncio import AsyncSession

from nexus_api.core.database import get_db_session
from nexus_api.modules.auth.dependencies import get_current_user
from nexus_api.modules.auth.models import User
from nexus_api.modules.search.repository import SearchRepository
from nexus_api.modules.search.schemas import GlobalSearchResponse
from nexus_api.modules.search.service import SearchService

router = APIRouter(prefix="/search", tags=["search"])


def get_search_repository(
    session: AsyncSession = Depends(get_db_session),
) -> SearchRepository:
    return SearchRepository(session)


def get_search_service(
    repo: SearchRepository = Depends(get_search_repository),
) -> SearchService:
    return SearchService(repo=repo)


@router.get("", response_model=GlobalSearchResponse)
async def global_search(
    q: str = Query(default="", max_length=200),
    current_user: User = Depends(get_current_user),
    service: SearchService = Depends(get_search_service),
) -> GlobalSearchResponse:
    """Search across user's Tasks, Projects, Notes, Documents, Conversations, and Workflows."""
    return await service.search(user_id=current_user.id, query=q)
