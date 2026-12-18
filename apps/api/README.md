# NEXUS.OS API (`nexus-api`)

Backend service for NEXUS.OS powered by FastAPI, SQLAlchemy 2.0, Alembic, PostgreSQL + `pgvector`, Redis, and ARQ.

## Local Commands

```bash
uv sync
uv run uvicorn nexus_api.main:app --reload --port 8000
uv run ruff check .
uv run mypy src
uv run pytest
```
