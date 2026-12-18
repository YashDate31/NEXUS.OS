"""Deterministic offline/CI provider for NEXUS.OS AI chat and embeddings."""

import hashlib
import math
from collections.abc import AsyncIterator
from typing import Any

from nexus_api.ai.providers.base import (
    ChatMessageInput,
    EmbeddingProvider,
    LLMProvider,
    ProviderStreamChunk,
)


class MockLLMProvider(LLMProvider):
    """Deterministic streaming provider for offline development and automated tests."""

    provider_id = "mock"

    async def stream_chat(
        self,
        *,
        messages: list[ChatMessageInput],
        model: str,
        api_key: str | None = None,
        tools: list[dict[str, Any]] | None = None,
        temperature: float = 0.4,
    ) -> AsyncIterator[ProviderStreamChunk]:
        last_user = next(
            (m.content for m in reversed(messages) if m.role == "user"),
            "",
        ).strip()
        lower = last_user.lower()

        if tools and ("create task" in lower or "add task" in lower):
            yield ProviderStreamChunk(
                tool_call_request={
                    "id": "call_mock_create_task",
                    "name": "create_task",
                    "arguments": {
                        "title": last_user.replace("create task", "")
                        .replace("add task", "")
                        .strip()
                        or "Follow up from NEXUS AI",
                        "priority": "medium",
                    },
                },
                is_final=True,
                usage={"prompt_tokens": 24, "completion_tokens": 12},
            )
            return

        if tools and ("save note" in lower or "remember this" in lower):
            yield ProviderStreamChunk(
                tool_call_request={
                    "id": "call_mock_save_note",
                    "name": "save_note",
                    "arguments": {
                        "title": "AI Captured Note",
                        "content": last_user,
                        "category": "ai",
                    },
                },
                is_final=True,
                usage={"prompt_tokens": 24, "completion_tokens": 12},
            )
            return

        reply = (
            f'[NEXUS AI • {model}] Analyzed your prompt: "{last_user or "hello"}".\n\n'
            "```python\n"
            "status = 'operational'\n"
            "```\n"
            "Configure an OpenAI, Anthropic, Gemini, or Ollama provider in Settings "
            "to switch from the deterministic Mock runtime."
        )
        words = reply.split(" ")
        for idx, word in enumerate(words):
            suffix = " " if idx < len(words) - 1 else ""
            yield ProviderStreamChunk(text_delta=word + suffix)

        yield ProviderStreamChunk(
            is_final=True,
            usage={"prompt_tokens": max(1, len(last_user) // 4), "completion_tokens": len(words)},
        )


class MockEmbeddingProvider(EmbeddingProvider):
    """Deterministic unit-normalized 1536-dim hash-projection embedding provider."""

    provider_id = "mock"
    dimension = 1536

    async def embed_texts(
        self,
        *,
        texts: list[str],
        model: str,
        api_key: str | None = None,
    ) -> list[list[float]]:
        vectors: list[list[float]] = []
        for text in texts:
            vec = [0.0] * self.dimension
            tokens = [tok.strip(".,!?:;\"'()[]{}").lower() for tok in text.split() if tok.strip()]
            if not tokens:
                vec[0] = 1.0
                vectors.append(vec)
                continue
            for tok in tokens:
                digest = hashlib.sha256(tok.encode("utf-8")).digest()
                idx = int.from_bytes(digest[:4], "big") % self.dimension
                sign = 1.0 if digest[4] % 2 == 0 else -1.0
                vec[idx] += sign
            norm = math.sqrt(sum(v * v for v in vec)) or 1.0
            vectors.append([v / norm for v in vec])
        return vectors
