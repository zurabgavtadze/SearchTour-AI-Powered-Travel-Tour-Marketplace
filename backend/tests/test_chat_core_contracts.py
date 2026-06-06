# tests/test_chat_core_contracts.py
from __future__ import annotations

from typing import Any, Sequence

import pytest

from app.schemas.chat import ChatResponse
from app.schemas.plan import Intent
from app.services.rag_retrieve import RetrievedChunk
from app.settings import Settings


@pytest.mark.anyio
async def test_refund_missing_inputs_returns_prompt(monkeypatch):
    from app.services import chat_core as chat_core_mod

    settings = Settings(enable_llm=False)

    # make sure we don't accidentally call fallback_answer/LLM
    def boom(*args, **kwargs):
        raise AssertionError("Should not call fallback_answer for refund missing inputs")

    monkeypatch.setattr("app.services.llm.fallback_answer", boom, raising=True)

    resp = await chat_core_mod.build_chat_response(
        request_id="RID",
        question="Can I get a refund?",
        intent=Intent.refund,
        tool_results={},  # refund_calc missing
        retrieved_chunks=[],
        settings=settings,
    )

    assert isinstance(resp, ChatResponse)
    assert "To calculate your refund" in resp.answer
    assert resp.meta.request_id == "RID"


@pytest.mark.anyio
async def test_pricing_missing_inputs_returns_prompt(monkeypatch):
    from app.services import chat_core as chat_core_mod

    settings = Settings(enable_llm=False)

    def boom(*args, **kwargs):
        raise AssertionError("Should not call fallback_answer for pricing missing inputs")

    monkeypatch.setattr("app.services.llm.fallback_answer", boom, raising=True)

    resp = await chat_core_mod.build_chat_response(
        request_id="RID",
        question="How much does it cost?",
        intent=Intent.pricing,
        tool_results={},  # price_quote missing
        retrieved_chunks=[],
        settings=settings,
    )

    assert "To calculate the price" in resp.answer
    assert "tour id" in resp.answer.lower()
    assert "travelers" in resp.answer.lower()


@pytest.mark.anyio
async def test_policy_no_chunks_returns_help_message(monkeypatch):
    from app.services import chat_core as chat_core_mod

    settings = Settings(enable_llm=False)

    # Ensure we don't fall into fallback_answer here (your code returns a custom policy message)
    def boom(*args, **kwargs):
        raise AssertionError("Should not call fallback_answer for policy with no chunks")

    monkeypatch.setattr("app.services.llm.fallback_answer", boom, raising=True)

    resp = await chat_core_mod.build_chat_response(
        request_id="RID",
        question="What is your cancellation policy?",
        intent=Intent.policy,
        tool_results={},
        retrieved_chunks=[],  # no RAG evidence
        settings=settings,
    )

    assert "I couldn’t find relevant policy text" in resp.answer
    assert resp.citations == []
    assert resp.meta.retrieved_chunks == 0


@pytest.mark.anyio
async def test_tool_override_uses_composed_answer(monkeypatch):
    """
    Phase 5 Step 2 contract:
    - When tools exist (price_quote/refund_calc/tour_search), chat_core should prefer compose_answer()
      to produce a structured response, not fallback_answer().
    """
    from app.services import chat_core as chat_core_mod

    settings = Settings(enable_llm=False)

    chunks: Sequence[Any] = [
        RetrievedChunk(
            source_id="policy:abc",
            doc_type="policy",
            title="Booking Cancellations",
            text="Refunds are based on amounts paid...",
            url_or_path="policies/booking-cancellations.md",
            metadata={},
        )
    ]

    # Make sure fallback_answer is NOT used here.
    def boom(*args, **kwargs):
        raise AssertionError("Should not call fallback_answer when composer can build a structured answer")

    monkeypatch.setattr("app.services.llm.fallback_answer", boom, raising=True)

    # Make citations deterministic / harmless:
    monkeypatch.setattr("app.services.citations.extract_source_ids", lambda a: set(), raising=True)
    monkeypatch.setattr("app.services.citations.format_citations", lambda *a, **k: [], raising=True)
    monkeypatch.setattr("app.services.citations.inject_citation_markers", lambda ans, cits: ans, raising=True)

    resp = await chat_core_mod.build_chat_response(
        request_id="RID",
        question="Price please",
        intent=Intent.pricing,
        tool_results={
            "price_quote": {
                "tour_id": "5DCAT",
                "travelers": 2,
                "unit_price": {"amount": "100", "currency": "EUR"},
                "total": {"amount": "200", "currency": "EUR"},
            }
        },
        retrieved_chunks=chunks,
        settings=settings,
    )

    # Composer output should be structured and include markers
    assert "Pricing:" in resp.answer
    assert "[tool:price_quote]" in resp.answer
    assert "Policy:" in resp.answer
    assert "[policy:abc]" in resp.answer
