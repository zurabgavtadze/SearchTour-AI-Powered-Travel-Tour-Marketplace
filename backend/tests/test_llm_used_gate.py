from __future__ import annotations

from typing import Any, Mapping, Sequence

import pytest

from app.schemas.plan import Intent
from app.services.chat_core import build_chat_response
from app.services.rag_retrieve import RetrievedChunk
from app.settings import Settings


@pytest.mark.anyio
async def test_enable_llm_false_never_calls_generate_answer(monkeypatch: pytest.MonkeyPatch) -> None:
    settings = Settings(enable_llm=False, enable_rag=False)

    called = {"n": 0}

    async def boom(*, settings: Settings, prompt: Any) -> str:
        called["n"] += 1
        raise AssertionError("LLM should not be called when enable_llm=False")

    monkeypatch.setattr("app.services.llm.generate_answer", boom, raising=True)

    out = await build_chat_response(
        request_id="r1",
        question="Suggest tours for Georgia",
        intent=Intent.other,
        tool_results={"tour_search": {"items": []}},  # evidence exists
        retrieved_chunks=[],
        settings=settings,
    )

    assert called["n"] == 0
    assert isinstance(out.answer, str)


@pytest.mark.anyio
async def test_enable_llm_true_with_evidence_calls_generate_answer(monkeypatch: pytest.MonkeyPatch) -> None:
    settings = Settings(enable_llm=True, enable_rag=False)

    called = {"n": 0}

    async def fake_generate_answer(*, settings: Settings, prompt: Any) -> str:
        called["n"] += 1
        return "LLM answer [tool:tour_search]"

    monkeypatch.setattr("app.services.llm.generate_answer", fake_generate_answer, raising=True)

    out = await build_chat_response(
        request_id="r2",
        question="Suggest tours for Georgia",
        intent=Intent.other,
        tool_results={"tour_search": {"items": []}},  # evidence exists
        retrieved_chunks=[],
        settings=settings,
    )

    assert called["n"] == 1
    assert "LLM answer" in out.answer


@pytest.mark.anyio
async def test_enable_llm_true_without_evidence_does_not_call_generate_answer(monkeypatch: pytest.MonkeyPatch) -> None:
    settings = Settings(enable_llm=True, enable_rag=False)

    called = {"n": 0}

    async def boom(*, settings: Settings, prompt: Any) -> str:
        called["n"] += 1
        raise AssertionError("LLM should not be called when no evidence exists")

    monkeypatch.setattr("app.services.llm.generate_answer", boom, raising=True)

    out = await build_chat_response(
        request_id="r3",
        question="Hi",
        intent=Intent.other,
        tool_results={},          # no tools
        retrieved_chunks=[],      # no chunks
        settings=settings,
    )

    assert called["n"] == 0
    assert isinstance(out.answer, str)


@pytest.mark.anyio
async def test_enable_llm_true_with_chunks_calls_generate_answer(monkeypatch: pytest.MonkeyPatch) -> None:
    settings = Settings(enable_llm=True, enable_rag=False)

    called = {"n": 0}

    async def fake_generate_answer(*, settings: Settings, prompt: Any) -> str:
        called["n"] += 1
        return "LLM policy summary [policy:abc]"

    monkeypatch.setattr("app.services.llm.generate_answer", fake_generate_answer, raising=True)

    chunks = [
        RetrievedChunk(
            source_id="policy:abc",
            doc_type="policy",
            title="Policy",
            text="Some policy text.",
            url_or_path="policies/x.md",
            metadata={},
        )
    ]

    out = await build_chat_response(
        request_id="r4",
        question="What is your cancellation policy?",
        intent=Intent.policy,
        tool_results={},
        retrieved_chunks=chunks,   # evidence exists
        settings=settings,
    )

    assert called["n"] == 1
    assert "[policy:abc]" in out.answer
