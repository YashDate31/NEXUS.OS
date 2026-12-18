"""Pydantic schemas for Projects and Tasks."""

from datetime import datetime
from typing import Literal
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field

TaskStatus = Literal["backlog", "todo", "in_progress", "review", "done"]
TaskPriority = Literal["low", "medium", "high", "urgent"]
ProjectStatus = Literal["active", "paused", "completed", "archived"]


class ProjectCreate(BaseModel):
    """Create project request."""

    name: str = Field(min_length=1, max_length=160)
    description: str | None = Field(default=None, max_length=2000)
    color: str = Field(default="#A855F7", pattern=r"^#[0-9A-Fa-f]{6}$")


class ProjectUpdate(BaseModel):
    """Partial update for a project."""

    name: str | None = Field(default=None, min_length=1, max_length=160)
    description: str | None = Field(default=None, max_length=2000)
    color: str | None = Field(default=None, pattern=r"^#[0-9A-Fa-f]{6}$")
    status: ProjectStatus | None = None


class ProjectRead(BaseModel):
    """Serialized project with task completion rollup."""

    model_config = ConfigDict(from_attributes=True)

    id: UUID
    name: str
    description: str | None
    color: str
    status: str
    total_tasks: int = 0
    completed_tasks: int = 0
    progress_pct: int = 0
    created_at: datetime
    updated_at: datetime


class TaskCreate(BaseModel):
    """Create task request."""

    title: str = Field(min_length=1, max_length=240)
    description: str | None = Field(default=None, max_length=4000)
    project_id: UUID | None = None
    status: TaskStatus = "todo"
    priority: TaskPriority = "medium"
    due_date: datetime | None = None


class TaskUpdate(BaseModel):
    """Partial update for a task."""

    title: str | None = Field(default=None, min_length=1, max_length=240)
    description: str | None = Field(default=None, max_length=4000)
    project_id: UUID | None = None
    status: TaskStatus | None = None
    priority: TaskPriority | None = None
    due_date: datetime | None = None
    position: int | None = Field(default=None, ge=0)


class TaskRead(BaseModel):
    """Serialized task record."""

    model_config = ConfigDict(from_attributes=True)

    id: UUID
    project_id: UUID | None
    title: str
    description: str | None
    status: str
    priority: str
    due_date: datetime | None
    position: int
    completed_at: datetime | None
    created_at: datetime
    updated_at: datetime
