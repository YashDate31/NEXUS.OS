"""Pydantic schemas for Command Center dashboard aggregation."""

from datetime import datetime
from uuid import UUID

from pydantic import BaseModel

from nexus_api.modules.audit.schemas import ActivityLogRead


class DashboardStats(BaseModel):
    """Top-level productivity and workspace counters."""

    tasks_total: int
    tasks_pending: int
    tasks_completed_7d: int
    active_projects: int
    notes_count: int
    documents_count: int
    conversations_count: int
    active_workflows: int


class PendingTaskItem(BaseModel):
    """Actionable pending task summary for Command Center."""

    id: UUID
    title: str
    status: str
    priority: str
    due_date: datetime | None
    project_id: UUID | None


class RecentConversationItem(BaseModel):
    """Recent NEXUS AI conversation summary."""

    id: UUID
    title: str
    provider: str
    model: str
    updated_at: datetime


class RecentDocumentItem(BaseModel):
    """Recent Data Vault document summary."""

    id: UUID
    original_filename: str
    mime_type: str
    size_bytes: int
    status: str
    created_at: datetime


class SystemStatusSummary(BaseModel):
    """System status metadata surfaced on Command Center."""

    api_status: str
    ai_provider: str
    ai_model: str


class DashboardSummaryResponse(BaseModel):
    """Complete Command Center payload for the authenticated user."""

    stats: DashboardStats
    pending_tasks: list[PendingTaskItem]
    recent_conversations: list[RecentConversationItem]
    recent_documents: list[RecentDocumentItem]
    recent_activities: list[ActivityLogRead]
    system_status: SystemStatusSummary
