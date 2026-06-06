# backend/tests/test_lcel_switch.py
from __future__ import annotations

from typing import Any

from fastapi.testclient import TestClient

from app.main import app
from app.schemas.chat import ChatMeta, ChatRequest, ChatResponse
from app.settings import Settings, get_settings


def _post_chat(client: TestClient, payload: dict[str, Any]) -> dict[str, Any]:
    r = client.post("/chat", json=payload)
    assert r.status_code == 200, r.text
    return r.json()


def test_chat_uses_lcel_pipeline_when_enabled(monkeypatch):
    """
    When ENABLE_LCEL=true, /chat must route to services/lcel_pipeline.run_lcel_pipeline
    and return its ChatResponse contract.
    """
    app.dependency_overrides[get_settings] = lambda: Settings(
        enable_lcel=True,
        enable_llm=False,
        enable_llm_router=False,
        enable_rag=False,
    )

    called: dict[str, Any] = {}

    def fake_run_lcel_pipeline(*, request_id: str, question: str, context: Any, settings: Settings) -> ChatResponse:
        called["request_id"] = request_id
        called["question"] = question
        called["context"] = context
        called["enable_lcel"] = settings.enable_lcel

        return ChatResponse(
            answer="LCEL OK",
            citations=[],
            tools=[],
            meta=ChatMeta(request_id=request_id, retrieved_chunks=0, model=None),
        )

    monkeypatch.setattr("app.api.chat.run_lcel_pipeline", fake_run_lcel_pipeline, raising=True)

    try:
        client = TestClient(app)
        data = _post_chat(
            client,
            {
                "question": "Hello",
                "session_id": "S1",
                "tour_id": None,
                "history": [],
            },
        )

        assert data["answer"] == "LCEL OK"
        assert "request_id" in called
        assert called["question"] == "Hello"
        assert called["enable_lcel"] is True
    finally:
        app.dependency_overrides.clear()


def test_chat_does_not_use_lcel_pipeline_when_disabled(monkeypatch):
    """
    When ENABLE_LCEL=false, /chat must NOT call LCEL pipeline.
    We patch ChatPipeline.run to avoid touching tools/RAG/LLM.
    """
    app.dependency_overrides[get_settings] = lambda: Settings(
        enable_lcel=False,
        enable_llm=False,
        enable_llm_router=False,
        enable_rag=False,
    )

    # If LCEL is called accidentally, fail fast.
    def explode(*args: Any, **kwargs: Any):
        raise AssertionError("LCEL pipeline should not be called when enable_lcel=False")

    monkeypatch.setattr("app.services.lcel_pipeline.run_lcel_pipeline", explode, raising=True)

    async def fake_run(self, req: ChatRequest, *, ctx: Any) -> ChatResponse:
        return ChatResponse(
            answer="DEFAULT OK",
            citations=[],
            tools=[],
            meta=ChatMeta(request_id=ctx.request_id, retrieved_chunks=0, model=None),
        )

    monkeypatch.setattr("app.api.chat.ChatPipeline.run", fake_run, raising=True)

    try:
        client = TestClient(app)
        data = _post_chat(
            client,
            {
                "question": "Hello",
                "session_id": "S2",
                "tour_id": None,
                "history": [],
            },
        )
        assert data["answer"] == "DEFAULT OK"
    finally:
        app.dependency_overrides.clear()
