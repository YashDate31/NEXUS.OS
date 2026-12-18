"""Token-budgeted conversation window and context builder."""

from nexus_api.ai.prompt_manager import PromptManager, RetrievedContextSnippet
from nexus_api.ai.providers.base import ChatMessageInput


class ContextManager:
    """Assembles bounded message history + system prompt + RAG snippets."""

    def __init__(self, max_history_messages: int = 20) -> None:
        self._max_history = max_history_messages

    def assemble_messages(
        self,
        *,
        history: list[ChatMessageInput],
        user_system_prompt: str | None = None,
        rag_snippets: list[RetrievedContextSnippet] | None = None,
    ) -> list[ChatMessageInput]:
        system_content = PromptManager.build_system_prompt(
            user_system_prompt=user_system_prompt,
            rag_snippets=rag_snippets,
        )
        bounded_history = history[-self._max_history :]
        return [ChatMessageInput(role="system", content=system_content), *bounded_history]
