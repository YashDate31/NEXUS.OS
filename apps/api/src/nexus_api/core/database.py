"""Async SQLAlchemy engine, URL normalization (Neon/Supabase/local), and FastAPI dependency."""

from collections.abc import AsyncIterator
from typing import Any
from urllib.parse import parse_qsl, urlencode, urlsplit, urlunsplit

from sqlalchemy.ext.asyncio import (
    AsyncEngine,
    AsyncSession,
    async_sessionmaker,
    create_async_engine,
)

from nexus_api.core.config import get_settings

_engine: AsyncEngine | None = None
_session_factory: async_sessionmaker[AsyncSession] | None = None


def normalize_asyncpg_url(raw_url: str) -> tuple[str, dict[str, Any]]:
    """Normalize Postgres DSNs (including Neon/Supabase) for SQLAlchemy + asyncpg.

    Converts `postgres://` or `postgresql://` to `postgresql+asyncpg://`, strips
    libpq-only query params (`sslmode`, `channel_binding`) that asyncpg rejects, and
    returns `connect_args={"ssl": "require"}` when TLS is requested.
    """
    url = raw_url.strip()
    if url.startswith("postgres://"):
        url = "postgresql+asyncpg://" + url[len("postgres://") :]
    elif url.startswith("postgresql://"):
        url = "postgresql+asyncpg://" + url[len("postgresql://") :]

    parsed = urlsplit(url)
    params = dict(parse_qsl(parsed.query, keep_blank_values=True))
    sslmode = params.pop("sslmode", "").lower()
    params.pop("channel_binding", None)
    ssl_param = params.pop("ssl", "").lower()

    connect_args: dict[str, Any] = {}
    if sslmode in {"require", "verify-ca", "verify-full"} or ssl_param in {"true", "require", "1"}:
        connect_args["ssl"] = "require"

    clean_query = urlencode(params)
    clean_url = urlunsplit(
        (parsed.scheme, parsed.netloc, parsed.path, clean_query, parsed.fragment)
    )
    return clean_url, connect_args


def get_engine() -> AsyncEngine:
    """Lazily create and return the shared async SQLAlchemy engine."""
    global _engine
    if _engine is None:
        settings = get_settings()
        clean_url, connect_args = normalize_asyncpg_url(settings.database_url)
        _engine = create_async_engine(
            clean_url,
            echo=False,
            pool_pre_ping=True,
            connect_args=connect_args,
        )
    return _engine


def get_session_factory() -> async_sessionmaker[AsyncSession]:
    """Return the async session maker bound to the shared engine."""
    global _session_factory
    if _session_factory is None:
        _session_factory = async_sessionmaker(
            bind=get_engine(),
            class_=AsyncSession,
            expire_on_commit=False,
            autoflush=False,
        )
    return _session_factory


async def get_db_session() -> AsyncIterator[AsyncSession]:
    """FastAPI dependency yielding a transactional async DB session."""
    factory = get_session_factory()
    async with factory() as session:
        try:
            yield session
            await session.commit()
        except Exception:
            await session.rollback()
            raise
