"""Unit tests for AI ProviderRegistry, Mock providers, ContextManager, and ToolRegistry."""

import pytest

from nexus_api.ai.context_manager import ContextManager
from nexus_api.ai.prompt_manager import RetrievedContextSnippet
from nexus_api.ai.providers.base import ChatMessageInput
from nexus_api.ai.providers.registry import provider_registry
from nexus_api.ai.tools.registry import tool_registry
from nexus_api.core.exceptions import NexusError


async def test_mock_llm_streams_tokens_and_tool_proposals() -> None:
    provider = provider_registry.get_llm("mock")
    chunks = [
        c
        async for c in provider.stream_chat(
            messages=[ChatMessageInput(role="user", content="hello nexus")],
            model="nexus-mock-v1",
        )
    ]
    full_text = "".join(c.text_delta for c in chunks)
    assert "NEXUS AI" in full_text
    assert chunks[-1].is_final is True

    tool_chunks = [
        c
        async for c in provider.stream_chat(
            messages=[ChatMessageInput(role="user", content="create task Review AI PR")],
            model="nexus-mock-v1",
            tools=tool_registry.to_openai_tools(),
        )
    ]
    assert tool_chunks[0].tool_call_request is not None
    assert tool_chunks[0].tool_call_request["name"] == "create_task"


async def test_mock_embedding_provider_produces_unit_vectors() -> None:
    embedder = provider_registry.get_embedding("mock")
    vecs = await embedder.embed_texts(
        texts=["pgvector cosine similarity"],
        model="mock-embed-1536",
    )
    assert len(vecs) == 1
    assert len(vecs[0]) == 1536
    norm_sq = sum(v * v for v in vecs[0])
    assert pytest.approx(norm_sq, abs=1e-4) == 1.0


def test_unknown_provider_and_tool_confirmation_policy() -> None:
    with pytest.raises(NexusError):
        provider_registry.get_llm("nonexistent")

    read_tool = tool_registry.get("search_notes")
    write_tool = tool_registry.get("create_task")
    assert read_tool is not None and read_tool.requires_confirmation is False
    assert write_tool is not None and write_tool.requires_confirmation is True

    ctx_mgr = ContextManager()
    assembled = ctx_mgr.assemble_messages(
        history=[ChatMessageInput(role="user", content="Summarize")],
        rag_snippets=[
            RetrievedContextSnippet(
                source_type="note",
                source_id="n1",
                title="Design",
                excerpt="Use pgvector",
                score=0.9,
            )
        ],
    )
    assert assembled[0].role == "system"
    assert "<nexus_context>" in assembled[0].content
