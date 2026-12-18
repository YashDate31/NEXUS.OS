"""SQLAlchemy async repository for AI Conversations and Messages."""

from datetime import UTC, datetime
from typing import Any
from uuid import UUID

from sqlalchemy import desc, select
from sqlalchemy.ext.asyncio import AsyncSession

from nexus_api.modules.ai_chat.models import Conversation, Message


class AIChatRepository:
    """Data-access layer for user-owned conversations and messages."""

    def __init__(self, session: AsyncSession) -> None:
        self._session = session

    async def list_conversations(self, *, user_id: UUID) -> list[Conversation]:
        stmt = (
            select(Conversation)
            .where(Conversation.user_id == user_id, Conversation.is_archived.is_(False))
            .order_by(desc(Conversation.is_pinned), desc(Conversation.updated_at))
        )
        return list((await self._session.execute(stmt)).scalars().all())

    async def get_conversation(
        self, *, user_id: UUID, conversation_id: UUID
    ) -> Conversation | None:
        stmt = select(Conversation).where(
            Conversation.id == conversation_id, Conversation.user_id == user_id
        )
        return (await self._session.execute(stmt)).scalar_one_or_none()

    async def create_conversation(
        self,
        *,
        user_id: UUID,
        title: str,
        provider: str,
        model: str,
        system_prompt: str | None,
    ) -> Conversation:
        conv = Conversation(
            user_id=user_id,
            title=title.strip(),
            provider=provider.strip().lower(),
            model=model.strip(),
            system_prompt=system_prompt,
        )
        self._session.add(conv)
        await self._session.flush()
        return conv

    async def update_conversation(
        self,
        *,
        conv: Conversation,
        title: str | None = None,
        provider: str | None = None,
        model: str | None = None,
        is_pinned: bool | None = None,
        is_archived: bool | None = None,
    ) -> Conversation:
        if title is not None:
            conv.title = title.strip()
        if provider is not None:
            conv.provider = provider.strip().lower()
        if model is not None:
            conv.model = model.strip()
        if is_pinned is not None:
            conv.is_pinned = is_pinned
        if is_archived is not None:
            conv.is_archived = is_archived
        conv.updated_at = datetime.now(UTC)
        await self._session.flush()
        return conv

    async def delete_conversation(self, *, conv: Conversation) -> None:
        await self._session.delete(conv)
        await self._session.flush()

    async def list_messages(self, *, user_id: UUID, conversation_id: UUID) -> list[Message]:
        stmt = (
            select(Message)
            .where(
                Message.conversation_id == conversation_id,
                Message.user_id == user_id,
            )
            .order_by(Message.created_at.asc())
        )
        return list((await self._session.execute(stmt)).scalars().all())

    async def create_message(
        self,
        *,
        conversation: Conversation,
        user_id: UUID,
        role: str,
        content: str,
        tool_calls: list[dict[str, Any]] | None = None,
        citations: list[dict[str, Any]] | None = None,
        token_usage: dict[str, Any] | None = None,
    ) -> Message:
        msg = Message(
            conversation_id=conversation.id,
            user_id=user_id,
            role=role,
            content=content,
            tool_calls=tool_calls or [],
            citations=citations or [],
            token_usage=token_usage or {},
        )
        self._session.add(msg)
        conversation.updated_at = datetime.now(UTC)
        await self._session.flush()
        return msg

    async def update_message_tool_calls(
        self, *, message: Message, tool_calls: list[dict[str, Any]]
    ) -> Message:
        message.tool_calls = tool_calls
        await self._session.flush()
        return message
