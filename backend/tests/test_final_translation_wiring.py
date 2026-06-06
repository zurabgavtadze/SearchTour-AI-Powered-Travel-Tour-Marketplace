import pytest

from app.api.chat import ChatPipeline, RequestContext
from app.schemas.chat import ChatContext, ChatRequest, Citation, CitationKind

@pytest.mark.asyncio
async def test_chat_pipeline_passes_original_text_into_chat_core(monkeypatch):
    """
    Ensures Phase 4 wiring has the input-side context fields available for chat_core:
    - user_language
    - original_text
    - question_en
    """
    class FakeSettings:
        enable_lcel = False
        enable_debug_trace = True
        enable_llm = False  # force deterministic path
        max_question_chars = 2000
        chat_exec_timeout_s = 5

    pipeline = ChatPipeline(settings=FakeSettings())

    # --- translator normalization (avoid real LLM) ---
    class FakeNorm:
        user_language = "ka"
        original_text = "გამარჯობა"
        question_en = "Hello"
        confidence = 1.0

    async def fake_normalize_input_async(*, settings, question: str):
        return FakeNorm()

    monkeypatch.setattr("app.api.chat.normalize_input_async", fake_normalize_input_async, raising=True)

    # --- router decision ---
    class FakeDecision:
        intent = "other"
        doc_types = ["guide"]
        needs_tools = False
        needs_rag = False
        response_language = "en"

    monkeypatch.setattr(
        "app.services.router.route_with_settings",
        lambda question, *, locale=None, settings=None: FakeDecision(),
        raising=True,
    )

    # --- planner: return empty plan ---
    async def fake_build_plan_async(*, question, decision, context, settings):
        # minimal Plan-like object with model_dump
        class P:
            def __init__(self):
                self.actions = []
                self.intent = "other"
                self.response_language = "en"

            def model_dump(self):
                return {"actions": []}

        return P(), {"retrieval_planning": {"enabled": False}}

    monkeypatch.setattr("app.services.planner.build_plan_async", fake_build_plan_async, raising=True)

    # --- tour repo ---
    async def fake_get_tour_repo(settings):
        return object()

    monkeypatch.setattr("app.services.sources.get_tour_repo", fake_get_tour_repo, raising=True)

    # --- executor result ---
    class FakeExec:
        tool_results = {}
        retrieved_chunks = []
        debug_trace = {"actions": []}
        tools_ms = 0
        rag_ms = 0

    async def fake_execute_plan(**kwargs):
        return FakeExec()

    monkeypatch.setattr("app.services.executor.execute_plan", fake_execute_plan, raising=True)

    # --- chat_core: assert original_text is passed ---
    async def fake_build_chat_response(
        *,
        request_id: str,
        question: str,
        intent,
        tool_results,
        retrieved_chunks,
        settings,
        user_language=None,
        original_text=None,
        debug_trace=None,
    ):
        assert user_language == "ka"
        assert original_text == "გამარჯობა"
        assert question == "Hello"
        return {"answer": "ok", "citations": [], "tools": [], "meta": {"debug_trace": debug_trace}}

    monkeypatch.setattr("app.api.chat.build_chat_response", fake_build_chat_response, raising=True)

    req = ChatRequest(question="ignored", session_id="S1", tour_id=None, history=[], context=ChatContext())
    ctx = RequestContext(request_id="RID", client_host=None, user_agent=None)

    resp = await pipeline.run(req, ctx=ctx)
    assert resp["answer"] == "ok"
    assert "normalize" in resp["meta"]["debug_trace"]


@pytest.mark.asyncio
async def test_chat_core_translates_only_after_markers_and_preserves_markers(monkeypatch):
    """
    Verifies Phase 4 behavior:
    - translation runs only when user_language != en/unknown
    - translation happens AFTER citation markers exist
    - markers are preserved (translator enforces)
    """
    from app.services.chat_core import build_chat_response

    class FakeSettings:
        enable_llm = False
        enable_debug_trace = True
        max_answer_chars = 8000
        chat_model = "fake"

    # --- force "no markers initially" so injection path runs ---
    monkeypatch.setattr("app.services.citations.extract_source_ids", lambda text: [], raising=True)

    # return REAL Citation model (or dict) so ChatResponse validates
    def fake_format_citations(chunks, answer=None, options=None):
        return [
            Citation(
                source_id="policy:abc",
                kind=CitationKind.policy,
                title="Cancellation policy",
                uri="policies/cancel.md",
                url="policies/cancel.md",
                snippet="policy snippet",
            )
        ]

    monkeypatch.setattr("app.services.citations.format_citations", fake_format_citations, raising=True)

    def fake_inject(answer: str, citations):
        # inject a marker deterministically
        return answer + " [policy:abc]"

    monkeypatch.setattr("app.services.citations.inject_citation_markers", fake_inject, raising=True)

    # deterministic composer output (no markers before injection)
    monkeypatch.setattr("app.services.response_composer.compose_answer", lambda **kw: "Hello", raising=True)

    # translator: assert it receives text WITH markers
    async def fake_translate_text_async(*, settings, text, target_language, source_language=None):
        assert "[policy:abc]" in text  # proves translation happens after injection
        class R:
            def __init__(self, t): self.text = t
        return R("გამარჯობა [policy:abc]")

    monkeypatch.setattr("app.services.chat_core.translate_text_async", fake_translate_text_async, raising=True)

    class FakeChunk:
        source_id = "policy:abc"
        text = "policy snippet"
        metadata = {"path": "policies/cancel.md"}

    resp = await build_chat_response(
        request_id="RID",
        question="Hello",
        intent="policy",  # ok: chat_core compares stringy values in some places
        tool_results={},
        retrieved_chunks=[FakeChunk()],
        settings=FakeSettings(),
        user_language="ka",
        original_text="გამარჯობა",
        debug_trace={},
    )

    assert resp.answer == "გამარჯობა [policy:abc]"
    assert resp.citations and resp.citations[0].source_id == "policy:abc"
    assert resp.meta is not None
    assert resp.meta.user_language == "ka"
    assert resp.meta.original_text == "გამარჯობა"
