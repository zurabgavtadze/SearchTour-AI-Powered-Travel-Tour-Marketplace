from __future__ import annotations

from typing import Any, Mapping, Sequence

import pytest

from app.schemas.plan import Intent
from app.services.chat_core import build_chat_response
from app.services.rag_retrieve import RetrievedChunk
from app.settings import Settings


@pytest.mark.anyio
async def test_llm_answer_without_markers_falls_back_to_deterministic(monkeypatch: pytest.MonkeyPatch) -> None:
    """
    If LLM is enabled AND we have evidence (chunks/tools) but the LLM returns no citation markers,
    chat_core must fall back to deterministic answer.
    """

    settings = Settings(enable_llm=True, enable_rag=False)

    # LLM returns an answer with NO markers
    async def fake_generate_answer(*, settings: Settings, prompt: Any) -> str:
        return "Here is your answer with no citations at all."

    monkeypatch.setattr("app.services.llm.generate_answer", fake_generate_answer, raising=True)

    # composer returns a deterministic answer containing markers
    def fake_compose_answer(*, intent: Intent, question: str, tool_results: Mapping[str, Any], retrieved_chunks: Sequence[Any], budgets=None) -> str:
        return "Policy:\n- Some policy text [policy:abc]"

    monkeypatch.setattr("app.services.response_composer.compose_answer", fake_compose_answer, raising=True)

    chunks = [
        RetrievedChunk(
            source_id="policy:abc",
            doc_type="policy",
            title="X",
            text="Some policy text.",
            url_or_path="policies/x.md",
            metadata={},
        )
    ]

    out = await build_chat_response(
        request_id="r1",
        question="What is your cancellation policy?",
        intent=Intent.policy,
        tool_results={},  # could also test with tools
        retrieved_chunks=chunks,
        settings=settings,
    )

    # Must be the deterministic answer, not the LLM's marker-less answer
    assert "Policy:" in out.answer
    assert "[policy:abc]" in out.answer


@pytest.mark.anyio
async def test_llm_answer_with_markers_is_used(monkeypatch: pytest.MonkeyPatch) -> None:
    """
    If LLM returns at least one marker, we accept it.
    """

    settings = Settings(enable_llm=True, enable_rag=False)

    async def fake_generate_answer(*, settings: Settings, prompt: Any) -> str:
        return "Refund rules say X. [policy:abc]"

    monkeypatch.setattr("app.services.llm.generate_answer", fake_generate_answer, raising=True)

    # If fallback triggers incorrectly, we'd see this
    def boom(*args, **kwargs):
        raise AssertionError("compose_answer should not be used when LLM response has markers")

    monkeypatch.setattr("app.services.response_composer.compose_answer", boom, raising=True)

    chunks = [
        RetrievedChunk(
            source_id="policy:abc",
            doc_type="policy",
            title="X",
            text="Some policy text.",
            url_or_path="policies/x.md",
            metadata={},
        )
    ]

    out = await build_chat_response(
        request_id="r2",
        question="What is the refund rule?",
        intent=Intent.policy,
        tool_results={},
        retrieved_chunks=chunks,
        settings=settings,
    )

    assert "Refund rules say X" in out.answer
    assert "[policy:abc]" in out.answer
