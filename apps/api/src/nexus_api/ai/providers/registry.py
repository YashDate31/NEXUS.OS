"""Central registry for pluggable LLM and Embedding providers."""

from nexus_api.ai.providers.anthropic_gemini import AnthropicProvider, GeminiProvider
from nexus_api.ai.providers.base import EmbeddingProvider, LLMProvider
from nexus_api.ai.providers.mock_provider import MockEmbeddingProvider, MockLLMProvider
from nexus_api.ai.providers.openai_compat_provider import OpenAICompatibleProvider
from nexus_api.core.config import get_settings
from nexus_api.core.exceptions import NexusError


class ProviderRegistry:
    """Open/Closed registry mapping provider IDs to LLM/Embedding adapters."""

    def __init__(self) -> None:
        settings = get_settings()
        self._llm_providers: dict[str, LLMProvider] = {}
        self._embedding_providers: dict[str, EmbeddingProvider] = {}

        self.register_llm(MockLLMProvider())
        self.register_llm(
            OpenAICompatibleProvider("openai", settings.openai_base_url, require_key=True)
        )
        self.register_llm(
            OpenAICompatibleProvider(
                "ollama", f"{settings.ollama_base_url.rstrip('/')}/v1", require_key=False
            )
        )
        self.register_llm(AnthropicProvider())
        self.register_llm(GeminiProvider())

        self.register_embedding(MockEmbeddingProvider())
        self.register_embedding(
            OpenAICompatibleProvider("openai", settings.openai_base_url, require_key=True)
        )

    def register_llm(self, provider: LLMProvider) -> None:
        self._llm_providers[provider.provider_id] = provider

    def register_embedding(self, provider: EmbeddingProvider) -> None:
        self._embedding_providers[provider.provider_id] = provider

    def get_llm(self, provider_id: str) -> LLMProvider:
        provider = self._llm_providers.get(provider_id.strip().lower())
        if provider is None:
            raise NexusError(
                message=f"Unknown AI provider '{provider_id}'.",
                code="UNKNOWN_AI_PROVIDER",
                status_code=400,
            )
        return provider

    def get_embedding(self, provider_id: str) -> EmbeddingProvider:
        provider = self._embedding_providers.get(provider_id.strip().lower())
        if provider is None:
            raise NexusError(
                message=f"Unknown embedding provider '{provider_id}'.",
                code="UNKNOWN_EMBEDDING_PROVIDER",
                status_code=400,
            )
        return provider

    def list_llm_ids(self) -> list[str]:
        return sorted(self._llm_providers.keys())


provider_registry = ProviderRegistry()
