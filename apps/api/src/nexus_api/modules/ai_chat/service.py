"""AI Chat orchestration service: SSE streaming, RAG hooks, and confirmation-gated tools."""

import json
from collections.abc import AsyncIterator
from typing import Any, Protocol
from uuid import UUID

from nexus_api.ai.context_manager import ContextManager
from nexus_api.ai.prompt_manager import RetrievedContextSnippet
from nexus_api.ai.providers.base import ChatMessageInput
from nexus_api.ai.providers.registry import provider_registry
from nexus_api.ai.tools.registry import tool_registry
from nexus_api.core.config import get_settings
from nexus_api.core.encryption import decrypt_secret
from nexus_api.core.exceptions import NexusError
from nexus_api.modules.ai_chat.models import Conversation, Message
from nexus_api.modules.ai_chat.schemas import (
    ConversationCreate,
    ConversationUpdate,
    ToolConfirmResponse,
)
from nexus_api.modules.audit.service import AuditService
from nexus_api.modules.memory.schemas import NoteCreate
from nexus_api.modules.memory.service import MemoryService
from nexus_api.modules.tasks.schemas import TaskCreate
from nexus_api.modules.tasks.service import TasksService
from nexus_api.modules.users.service import UsersRepoProtocol


class AIChatRepoProtocol(Protocol):
    """Contract for AIChatRepository."""

    async def list_conversations(self, *, user_id: UUID) -> list[Conversation]: ...

    async def get_conversation(
        self, *, user_id: UUID, conversation_id: UUID
    ) -> Conversation | None: ...

    async def create_conversation(
        self,
        *,
        user_id: UUID,
        title: str,
        provider: str,
        model: str,
        system_prompt: str | None,
    ) -> Conversation: ...

    async def update_conversation(
        self,
        *,
        conv: Conversation,
        title: str | None = None,
        provider: str | None = None,
        model: str | None = None,
        is_pinned: bool | None = None,
        is_archived: bool | None = None,
    ) -> Conversation: ...

    async def delete_conversation(self, *, conv: Conversation) -> None: ...

    async def list_messages(self, *, user_id: UUID, conversation_id: UUID) -> list[Message]: ...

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
    ) -> Message: ...

    async def update_message_tool_calls(
        self, *, message: Message, tool_calls: list[dict[str, Any]]
    ) -> Message: ...


class RagRetrieverProtocol(Protocol):
    """Optional RAG retrieval callback injected by M6/M7."""

    async def retrieve_for_user(
        self, *, user_id: UUID, query: str, limit: int = 4
    ) -> list[RetrievedContextSnippet]: ...


def _sse_event(event: str, data: dict[str, Any]) -> str:
    return f"event: {event}\ndata: {json.dumps(data)}\n\n"


class AIChatService:
    """Manages conversations, streaming responses, and confirmation-gated AI tools."""

    def __init__(
        self,
        repo: AIChatRepoProtocol,
        users_repo: UsersRepoProtocol,
        audit: AuditService,
        tasks_service: TasksService,
        memory_service: MemoryService,
        rag_retriever: RagRetrieverProtocol | None = None,
    ) -> None:
        self._repo = repo
        self._users_repo = users_repo
        self._audit = audit
        self._tasks = tasks_service
        self._memory = memory_service
        self._rag = rag_retriever
        self._context_manager = ContextManager()

    async def list_conversations(self, *, user_id: UUID) -> list[Conversation]:
        return await self._repo.list_conversations(user_id=user_id)

    async def get_conversation(self, *, user_id: UUID, conversation_id: UUID) -> Conversation:
        conv = await self._repo.get_conversation(user_id=user_id, conversation_id=conversation_id)
        if conv is None:
            raise NexusError("Conversation not found.", "CONVERSATION_NOT_FOUND", 404)
        return conv

    async def create_conversation(
        self, *, user_id: UUID, payload: ConversationCreate
    ) -> Conversation:
        provider_registry.get_llm(payload.provider)
        conv = await self._repo.create_conversation(
            user_id=user_id,
            title=payload.title,
            provider=payload.provider,
            model=payload.model,
            system_prompt=payload.system_prompt,
        )
        await self._audit.record(
            user_id=user_id,
            action="ai.conversation.create",
            resource_type="conversation",
            resource_id=str(conv.id),
            summary=f"Created AI conversation '{conv.title}'",
        )
        return conv

    async def update_conversation(
        self, *, user_id: UUID, conversation_id: UUID, payload: ConversationUpdate
    ) -> Conversation:
        conv = await self.get_conversation(user_id=user_id, conversation_id=conversation_id)
        if payload.provider is not None:
            provider_registry.get_llm(payload.provider)
        return await self._repo.update_conversation(
            conv=conv,
            title=payload.title,
            provider=payload.provider,
            model=payload.model,
            is_pinned=payload.is_pinned,
            is_archived=payload.is_archived,
        )

    async def delete_conversation(self, *, user_id: UUID, conversation_id: UUID) -> None:
        conv = await self.get_conversation(user_id=user_id, conversation_id=conversation_id)
        await self._repo.delete_conversation(conv=conv)

    async def list_messages(self, *, user_id: UUID, conversation_id: UUID) -> list[Message]:
        await self.get_conversation(user_id=user_id, conversation_id=conversation_id)
        return await self._repo.list_messages(user_id=user_id, conversation_id=conversation_id)

    async def stream_reply(
        self,
        *,
        user_id: UUID,
        conversation_id: UUID,
        user_content: str | None,
        use_rag: bool = True,
        enable_tools: bool = True,
    ) -> AsyncIterator[str]:
        """Persist user message (if provided) and stream assistant SSE events."""
        conv = await self.get_conversation(user_id=user_id, conversation_id=conversation_id)

        if user_content is not None:
            await self._repo.create_message(
                conversation=conv,
                user_id=user_id,
                role="user",
                content=user_content.strip(),
            )
            if conv.title == "New Conversation":
                short_title = user_content.strip()[:60]
                await self._repo.update_conversation(conv=conv, title=short_title)

        history_rows = await self._repo.list_messages(user_id=user_id, conversation_id=conv.id)
        latest_user_prompt = next(
            (m.content for m in reversed(history_rows) if m.role == "user"),
            "",
        )

        snippets: list[RetrievedContextSnippet] = []
        if use_rag and self._rag is not None and latest_user_prompt:
            snippets = await self._rag.retrieve_for_user(
                user_id=user_id, query=latest_user_prompt, limit=4
            )
            if snippets:
                yield _sse_event(
                    "citation",
                    {
                        "citations": [
                            {
                                "source_type": s.source_type,
                                "source_id": s.source_id,
                                "title": s.title,
                                "excerpt": s.excerpt,
                                "score": s.score,
                            }
                            for s in snippets
                        ]
                    },
                )

        user_settings = await self._users_repo.get_settings_for_user(user_id)
        api_key = self._resolve_api_key(
            provider_id=conv.provider,
            encrypted_keys=user_settings.encrypted_api_keys,
        )

        assembled = self._context_manager.assemble_messages(
            history=[ChatMessageInput(role=m.role, content=m.content) for m in history_rows],
            user_system_prompt=conv.system_prompt or user_settings.system_prompt,
            rag_snippets=snippets,
        )

        provider = provider_registry.get_llm(conv.provider)
        tools = tool_registry.to_openai_tools() if enable_tools else None

        collected_text: list[str] = []
        collected_tools: list[dict[str, Any]] = []
        usage: dict[str, int] = {}

        try:
            async for chunk in provider.stream_chat(
                messages=assembled,
                model=conv.model,
                api_key=api_key,
                tools=tools,
            ):
                if chunk.text_delta:
                    collected_text.append(chunk.text_delta)
                    yield _sse_event("token", {"delta": chunk.text_delta})
                if chunk.tool_call_request:
                    tool_entry = self._build_tool_record(chunk.tool_call_request)
                    if tool_entry["requires_confirmation"]:
                        collected_tools.append(tool_entry)
                        yield _sse_event("tool_confirmation_required", tool_entry)
                    else:
                        exec_result = await self._execute_read_tool(
                            user_id=user_id,
                            name=tool_entry["name"],
                            arguments=tool_entry["arguments"],
                        )
                        tool_entry["status"] = "executed"
                        tool_entry["result"] = exec_result
                        collected_tools.append(tool_entry)
                if chunk.usage:
                    usage = chunk.usage
        except NexusError as exc:
            yield _sse_event(
                "error",
                {"code": exc.code, "message": exc.message, "status_code": exc.status_code},
            )
            return

        assistant_text = "".join(collected_text)
        if not assistant_text and collected_tools:
            assistant_text = (
                "Proposed action requires your confirmation before modifying your workspace."
                if any(t["status"] == "pending_confirmation" for t in collected_tools)
                else "Executed read tool lookup."
            )

        citations_json = [
            {
                "source_type": s.source_type,
                "source_id": s.source_id,
                "title": s.title,
                "excerpt": s.excerpt,
                "score": s.score,
            }
            for s in snippets
        ]
        msg = await self._repo.create_message(
            conversation=conv,
            user_id=user_id,
            role="assistant",
            content=assistant_text,
            tool_calls=collected_tools,
            citations=citations_json,
            token_usage=usage,
        )
        yield _sse_event(
            "done",
            {
                "message_id": str(msg.id),
                "content": msg.content,
                "tool_calls": msg.tool_calls,
                "citations": msg.citations,
            },
        )

    async def handle_tool_confirmation(
        self,
        *,
        user_id: UUID,
        conversation_id: UUID,
        call_id: str,
        approve: bool,
    ) -> ToolConfirmResponse:
        await self.get_conversation(user_id=user_id, conversation_id=conversation_id)
        messages = await self._repo.list_messages(user_id=user_id, conversation_id=conversation_id)

        target_msg: Message | None = None
        target_call: dict[str, Any] | None = None
        for msg in messages:
            for tc in msg.tool_calls:
                if tc.get("id") == call_id:
                    target_msg = msg
                    target_call = tc
                    break
            if target_call is not None:
                break

        if target_msg is None or target_call is None:
            raise NexusError("Tool call not found.", "TOOL_CALL_NOT_FOUND", 404)
        if target_call.get("status") != "pending_confirmation":
            raise NexusError(
                "Tool call has already been resolved.",
                "TOOL_ALREADY_RESOLVED",
                400,
            )

        updated_calls = [dict(c) for c in target_msg.tool_calls]
        resolved_entry = next(c for c in updated_calls if c.get("id") == call_id)

        if not approve:
            resolved_entry["status"] = "rejected"
            resolved_entry["result"] = {"cancelled": True}
            await self._repo.update_message_tool_calls(message=target_msg, tool_calls=updated_calls)
            return ToolConfirmResponse(
                call_id=call_id, status="rejected", result={"cancelled": True}
            )

        result = await self._execute_write_tool(
            user_id=user_id,
            name=str(resolved_entry["name"]),
            arguments=dict(resolved_entry.get("arguments", {})),
        )
        resolved_entry["status"] = "executed"
        resolved_entry["result"] = result
        await self._repo.update_message_tool_calls(message=target_msg, tool_calls=updated_calls)
        await self._audit.record(
            user_id=user_id,
            action="ai.tool.confirmed",
            resource_type="conversation",
            resource_id=str(conversation_id),
            summary=f"Approved AI tool '{resolved_entry['name']}'",
        )
        return ToolConfirmResponse(call_id=call_id, status="executed", result=result)

    def _build_tool_record(self, raw_call: dict[str, Any]) -> dict[str, Any]:
        name = str(raw_call.get("name", ""))
        tool_def = tool_registry.get(name)
        requires_conf = tool_def.requires_confirmation if tool_def else True
        return {
            "id": str(raw_call.get("id", "")),
            "name": name,
            "arguments": raw_call.get("arguments", {}),
            "requires_confirmation": requires_conf,
            "status": "pending_confirmation" if requires_conf else "pending",
            "result": {},
        }

    async def _execute_read_tool(
        self, *, user_id: UUID, name: str, arguments: dict[str, Any]
    ) -> dict[str, Any]:
        if name == "list_pending_tasks":
            tasks = await self._tasks.list_tasks(user_id=user_id)
            pending = [t.title for t in tasks if t.status != "done"]
            return {"pending_tasks": pending[:10]}
        if name == "search_notes":
            notes = await self._memory.list_notes(
                user_id=user_id, query=str(arguments.get("query", ""))
            )
            return {"notes": [n.title for n in notes[:10]]}
        return {}

    async def _execute_write_tool(
        self, *, user_id: UUID, name: str, arguments: dict[str, Any]
    ) -> dict[str, Any]:
        if name == "create_task":
            task = await self._tasks.create_task(
                user_id=user_id,
                payload=TaskCreate(
                    title=str(arguments.get("title", "AI Task")),
                    priority=arguments.get("priority", "medium"),
                ),
            )
            return {"task_id": str(task.id), "title": task.title}
        if name == "save_note":
            note = await self._memory.create_note(
                user_id=user_id,
                payload=NoteCreate(
                    title=str(arguments.get("title", "AI Note")),
                    content=str(arguments.get("content", "")),
                    category=str(arguments.get("category", "ai")),
                ),
            )
            return {"note_id": str(note.id), "title": note.title}
        raise NexusError(f"Unsupported tool '{name}'.", "UNSUPPORTED_TOOL", 400)

    @staticmethod
    def _resolve_api_key(*, provider_id: str, encrypted_keys: dict[str, str]) -> str | None:
        pid = provider_id.strip().lower()
        cipher = encrypted_keys.get(pid)
        if cipher:
            return decrypt_secret(cipher)
        settings = get_settings()
        env_map = {
            "openai": settings.openai_api_key,
            "anthropic": settings.anthropic_api_key,
            "gemini": settings.gemini_api_key,
        }
        val = env_map.get(pid, "")
        return val or None
