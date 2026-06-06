# tests/test_chat_pipeline_integration.py
from __future__ import annotations

import pytest

from app.api.chat import ChatPipeline, RequestContext
from app.schemas.chat import ChatContext, ChatRequest


class FakeSettings:
    # feature flags
    enable_rag = True
    enable_llm = True  # ✅ must be True for retrieval planning to run
    enable_llm_router = False
    enable_retrieval_planning = True
    enable_debug_trace = True

    # timeouts
    chat_exec_timeout_s = 5

    # validation
    max_question_chars = 2000

    default_language = "en"


@pytest.mark.asyncio
async def test_chat_pipeline_integration_builds_response_and_debug_trace(monkeypatch):
    """
    End-to-end-ish (no FastAPI TestClient):
    ChatPipeline.run -> router -> planner_async -> executor -> build_chat_response.

    We monkeypatch:
    - router decision
    - planner retrieval planning output
    - tour repo
    - chroma vectorstore getter
    - rag.retrieve
    - tools.run_tools
    - chat_core.build_chat_response (to avoid depending on formatting rules)
    - translator.normalize_input_async (so no LLM calls)
    """
    settings = FakeSettings()
    pipeline = ChatPipeline(settings=settings)

    # --- translator normalization (avoid real LLM) ---
    class FakeNorm:
        user_language = "en"
        original_text = "Hello"
        question_en = "Can I cancel and what is service level?"
        confidence = 1.0

    async def fake_normalize_input_async(*, settings, question: str):
        return FakeNorm()

    monkeypatch.setattr(
        "app.api.chat.normalize_input_async",
        fake_normalize_input_async,
        raising=True,
    )

    # --- router decision (force tools + rag) ---
    class FakeDecision:
        intent = "policy"
        doc_types = ["policy", "guide"]
        needs_tools = True
        needs_rag = True
        response_language = "en"

    def fake_route_with_settings(question: str, *, locale=None, settings=None):
        return FakeDecision()

    monkeypatch.setattr(
        "app.services.router.route_with_settings",
        fake_route_with_settings,
        raising=True,
    )

    # --- retrieval planning output (multi-query) ---
    class FakeRP:
        queries = [
            {"query": "cancellation rules", "doc_types": ["policy"], "paths_prefixes": None},
            {"query": "service level meaning", "doc_types": ["guide"], "paths_prefixes": ["guides/why/service-level/"]},
        ]

    async def fake_build_retrieval_plan_async(*, settings, question: str):
        return FakeRP()

    monkeypatch.setattr(
        "app.schemas.retrieval_plan.build_retrieval_plan_async",
        fake_build_retrieval_plan_async,
        raising=True,
    )

    # --- tours repo (not used by our fake tools, but required) ---
    async def fake_get_tour_repo(settings):
        return object()

    monkeypatch.setattr(
        "app.services.sources.get_tour_repo",
        fake_get_tour_repo,
        raising=True,
    )

    # --- tools: return a tour_search to exercise constraint hook paths (safe even if unused) ---
    async def fake_run_tools(*, question, context, tour_repo, settings):
        return {"tour_search": {"items": []}}

    monkeypatch.setattr(
        "app.services.tools.run_tools",
        fake_run_tools,
        raising=True,
    )

    # --- vectorstore getter: avoid chroma deps ---
    monkeypatch.setattr(
        "app.store.chroma.get_vectorstore",
        lambda settings: object(),
        raising=True,
    )

    # --- rag retrieval: ensure it is called per subquery ---
    calls: list[str] = []

    class FakeChunk:
        def __init__(self, source_id: str, text: str):
            self.source_id = source_id
            self.text = text
            self.metadata = {"path": "guides/why/service-level/index.md"}

    async def fake_retrieve(*, query, context, vectorstore, doc_types=None, paths_prefixes=None):
        calls.append(query)
        # duplicates across queries to test dedupe in executor
        if query == "cancellation rules":
            return [FakeChunk("policy:1", "policy snippet")]
        if query == "service level meaning":
            return [FakeChunk("guide:2", "guide snippet"), FakeChunk("policy:1", "dup policy snippet")]
        return []

    monkeypatch.setattr(
        "app.services.rag_retrieve.retrieve",
        fake_retrieve,
        raising=True,
    )

    # --- build_chat_response: return something stable and echo debug_trace ---
    async def fake_build_chat_response(
        *,
        request_id: str,
        question: str,
        intent: str,
        tool_results,
        retrieved_chunks,
        settings,
        user_language=None,
        original_text=None,
        debug_trace=None,
    ):
        # minimal shape compatible with ChatResponse model
        from app.schemas.chat import ChatResponse, ChatMeta

        return ChatResponse(
            answer="ok",
            citations=[],
            tools=[],
            meta=ChatMeta(
                request_id=request_id,
                retrieved_chunks=len(retrieved_chunks),
                debug_trace=debug_trace,
                user_language=user_language,
                original_text="Hello",
                question_en=question,
            ),
        )

    monkeypatch.setattr(
        "app.api.chat.build_chat_response",
        fake_build_chat_response,
        raising=True,
    )

    # --- run ---
    req = ChatRequest(
        question="Hello",
        session_id="S1",
        tour_id=None,
        history=[],
        context=ChatContext(),
    )
    ctx = RequestContext(request_id="RID", client_host=None, user_agent=None)

    resp = await pipeline.run(req, ctx=ctx)

    assert resp.answer == "ok"
    assert resp.meta is not None
    assert resp.meta.retrieved_chunks == 2  # policy:1 and guide:2 after dedupe
    assert isinstance(resp.meta.debug_trace, dict)
    assert "normalize" in resp.meta.debug_trace
    assert "router" in resp.meta.debug_trace
    assert "planner" in resp.meta.debug_trace
    assert "executor" in resp.meta.debug_trace

    # ensures retrieval planning actually executed multi-query retrieval
    assert calls == ["cancellation rules", "service level meaning"]
