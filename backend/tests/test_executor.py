# tests/test_executor.py
from __future__ import annotations

from dataclasses import dataclass
from typing import Any, Mapping, Sequence

import pytest

from app.services.executor import execute_plan
from app.settings import Settings
import app.store.chroma
import app.services.rag_retrieve


@dataclass(frozen=True)
class _Action:
    kind: str
    name: str
    args: Any = None


@dataclass(frozen=True)
class _Plan:
    actions: list[_Action]


@pytest.mark.asyncio
async def test_execute_plan_runs_nothing_when_no_actions(monkeypatch: pytest.MonkeyPatch) -> None:
    plan = _Plan(actions=[])
    settings = Settings(enable_rag=False)

    res = await execute_plan(
        request_id="req1",
        question="hi",
        plan=plan,
        context=None,
        tour_repo=None,
        settings=settings,
    )

    assert res.tool_results == {}
    assert list(res.retrieved_chunks) == []




@pytest.mark.asyncio
async def test_execute_plan_runs_tools_when_tool_action_present(monkeypatch: pytest.MonkeyPatch) -> None:
    plan = _Plan(actions=[_Action(kind="tool", name="run_tools", args={"question": "x"})])
    settings = Settings(enable_rag=False)

    async def fake_run_tools(**kwargs: Any) -> Mapping[str, Any]:
        return {"refund_calc": {"ok": True}}

    monkeypatch.setattr("app.services.tools.run_tools", fake_run_tools)

    res = await execute_plan(
        request_id="req2",
        question="refund please",
        plan=plan,
        context=None,
        tour_repo={"dummy": True},
        settings=settings,
    )

    assert "refund_calc" in res.tool_results
    assert list(res.retrieved_chunks) == []


@pytest.mark.asyncio
async def test_execute_plan_tools_non_mapping_becomes_empty(monkeypatch: pytest.MonkeyPatch) -> None:
    plan = _Plan(actions=[_Action(kind="tool", name="run_tools")])
    settings = Settings(enable_rag=False)

    async def fake_run_tools(**kwargs: Any) -> Any:
        return ["not-a-mapping"]

    monkeypatch.setattr("app.services.tools.run_tools", fake_run_tools)

    res = await execute_plan(
        request_id="req3",
        question="hi",
        plan=plan,
        context=None,
        tour_repo=None,
        settings=settings,
    )

    assert res.tool_results == {}
    assert list(res.retrieved_chunks) == []


@pytest.mark.asyncio
async def test_execute_plan_runs_rag_when_enabled_and_rag_action_present(monkeypatch: pytest.MonkeyPatch) -> None:
    plan = _Plan(
        actions=[_Action(kind="rag", name="retrieve", args={"query": "cancellation policy", "doc_types": ["policy"]})]
    )

    # ✅ Settings is driven by env in your project (constructor arg isn't respected)
    monkeypatch.setenv("ENABLE_RAG", "true")
    settings = Settings()

    fake_vs = object()
    called = {"rag": 0, "chroma": 0}

    def fake_get_vectorstore(_: Settings) -> Any:
        called["chroma"] += 1
        return fake_vs

    def fake_retrieve(
        *,
        query: str,
        context: Any,
        vectorstore: Any,
        doc_types: list[str] | None = None,
        paths_prefixes: list[str] | None = None,   # ✅ add this
    ) -> Sequence[Any]:
        called["rag"] += 1
        assert query == "cancellation policy"
        assert vectorstore is fake_vs
        assert doc_types == ["policy"]
        assert paths_prefixes is None  # policy retrieval should not be narrowed by age prefixes
        return ["chunk1", "chunk2"]


    monkeypatch.setattr(app.store.chroma, "get_vectorstore", fake_get_vectorstore, raising=True)
    monkeypatch.setattr(app.services.rag_retrieve, "retrieve", fake_retrieve, raising=True)

    res = await execute_plan(
        request_id="req4",
        question="ignored because args.query exists",
        plan=plan,
        context=None,
        tour_repo=None,
        settings=settings,
    )

    assert settings.enable_rag is True
    assert called["chroma"] == 1
    assert called["rag"] == 1
    assert list(res.retrieved_chunks) == ["chunk1", "chunk2"]


@pytest.mark.asyncio
async def test_execute_plan_rag_failure_soft_fails(monkeypatch: pytest.MonkeyPatch) -> None:
    plan = _Plan(actions=[_Action(kind="rag", name="retrieve", args={"query": "x"})])
    settings = Settings(enable_rag=True)

    def fake_get_vectorstore(_: Settings) -> Any:
        return object()

    def fake_retrieve(**kwargs: Any) -> Sequence[Any]:
        raise RuntimeError("boom")

    monkeypatch.setattr(app.store.chroma, "get_vectorstore", fake_get_vectorstore, raising=True)
    monkeypatch.setattr(app.services.rag_retrieve, "retrieve", fake_retrieve, raising=True)

    res = await execute_plan(
        request_id="req5",
        question="q",
        plan=plan,
        context=None,
        tour_repo=None,
        settings=settings,
    )

    assert list(res.retrieved_chunks) == []
