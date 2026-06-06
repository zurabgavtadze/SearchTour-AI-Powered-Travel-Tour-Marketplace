from __future__ import annotations

from datetime import datetime, timezone
from typing import Any, Dict

from fastapi.testclient import TestClient

from app.main import app
from app.schemas.chat import ChatMeta, ChatResponse
from app.services.rag_retrieve import RetrievedChunk
from app.settings import Settings, get_settings


def _post_chat(client: TestClient, payload: dict, headers: dict | None = None) -> dict:
    headers = headers or {"x-request-id": "RID-123"}
    r = client.post("/chat", json=payload, headers=headers)
    assert r.status_code == 200, r.text
    return r.json()


def test_chat_response_is_identical_with_and_without_lcel(monkeypatch):
    """
    Phase 4 Step 3:
    Given deterministic router/planner/executor outputs,
    ENABLE_LCEL toggling must not change the response payload.
    """

    class FakeDecision:
        intent = "policy"
        doc_types = ["policy"]
        needs_tools = False
        needs_rag = True
        response_language = "en"

    class FakePlan:
        intent = "policy"
        actions = [{"kind": "rag", "name": "retrieve"}]
        response_language = "en"

    class FakeExecResult:
        tool_results: Dict[str, Any] = {}
        retrieved_chunks = [
            RetrievedChunk(
                source_id="policy:abc",
                doc_type="policy",
                title="Booking Cancellations",
                text="Refunds are based on amounts paid: 30+ days: 90% ...",
                url_or_path="policies/booking-cancellations.md",
                metadata={},
            )
        ]
        tools_ms = 1
        rag_ms = 2

    # Router
    monkeypatch.setattr(
        "app.services.router.route_with_settings",
        lambda question, locale, settings: FakeDecision(),
        raising=True,
    )

    # Planner
    monkeypatch.setattr(
        "app.services.planner.build_plan",
        lambda question, decision, context: FakePlan(),
        raising=True,
    )

    # Tour repo loader (LCEL path calls this too)
    monkeypatch.setattr(
        "app.services.sources.get_tour_repo",
        lambda settings: object(),
        raising=True,
    )

    # Executor
    async def fake_execute_plan(*args, **kwargs):
        return FakeExecResult()

    monkeypatch.setattr(
        "app.services.executor.execute_plan",
        fake_execute_plan,
        raising=True,
    )

    # Shared response builder: MUST patch the *bound imports* too
    async def fake_build_chat_response( *, request_id, question, intent, tool_results, retrieved_chunks, settings, **_kwargs):
        fixed_dt = datetime(2020, 1, 1, tzinfo=timezone.utc)
        return ChatResponse(
            answer=f"OK:{intent}:{len(retrieved_chunks)}",
            citations=[],
            tools=[],
            meta=ChatMeta(
                request_id=request_id,
                retrieved_chunks=len(retrieved_chunks),
                model=None,
                created_at=fixed_dt,
            ),
        )

    # Patch the original function + the two modules that imported it directly
    monkeypatch.setattr("app.services.chat_core.build_chat_response", fake_build_chat_response, raising=True)
    monkeypatch.setattr("app.api.chat.build_chat_response", fake_build_chat_response, raising=True)
    monkeypatch.setattr("app.services.lcel_pipeline.build_chat_response", fake_build_chat_response, raising=True)

    payload = {"question": "Hello", "session_id": "S1", "tour_id": None, "history": []}
    headers = {"x-request-id": "RID-123"}

    # 1) ENABLE_LCEL=false
    app.dependency_overrides[get_settings] = lambda: Settings(
        enable_lcel=False,
        enable_llm=False,
        enable_llm_router=False,
        enable_rag=False,
    )
    client = TestClient(app)
    resp_non_lcel = _post_chat(client, payload, headers=headers)

    # 2) ENABLE_LCEL=true
    app.dependency_overrides[get_settings] = lambda: Settings(
        enable_lcel=True,
        enable_llm=False,
        enable_llm_router=False,
        enable_rag=False,
    )
    client2 = TestClient(app)
    resp_lcel = _post_chat(client2, payload, headers=headers)

    app.dependency_overrides.clear()

    assert resp_lcel == resp_non_lcel
