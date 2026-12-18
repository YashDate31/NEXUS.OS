"""Pydantic schemas for audit and activity log entries."""

from datetime import datetime
from typing import Any
from uuid import UUID

from pydantic import BaseModel, ConfigDict


class ActivityLogRead(BaseModel):
    """Serialized user activity log entry."""

    model_config = ConfigDict(from_attributes=True)

    id: UUID
    action: str
    resource_type: str
    resource_id: str | None
    summary: str
    metadata_json: dict[str, Any]
    ip_address: str | None
    created_at: datetime
