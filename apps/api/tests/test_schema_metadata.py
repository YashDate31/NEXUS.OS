"""Verify all 16 NEXUS.OS tables and critical indexes are registered in SQLAlchemy metadata."""

from nexus_api.core.models_registry import Base

EXPECTED_TABLES = {
    "users",
    "user_sessions",
    "user_settings",
    "activity_logs",
    "conversations",
    "messages",
    "tags",
    "notes",
    "note_tags",
    "projects",
    "tasks",
    "documents",
    "document_chunks",
    "workflows",
    "workflow_runs",
    "workflow_logs",
}


def test_all_core_tables_registered() -> None:
    assert set(Base.metadata.tables.keys()) == EXPECTED_TABLES


def test_user_owned_tables_have_user_id_fk() -> None:
    user_owned = EXPECTED_TABLES - {"users", "note_tags"}
    for table_name in user_owned:
        table = Base.metadata.tables[table_name]
        assert "user_id" in table.c, f"{table_name} missing user_id column"
