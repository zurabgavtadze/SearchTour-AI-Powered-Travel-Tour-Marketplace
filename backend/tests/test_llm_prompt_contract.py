# tests/test_llm_prompt_contract.py
from __future__ import annotations

from typing import Any, Mapping, Sequence

from app.settings import Settings
from app.services.llm import build_prompt
from app.services.rag_retrieve import RetrievedChunk


def _prompt_text(prompt: Any) -> str:
    """
    LangChain PromptValue -> joined text for asserts.
    Works across LC versions.
    """
    msgs = prompt.to_messages()
    parts: list[str] = []
    for m in msgs:
        content = getattr(m, "content", "")
        if isinstance(content, str):
            parts.append(content)
        elif isinstance(content, list):
            # Some LC/OpenAI message formats use list[dict]
            for item in content:
                if isinstance(item, str):
                    parts.append(item)
                elif isinstance(item, dict):
                    t = item.get("text") or item.get("content")
                    if t:
                        parts.append(str(t))
        else:
            parts.append(str(content))
    return "\n".join(parts)


def test_build_prompt_includes_rules_context_and_tools() -> None:
    settings = Settings(
        enable_llm=True,
        rag_max_context_chunks=8,
        rag_max_chars_per_chunk=900,
    )

    chunks: Sequence[RetrievedChunk] = [
        RetrievedChunk(
            source_id="policy:abc",
            doc_type="policy",
            title="Booking Cancellations",
            text="Refunds depend on days before departure.",
            url_or_path="policies/booking-cancellations.md",
            metadata={},
        )
    ]

    tool_results: Mapping[str, Any] = {
        "tour_search": {"items": [{"id": "T1", "title": "Test Tour"}]},
        "price_quote": {"tour_id": "T1", "total": {"amount": 100, "currency": "EUR"}},
    }

    prompt = build_prompt(
        settings=settings,
        question="How much is T1?",
        retrieved_chunks=chunks,
        tool_results=tool_results,
    )

    txt = _prompt_text(prompt)

    # Question present
    assert "How much is T1?" in txt

    # Context block includes source_id marker
    assert "Context" in txt
    assert "policy:abc" in txt

    # Tool block includes tool markers
    assert "Tool Outputs" in txt
    assert "tool:price_quote" in txt or "price_quote" in txt
    assert "tool:tour_search" in txt or "tour_search" in txt

    # Prompt rules should mention using citations
    assert "[tool:" in txt or "cite" in txt.lower()
