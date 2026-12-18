"""Anthropic Messages API and Google Gemini REST provider adapters."""

import json
from collections.abc import AsyncIterator
from typing import Any

import httpx

from nexus_api.ai.providers.base import (
    ChatMessageInput,
    LLMProvider,
    ProviderStreamChunk,
)
from nexus_api.core.exceptions import NexusError


class AnthropicProvider(LLMProvider):
    """Anthropic Messages API streaming adapter."""

    provider_id = "anthropic"

    async def stream_chat(
        self,
        *,
        messages: list[ChatMessageInput],
        model: str,
        api_key: str | None = None,
        tools: list[dict[str, Any]] | None = None,
        temperature: float = 0.4,
    ) -> AsyncIterator[ProviderStreamChunk]:
        if not api_key:
            raise NexusError(
                message="No Anthropic API key configured. Add one in Settings.",
                code="AI_KEY_MISSING",
                status_code=400,
            )

        system_msgs = "\n\n".join(m.content for m in messages if m.role == "system")
        convo = [
            {"role": m.role, "content": m.content}
            for m in messages
            if m.role in {"user", "assistant"}
        ]
        payload: dict[str, Any] = {
            "model": model,
            "max_tokens": 2048,
            "temperature": temperature,
            "stream": True,
            "messages": convo,
        }
        if system_msgs:
            payload["system"] = system_msgs

        headers = {
            "x-api-key": api_key,
            "anthropic-version": "2023-06-01",
            "content-type": "application/json",
        }
        try:
            async with (
                httpx.AsyncClient(timeout=60.0) as client,
                client.stream(
                    "POST",
                    "https://api.anthropic.com/v1/messages",
                    headers=headers,
                    json=payload,
                ) as response,
            ):
                if response.status_code >= 400:
                    raise NexusError(
                        message=f"Anthropic returned HTTP {response.status_code}.",
                        code="AI_PROVIDER_ERROR",
                        status_code=502,
                    )
                async for line in response.aiter_lines():
                    if not line.startswith("data: "):
                        continue
                    event = json.loads(line[6:])
                    if event.get("type") == "content_block_delta":
                        text = event.get("delta", {}).get("text", "")
                        if text:
                            yield ProviderStreamChunk(text_delta=str(text))
                    elif event.get("type") == "message_stop":
                        yield ProviderStreamChunk(is_final=True)
        except httpx.RequestError as exc:
            raise NexusError(
                message="Unable to reach Anthropic API.",
                code="AI_NETWORK_ERROR",
                status_code=503,
            ) from exc


class GeminiProvider(LLMProvider):
    """Google Gemini API generateContent adapter."""

    provider_id = "gemini"

    async def stream_chat(
        self,
        *,
        messages: list[ChatMessageInput],
        model: str,
        api_key: str | None = None,
        tools: list[dict[str, Any]] | None = None,
        temperature: float = 0.4,
    ) -> AsyncIterator[ProviderStreamChunk]:
        if not api_key:
            raise NexusError(
                message="No Gemini API key configured. Add one in Settings.",
                code="AI_KEY_MISSING",
                status_code=400,
            )

        contents = [
            {
                "role": "model" if m.role == "assistant" else "user",
                "parts": [{"text": m.content}],
            }
            for m in messages
            if m.role != "system"
        ]
        system_msgs = "\n\n".join(m.content for m in messages if m.role == "system")
        payload: dict[str, Any] = {
            "contents": contents,
            "generationConfig": {"temperature": temperature},
        }
        if system_msgs:
            payload["systemInstruction"] = {"parts": [{"text": system_msgs}]}

        url = (
            f"https://generativelanguage.googleapis.com/v1beta/models/"
            f"{model}:generateContent?key={api_key}"
        )
        try:
            async with httpx.AsyncClient(timeout=60.0) as client:
                response = await client.post(url, json=payload)
        except httpx.RequestError as exc:
            raise NexusError(
                message="Unable to reach Google Gemini API.",
                code="AI_NETWORK_ERROR",
                status_code=503,
            ) from exc

        if response.status_code >= 400:
            raise NexusError(
                message=f"Gemini returned HTTP {response.status_code}.",
                code="AI_PROVIDER_ERROR",
                status_code=502,
            )
        data = response.json()
        parts = data.get("candidates", [{}])[0].get("content", {}).get("parts", [])
        text = "".join(str(p.get("text", "")) for p in parts)
        if text:
            yield ProviderStreamChunk(text_delta=text)
        yield ProviderStreamChunk(is_final=True)
