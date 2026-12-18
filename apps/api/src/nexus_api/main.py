"""FastAPI application factory and versioned API router mounting."""

from collections.abc import AsyncIterator
from contextlib import asynccontextmanager
from uuid import uuid4

from fastapi import FastAPI, Request, Response
from fastapi.middleware.cors import CORSMiddleware

from nexus_api import __version__
from nexus_api.core.config import get_settings
from nexus_api.core.exceptions import register_exception_handlers
from nexus_api.core.health import router as health_router
from nexus_api.core.logging import configure_logging
from nexus_api.modules.ai_chat.router import router as ai_chat_router
from nexus_api.modules.auth.router import router as auth_router
from nexus_api.modules.automation.router import router as automation_router
from nexus_api.modules.dashboard.router import router as dashboard_router
from nexus_api.modules.memory.router import router as memory_router
from nexus_api.modules.search.router import router as search_router
from nexus_api.modules.tasks.router import router as tasks_router
from nexus_api.modules.users.router import router as users_router
from nexus_api.modules.vault.router import router as vault_router


@asynccontextmanager
async def lifespan(app: FastAPI) -> AsyncIterator[None]:
    """Manage application startup and shutdown lifecycle."""
    settings = get_settings()
    configure_logging(debug=settings.app_debug)
    yield


def create_app() -> FastAPI:
    """Construct and configure the FastAPI application instance."""
    settings = get_settings()

    app = FastAPI(
        title=settings.app_name,
        version=__version__,
        docs_url="/docs" if settings.app_debug else None,
        redoc_url="/redoc" if settings.app_debug else None,
        lifespan=lifespan,
    )

    app.add_middleware(
        CORSMiddleware,
        allow_origins=settings.cors_origins,
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )

    @app.middleware("http")
    async def attach_request_id(request: Request, call_next: object) -> Response:
        request_id = request.headers.get("X-Request-ID") or str(uuid4())
        request.state.request_id = request_id
        response: Response = await call_next(request)  # type: ignore[operator]
        response.headers["X-Request-ID"] = request_id
        return response

    register_exception_handlers(app)
    app.include_router(health_router, prefix=settings.api_v1_prefix)
    app.include_router(ai_chat_router, prefix=settings.api_v1_prefix)
    app.include_router(auth_router, prefix=settings.api_v1_prefix)
    app.include_router(automation_router, prefix=settings.api_v1_prefix)
    app.include_router(dashboard_router, prefix=settings.api_v1_prefix)
    app.include_router(memory_router, prefix=settings.api_v1_prefix)
    app.include_router(search_router, prefix=settings.api_v1_prefix)
    app.include_router(tasks_router, prefix=settings.api_v1_prefix)
    app.include_router(users_router, prefix=settings.api_v1_prefix)
    app.include_router(vault_router, prefix=settings.api_v1_prefix)

    return app


app = create_app()
