import pytest
from app.schemas.plan import Intent
from app.services import llm as llm_svc
from app.services.chat_core import build_chat_response
from app.settings import Settings

@pytest.mark.asyncio
async def test_enable_llm_false_never_calls_generate_answer(monkeypatch):
    called = {"n": 0}
    async def boom(*args, **kwargs):
        called["n"] += 1
        raise AssertionError("LLM should not be called")

    monkeypatch.setattr(llm_svc, "generate_answer", boom)

    resp = await build_chat_response(
        request_id="r1",
        question="Paris",
        intent=Intent.other,
        tool_results={"tour_search": {"count": 0, "items": []}},
        retrieved_chunks=[],
        settings=Settings(enable_llm=False),
    )
    assert called["n"] == 0
