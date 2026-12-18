"""OpenAI-compatible HTTP streaming and embedding adapter (OpenAI, Ollama, vLLM, Groq)."""

import json
from collections.abc import AsyncIterator
from typing import Any

import httpx

from nexus_api.ai.providers.base import (
    ChatMessageInput,
    EmbeddingProvider,
    LLMProvider,
    ProviderStreamChunk,
)
from nexus_api.core.exceptions import NexusError


class OpenAICompatibleProvider(LLMProvider, EmbeddingProvider):
    """Calls OpenAI-compatible `/chat/completions` (SSE) and `/embeddings` endpoints."""

    dimension = 1536

    def __init__(self, provider_id: str, base_url: str, require_key: bool = True) -> None:
        self.provider_id = provider_id
        self._base_url = base_url.rstrip("/")
        self._require_key = require_key

    async def stream_chat(
        self,
        *,
        messages: list[ChatMessageInput],
        model: str,
        api_key: str | None = None,
        tools: list[dict[str, Any]] | None = None,
        temperature: float = 0.4,
    ) -> AsyncIterator[ProviderStreamChunk]:
        if self._require_key and not api_key:
            raise NexusError(
                message=(
                    f"No API key configured for provider '{self.provider_id}'. Add one in Settings."
                ),
                code="AI_KEY_MISSING",
                status_code=400,
            )

        headers = {"Content-Type": "application/json"}
        if api_key:
            headers["Authorization"] = f"Bearer {api_key}"

        payload: dict[str, Any] = {
            "model": model,
            "messages": [{"role": m.role, "content": m.content} for m in messages],
            "temperature": temperature,
            "stream": True,
        }
        if tools:
            payload["tools"] = tools

        try:
            async with (
                httpx.AsyncClient(timeout=60.0) as client,
                client.stream(
                    "POST",
                    f"{self._base_url}/chat/completions",
                    headers=headers,
                    json=payload,
                ) as response,
            ):
                if response.status_code == 429:
                    raise NexusError(
                        message=f"Provider '{self.provider_id}' rate limit reached.",
                        code="AI_RATE_LIMITED",
                        status_code=429,
                    )
                if response.status_code >= 400:
                    raise NexusError(
                        message=(
                            f"Provider '{self.provider_id}' returned HTTP {response.status_code}."
                        ),
                        code="AI_PROVIDER_ERROR",
                        status_code=502,
                    )

                async for line in response.aiter_lines():
                    if not line.startswith("data: "):
                        continue
                    raw = line[6:].strip()
                    if raw == "[DONE]":
                        yield ProviderStreamChunk(is_final=True)
                        break
                    chunk = json.loads(raw)
                    delta = chunk.get("choices", [{}])[0].get("delta", {})
                    content = delta.get("content")
                    if content:
                        yield ProviderStreamChunk(text_delta=str(content))
        except httpx.RequestError as exc:
            raise NexusError(
                message=f"Unable to reach '{self.provider_id}' endpoint.",
                code="AI_NETWORK_ERROR",
                status_code=503,
            ) from exc

    async def embed_texts(
        self,
        *,
        texts: list[str],
        model: str,
        api_key: str | None = None,
    ) -> list[list[float]]:
        if self._require_key and not api_key:
            raise NexusError(
                message=f"No API key configured for embedding provider '{self.provider_id}'.",
                code="AI_KEY_MISSING",
                status_code=400,
            )

        headers = {"Content-Type": "application/json"}
        if api_key:
            headers["Authorization"] = f"Bearer {api_key}"

        try:
            async with httpx.AsyncClient(timeout=30.0) as client:
                response = await client.post(
                    f"{self._base_url}/embeddings",
                    headers=headers,
                    json={"model": model, "input": texts},
                )
        except httpx.RequestError as exc:
            raise NexusError(
                message=f"Embedding request to '{self.provider_id}' failed.",
                code="AI_NETWORK_ERROR",
                status_code=503,
            ) from exc

        if response.status_code >= 400:
            raise NexusError(
                message=f"Embedding provider returned HTTP {response.status_code}.",
                code="AI_PROVIDER_ERROR",
                status_code=502,
            )
        data = response.json()
        return [item["embedding"] for item in data.get("data", [])]
