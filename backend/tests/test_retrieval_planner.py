from __future__ import annotations

import pytest

from app.services import executor as executor_svc


class FakeChunk:
    def __init__(self, source_id: str, text: str = "x"):
        self.source_id = source_id
        self.text = text


class FakeSettings:
    enable_rag = True
    enable_llm = False


class FakePlan:
    intent = "other"

    def __init__(self, actions):
        self.actions = actions


class FakeRagAction:
    kind = "rag"
    name = "retrieve"

    def __init__(self, args):
        self.args = args


@pytest.mark.asyncio
async def test_executor_rag_multi_query_and_dedupe(monkeypatch):
    """
    If args.queries exists, executor should:
    - call rag.retrieve once per subquery
    - merge results
    - dedupe by source_id at end
    """
    calls: list[str] = []

    async def fake_retrieve(*, query, context, vectorstore, doc_types=None, paths_prefixes=None):
        calls.append(query)
        # Return duplicates across queries to test dedupe
        if query == "q1":
            return [FakeChunk("policy:1"), FakeChunk("guide:2")]
        if query == "q2":
            return [FakeChunk("policy:1"), FakeChunk("tour:3")]
        return []

    # Patch vectorstore getter so we don't need chroma installed
    monkeypatch.setattr("app.store.chroma.get_vectorstore", lambda settings: object(), raising=True)
    monkeypatch.setattr("app.services.rag_retrieve.retrieve", fake_retrieve, raising=True)

    plan = FakePlan(
        actions=[
            FakeRagAction(
                args={
                    "queries": [
                        {"query": "q1", "doc_types": ["policy"]},
                        {"query": "q2", "doc_types": ["policy"]},
                    ]
                }
            )
        ]
    )

    out = await executor_svc.execute_plan(
        request_id="RID",
        question="raw question",
        plan=plan,
        context=None,
        tour_repo=object(),
        settings=FakeSettings(),
        session_id=None,
        history=None,
    )

    assert calls == ["q1", "q2"]
    # Deduped: policy:1 should appear once
    source_ids = [c.source_id for c in out.retrieved_chunks]
    assert source_ids.count("policy:1") == 1
    assert set(source_ids) == {"policy:1", "guide:2", "tour:3"}


@pytest.mark.asyncio
async def test_executor_rag_single_query_path(monkeypatch):
    """
    If no args.queries, executor should fall back to single retrieve(query=...).
    """
    calls: list[str] = []

    async def fake_retrieve(*, query, context, vectorstore, doc_types=None, paths_prefixes=None):
        calls.append(query)
        return [FakeChunk("policy:abc")]

    monkeypatch.setattr("app.store.chroma.get_vectorstore", lambda settings: object(), raising=True)
    monkeypatch.setattr("app.services.rag_retrieve.retrieve", fake_retrieve, raising=True)

    plan = FakePlan(
        actions=[
            FakeRagAction(
                args={
                    "query": "single",
                    "doc_types": ["policy"],
                    "paths_prefixes": None,
                }
            )
        ]
    )

    out = await executor_svc.execute_plan(
        request_id="RID",
        question="raw question",
        plan=plan,
        context=None,
        tour_repo=object(),
        settings=FakeSettings(),
        session_id=None,
        history=None,
    )

    assert calls == ["single"]
    assert len(out.retrieved_chunks) == 1
    assert out.retrieved_chunks[0].source_id == "policy:abc"
