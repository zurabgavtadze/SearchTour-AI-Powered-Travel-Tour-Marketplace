from __future__ import annotations

import pytest

from app.services.chat_core import build_chat_response


class FakeSettings:
    enable_debug_trace: bool = False
    enable_llm: bool = False


@pytest.mark.asyncio
async def test_debug_trace_omitted_when_disabled():
    settings = FakeSettings()
    settings.enable_debug_trace = False

    resp = await build_chat_response(
        request_id="RID",
        question="hello",
        intent="other",
        tool_results={},
        retrieved_chunks=[],
        settings=settings,
        user_language="en",
        debug_trace={"a": 1},
    )

    assert resp.meta is None or resp.meta.debug_trace is None


@pytest.mark.asyncio
async def test_debug_trace_present_when_enabled():
    settings = FakeSettings()
    settings.enable_debug_trace = True

    trace = {"normalize": {"user_language": "ka"}, "router": {"intent": "other"}}

    resp = await build_chat_response(
        request_id="RID",
        question="hello",
        intent="other",
        tool_results={},
        retrieved_chunks=[],
        settings=settings,
        user_language="en",
        debug_trace=trace,
    )

    assert resp.meta is not None
    assert resp.meta.debug_trace == trace
