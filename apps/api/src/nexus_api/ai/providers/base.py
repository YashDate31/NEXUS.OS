"""Abstract provider contracts for LLMs and Embeddings."""

from abc import ABC, abstractmethod
from collections.abc import AsyncIterator
from dataclasses import dataclass, field
from typing import Any


@dataclass(frozen=True)
class ChatMessageInput:
    """Normalized chat message passed to an LLMProvider."""

    role: str
    content: str


@dataclass(frozen=True)
class ProviderStreamChunk:
    """Normalized streaming delta emitted by an LLMProvider."""

    text_delta: str = ""
    tool_call_request: dict[str, Any] | None = None
    usage: dict[str, int] = field(default_factory=dict)
    is_final: bool = False


class LLMProvider(ABC):
    """Provider-independent interface for text generation and streaming."""

    provider_id: str

    @abstractmethod
    async def stream_chat(
        self,
        *,
        messages: list[ChatMessageInput],
        model: str,
        api_key: str | None = None,
        tools: list[dict[str, Any]] | None = None,
        temperature: float = 0.4,
    ) -> AsyncIterator[ProviderStreamChunk]:
        """Stream response deltas and optional tool call proposals."""
        raise NotImplementedError
        yield ProviderStreamChunk()


class EmbeddingProvider(ABC):
    """Provider-independent interface for dense text vector embeddings."""

    provider_id: str
    dimension: int

    @abstractmethod
    async def embed_texts(
        self,
        *,
        texts: list[str],
        model: str,
        api_key: str | None = None,
    ) -> list[list[float]]:
        """Generate normalized embedding vectors for input texts."""
        raise NotImplementedError
