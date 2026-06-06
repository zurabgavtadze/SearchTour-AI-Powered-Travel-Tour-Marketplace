# tests/tests/test_chat_integration.py
from __future__ import annotations

from typing import Any, Mapping, Sequence

import pytest
from fastapi.testclient import TestClient

from app.main import app
from app.schemas.chat import Citation, CitationKind
from app.schemas.executor import ExecResultModel
from app.settings import Settings, get_settings


def _post_chat(client: TestClient, payload: dict[str, Any]) -> dict[str, Any]:
    r = client.post("/chat", json=payload)
    assert r.status_code == 200, r.text
    data = r.json()
    assert isinstance(data, dict)
    return data


def test_chat_minimal_request_roundtrip(monkeypatch: pytest.MonkeyPatch) -> None:
    """
    In-process integration test:
    - calls FastAPI /chat route
    - verifies contract shape
    - ensures context bridging (tour_id -> context.tour_id) doesn't crash
    - avoids real vectorstore/LLM by patching executor + repo + settings dependency
    """

    # ✅ Hard override settings dependency (DO NOT rely on env)
    app.dependency_overrides[get_settings] = lambda: Settings(
        enable_rag=False,
        enable_llm=False,
        enable_llm_router=False,
    )

    try:
        # Patch tour repo loader
        async def fake_get_tour_repo(_: Settings) -> Any:
            return {"dummy": True}

        monkeypatch.setattr("app.services.sources.get_tour_repo", fake_get_tour_repo, raising=True)

        # Patch executor to return deterministic evidence packet
        async def fake_execute_plan(**kwargs: Any) -> ExecResultModel:
            # Assert the endpoint bridges tour_id -> context.tour_id if context missing
            ctx = kwargs.get("context")
            assert ctx is not None
            assert getattr(ctx, "tour_id", None) == "TOUR123"

            return ExecResultModel(
                tool_results={"tour_search": {"items": []}},
                retrieved_chunks=(),
                tools_ms=1,
                rag_ms=2,
            )

        monkeypatch.setattr("app.services.executor.execute_plan", fake_execute_plan, raising=True)

        # Patch fallback answer so we don't depend on llm/tool formatting details
        def fake_fallback_answer(
            *, question: str, tool_results: Mapping[str, Any], retrieved_chunks: Sequence[Any]
        ) -> str:
            assert question == "Hi"
            return "OK"

        monkeypatch.setattr("app.services.llm.fallback_answer", fake_fallback_answer, raising=True)

        # Patch citations formatting to be deterministic too
        def fake_format_citations(chunks: Sequence[Any], *, answer: str | None = None, **_: Any) -> list[Citation]:
            return [
                Citation(
                    source_id="policy:abc123",
                    kind=CitationKind.policy,
                    title="Cancellation Policy",
                    uri="policies/cancel.md",
                    url="policies/cancel.md",
                    snippet="You can cancel up to 24h before departure.",
                    chunk_index=0,
                    start_char=0,
                    end_char=10,
                )
            ]

        monkeypatch.setattr("app.services.citations.format_citations", fake_format_citations, raising=True)

        client = TestClient(app)

        payload = {
            "question": "Hi",
            "session_id": "sess_demo",
            "tour_id": "TOUR123",  # should be bridged into context
            "history": [],
            "context": None,
            "conversation_id": None,
            "message_id": None,
        }

        data = _post_chat(client, payload)

        # ---- contract shape ----
        assert data["answer"] == "OK"
        assert isinstance(data["citations"], list)
        assert isinstance(data["tools"], list)
        assert isinstance(data["meta"], dict)

        # citations shape
        assert data["citations"][0]["source_id"] == "policy:abc123"

        # meta has request_id + retrieved_chunks
        assert "request_id" in data["meta"]
        assert data["meta"]["retrieved_chunks"] == 0

    finally:
        # ✅ Always clean overrides so other tests don't inherit
        app.dependency_overrides.clear()
