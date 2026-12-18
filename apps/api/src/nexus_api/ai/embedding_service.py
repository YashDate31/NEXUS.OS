"""Embedding generation service using configured EmbeddingProvider adapters."""

from nexus_api.ai.providers.registry import provider_registry
from nexus_api.core.config import get_settings
from nexus_api.core.exceptions import NexusError


class EmbeddingService:
    """Generates dense vector embeddings with provider and model metadata."""

    async def embed_one(
        self,
        *,
        text: str,
        provider_id: str | None = None,
        model: str | None = None,
        api_key: str | None = None,
    ) -> tuple[list[float], str]:
        vecs, used_model = await self.embed_many(
            texts=[text],
            provider_id=provider_id,
            model=model,
            api_key=api_key,
        )
        return vecs[0], used_model

    async def embed_many(
        self,
        *,
        texts: list[str],
        provider_id: str | None = None,
        model: str | None = None,
        api_key: str | None = None,
    ) -> tuple[list[list[float]], str]:
        settings = get_settings()
        target_provider = provider_id or settings.ai_embedding_provider
        target_model = model or settings.ai_embedding_model

        if target_provider != "mock" and not api_key:
            fallback_key = settings.openai_api_key if target_provider == "openai" else ""
            if not fallback_key:
                target_provider = "mock"
                target_model = "mock-embed-1536"
            else:
                api_key = fallback_key

        adapter = provider_registry.get_embedding(target_provider)
        try:
            vectors = await adapter.embed_texts(
                texts=texts,
                model=target_model,
                api_key=api_key,
            )
            return vectors, target_model
        except NexusError:
            # Graceful fallback to deterministic local embeddings when external embedder fails
            mock_adapter = provider_registry.get_embedding("mock")
            vectors = await mock_adapter.embed_texts(
                texts=texts,
                model="mock-embed-1536",
            )
            return vectors, "mock-embed-1536"


embedding_service = EmbeddingService()
