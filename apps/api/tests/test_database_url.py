"""Tests for asyncpg URL normalization supporting local Postgres, Neon, and Supabase."""

from nexus_api.core.database import normalize_asyncpg_url


def test_normalize_neon_and_local_urls() -> None:
    neon_url = (
        "postgresql://user:secret@ep-demo-123.us-east-2.aws.neon.tech/neondb"
        "?sslmode=require&channel_binding=require"
    )
    clean_url, connect_args = normalize_asyncpg_url(neon_url)
    assert clean_url == (
        "postgresql+asyncpg://user:secret@ep-demo-123.us-east-2.aws.neon.tech/neondb"
    )
    assert connect_args == {"ssl": "require"}

    local_url = "postgresql+asyncpg://nexus:pass@localhost:5432/nexus_os"
    clean_local, local_args = normalize_asyncpg_url(local_url)
    assert clean_local == local_url
    assert local_args == {}
