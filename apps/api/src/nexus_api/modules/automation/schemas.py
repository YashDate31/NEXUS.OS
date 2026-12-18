"""Pydantic schemas for Automation Studio workflows, runs, logs, and node catalog."""

from datetime import datetime
from typing import Any, Literal
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field

TriggerType = Literal["manual", "schedule"]


class NodeTypeRead(BaseModel):
    """Serialized node type metadata for the visual editor."""

    node_type: str
    label: str
    category: str
    description: str
    config_schema: dict[str, Any]


class WorkflowCreate(BaseModel):
    """Create workflow payload."""

    name: str = Field(min_length=1, max_length=180)
    description: str | None = Field(default=None, max_length=2000)
    trigger_type: TriggerType = "manual"
    schedule_cron: str | None = Field(default=None, max_length=120)
    is_active: bool = True
    nodes: list[dict[str, Any]] = Field(default_factory=list)
    edges: list[dict[str, Any]] = Field(default_factory=list)


class WorkflowUpdate(BaseModel):
    """Partial update for a workflow."""

    name: str | None = Field(default=None, min_length=1, max_length=180)
    description: str | None = Field(default=None, max_length=2000)
    trigger_type: TriggerType | None = None
    schedule_cron: str | None = Field(default=None, max_length=120)
    is_active: bool | None = None
    nodes: list[dict[str, Any]] | None = None
    edges: list[dict[str, Any]] | None = None


class WorkflowRead(BaseModel):
    """Serialized workflow definition."""

    model_config = ConfigDict(from_attributes=True)

    id: UUID
    name: str
    description: str | None
    trigger_type: str
    schedule_cron: str | None
    is_active: bool
    nodes: list[dict[str, Any]]
    edges: list[dict[str, Any]]
    created_at: datetime
    updated_at: datetime


class WorkflowLogRead(BaseModel):
    """Serialized per-node execution log."""

    model_config = ConfigDict(from_attributes=True)

    id: UUID
    run_id: UUID
    node_id: str
    node_type: str
    status: str
    input_data: dict[str, Any]
    output_data: dict[str, Any]
    error_message: str | None
    duration_ms: int
    created_at: datetime


class WorkflowRunRead(BaseModel):
    """Serialized workflow execution run."""

    model_config = ConfigDict(from_attributes=True)

    id: UUID
    workflow_id: UUID
    status: str
    trigger_source: str
    started_at: datetime | None
    finished_at: datetime | None
    error_message: str | None
    context: dict[str, Any]
    created_at: datetime
    logs: list[WorkflowLogRead] = Field(default_factory=list)


class WorkflowRunTriggerRequest(BaseModel):
    """Optional manual trigger payload."""

    input_payload: dict[str, Any] = Field(default_factory=dict)
