"""Pydantic schemas for NEXUS AI conversations, streaming messages, and tool approvals."""

from datetime import datetime
from typing import Any
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field


class ConversationCreate(BaseModel):
    """Create AI conversation thread."""

    title: str = Field(default="New Conversation", min_length=1, max_length=240)
    provider: str = Field(default="mock", min_length=1, max_length=64)
    model: str = Field(default="nexus-mock-v1", min_length=1, max_length=128)
    system_prompt: str | None = Field(default=None, max_length=4000)


class ConversationUpdate(BaseModel):
    """Update conversation metadata or model provider."""

    title: str | None = Field(default=None, min_length=1, max_length=240)
    provider: str | None = Field(default=None, min_length=1, max_length=64)
    model: str | None = Field(default=None, min_length=1, max_length=128)
    is_pinned: bool | None = None
    is_archived: bool | None = None


class MessageRead(BaseModel):
    """Serialized conversation message."""

    model_config = ConfigDict(from_attributes=True)

    id: UUID
    conversation_id: UUID
    role: str
    content: str
    tool_calls: list[dict[str, Any]]
    citations: list[dict[str, Any]]
    token_usage: dict[str, Any]
    created_at: datetime


class ConversationRead(BaseModel):
    """Serialized conversation metadata."""

    model_config = ConfigDict(from_attributes=True)

    id: UUID
    title: str
    provider: str
    model: str
    system_prompt: str | None
    is_pinned: bool
    is_archived: bool
    created_at: datetime
    updated_at: datetime


class ChatSendRequest(BaseModel):
    """Prompt payload sent to stream a new assistant reply."""

    content: str = Field(min_length=1, max_length=32000)
    use_rag: bool = True
    enable_tools: bool = True


class ToolConfirmResponse(BaseModel):
    """Result of confirming or rejecting a pending AI write tool call."""

    call_id: str
    status: str
    result: dict[str, Any]
