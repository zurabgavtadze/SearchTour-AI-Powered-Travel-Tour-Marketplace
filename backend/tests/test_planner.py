from __future__ import annotations

import pytest

from app.schemas.chat import ChatContext
from app.schemas.plan import Intent, RouterDecision
from app.services import planner as planner_svc


class FakeSettings:
    enable_retrieval_planning = True
    enable_llm = True


@pytest.mark.asyncio
async def test_build_plan_async_sets_multi_queries_when_enabled(monkeypatch):
    """
    If ENABLE_RETRIEVAL_PLANNING + ENABLE_LLM, planner should:
    - call build_retrieval_plan_async()
    - set RagRetrieveArgs.queries (multi-query)
    """

    class FakeRP:
        queries = [
            {"query": "cancellation rules", "doc_types": ["policy"], "paths_prefixes": None},
            {
                "query": "what is service level",
                "doc_types": ["guide"],
                "paths_prefixes": ["guides/why/service-level/"],
            },
        ]

    async def fake_build_retrieval_plan_async(*, settings, question: str):
        return FakeRP()

    monkeypatch.setattr(
        "app.schemas.retrieval_plan.build_retrieval_plan_async",
        fake_build_retrieval_plan_async,
        raising=True,
    )

    decision = RouterDecision(
        intent=Intent.policy,
        doc_types=["policy", "guide"],
        needs_tools=False,
        needs_rag=True,
        response_language="en",
    )

    plan, trace = await planner_svc.build_plan_async(
        question="Can I cancel and what is service level?",
        decision=decision,
        context=ChatContext(),
        settings=FakeSettings(),
    )

    rag_actions = [a for a in plan.actions if getattr(a, "name", None) == "retrieve"]
    assert len(rag_actions) == 1

    rag_args = rag_actions[0].args
    assert getattr(rag_args, "queries", None) is not None
    assert len(rag_args.queries) == 2


@pytest.mark.asyncio
async def test_build_plan_async_falls_back_to_single_query_on_planner_failure(monkeypatch):
    """
    If retrieval planner fails, build_plan_async must fall back to single-query rag args.
    """

    async def fake_build_retrieval_plan_async(*, settings, question: str):
        raise RuntimeError("boom")

    monkeypatch.setattr(
        "app.schemas.retrieval_plan.build_retrieval_plan_async",
        fake_build_retrieval_plan_async,
        raising=True,
    )

    decision = RouterDecision(
        intent=Intent.other,
        doc_types=["policy", "guide"],
        needs_tools=False,
        needs_rag=True,
        response_language="en",
    )

    plan, trace = await planner_svc.build_plan_async(
        question="Tell me about refunds",
        decision=decision,
        context=None,
        settings=FakeSettings(),
    )

    rag_actions = [a for a in plan.actions if getattr(a, "name", None) == "retrieve"]
    assert len(rag_actions) == 1

    rag_args = rag_actions[0].args
    assert getattr(rag_args, "queries", None) is None  # fallback path uses single query
    assert getattr(rag_args, "query", None) == "Tell me about refunds"
