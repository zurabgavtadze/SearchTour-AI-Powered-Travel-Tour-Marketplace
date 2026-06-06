# tests/test_rag_retrieve.py
from __future__ import annotations

from dataclasses import dataclass
from typing import Any

import pytest
from langchain_core.documents import Document

import app.services.rag_retrieve as rag


@dataclass
class _FakeRetriever:
    docs: list[Document]

    def invoke(self, query: str) -> list[Document]:
        return self.docs


class _FakeVectorStore:
    def __init__(self, docs: list[Document]) -> None:
        self.docs = docs
        self.as_retriever_calls: int = 0
        self.similarity_search_calls: int = 0
        self.last_filters: list[dict[str, Any] | None] = []
        self.fail_as_retriever: bool = False

    def as_retriever(self, **kwargs: Any) -> Any:
        self.as_retriever_calls += 1
        if self.fail_as_retriever:
            raise RuntimeError("as_retriever failed")
        search_kwargs = kwargs.get("search_kwargs") or {}
        self.last_filters.append(search_kwargs.get("filter"))
        return _FakeRetriever(self.docs)

    def similarity_search(self, query: str, k: int = 4, **kwargs: Any) -> list[Document]:
        self.similarity_search_calls += 1
        # keep same behavior as real: filter is accepted but not used here
        return self.docs[:k]


def _doc(*, text: str, doc_type: str, chunk_id: str = "c1") -> Document:
    return Document(
        page_content=text,
        metadata={
            "doc_type": doc_type,
            "chunk_id": f"{doc_type}-{chunk_id}",
            "title": f"{doc_type} title",
            "path": f"{doc_type}/x.md",
            "chunk_index": 0,
            "chunk_start": 0,
            "chunk_len": 100,
        },
    )


def test_retrieved_chunk_source_id_is_safe_and_stable() -> None:
    c = rag.RetrievedChunk(
        text="hello",
        metadata={"doc_type": "policy", "chunk_id": "policy-c1"},
    )
    sid1 = c.source_id
    sid2 = c.source_id

    assert sid1 == sid2
    assert "/" not in sid1
    assert len(sid1) <= 80
    assert sid1.startswith("policy:")


def test_retrieve_respects_plan_doc_types_override(monkeypatch: pytest.MonkeyPatch) -> None:
    """
    If doc_types is provided, retrieve() must NOT call _infer_doc_types().
    It must use the explicit doc_types for filtering.
    """
    vs = _FakeVectorStore(docs=[_doc(text="policy text " * 10, doc_type="policy")])

    def boom(*args: Any, **kwargs: Any) -> list[str]:
        raise AssertionError("_infer_doc_types should not be called when doc_types is provided")

    monkeypatch.setattr(rag, "_infer_doc_types", boom)

    chunks = rag.retrieve(
        query="anything",
        context=None,
        vectorstore=vs,
        doc_types=["policy"],
    )

    assert chunks
    assert vs.as_retriever_calls == 1
    assert vs.last_filters[-1] == {"doc_type": "policy"}


def test_retrieve_uses_inference_when_doc_types_none(monkeypatch: pytest.MonkeyPatch) -> None:
    vs = _FakeVectorStore(docs=[_doc(text="guide text " * 10, doc_type="guide")])

    called = {"n": 0}

    def fake_infer(query: str, context: Any) -> list[str]:
        called["n"] += 1
        return ["guide"]

    monkeypatch.setattr(rag, "_infer_doc_types", fake_infer)

    chunks = rag.retrieve(
        query="what does X mean",
        context=None,
        vectorstore=vs,
        doc_types=None,
    )

    assert called["n"] == 1
    assert chunks
    assert vs.last_filters[-1] == {"doc_type": "guide"}


def test_retrieve_split_search_calls_as_retriever_per_doc_type() -> None:
    """
    When doc_types has > 1, retrieve() does split-search and calls as_retriever per doc type.
    """
    vs = _FakeVectorStore(
        docs=[
            _doc(text="policy text " * 10, doc_type="policy"),
            _doc(text="guide text " * 10, doc_type="guide"),
        ]
    )

    chunks = rag.retrieve(
        query="general question",
        context=None,
        vectorstore=vs,
        doc_types=["policy", "guide"],
    )

    assert vs.as_retriever_calls == 2
    assert len(chunks) >= 1
    assert vs.last_filters == [{"doc_type": "policy"}, {"doc_type": "guide"}]


def test_retrieve_falls_back_to_similarity_search_if_retriever_fails() -> None:
    vs = _FakeVectorStore(docs=[_doc(text="policy text " * 10, doc_type="policy")])
    vs.fail_as_retriever = True

    chunks = rag.retrieve(
        query="policy",
        context=None,
        vectorstore=vs,
        doc_types=["policy"],
    )

    assert chunks
    assert vs.as_retriever_calls == 1
    assert vs.similarity_search_calls == 1


def test_retrieve_fallback_path_runs_when_first_pass_returns_empty(monkeypatch: pytest.MonkeyPatch) -> None:
    """
    If initial retrieval yields no chunks, and allow_fallback=True,
    retrieve() should attempt fallback paths.
    """
    # First pass: returns empty docs. Fallback: return docs.
    docs_first: list[Document] = []
    docs_second = [_doc(text="policy text " * 10, doc_type="policy", chunk_id="c2")]

    class _FlipRetriever:
        def __init__(self) -> None:
            self.calls = 0

        def invoke(self, query: str) -> list[Document]:
            self.calls += 1
            return docs_first if self.calls == 1 else docs_second

    class _FlipVS(_FakeVectorStore):
        def __init__(self) -> None:
            super().__init__(docs=[])
            self._retriever = _FlipRetriever()

        def as_retriever(self, **kwargs: Any) -> Any:
            self.as_retriever_calls += 1
            search_kwargs = kwargs.get("search_kwargs") or {}
            self.last_filters.append(search_kwargs.get("filter"))
            return self._retriever

    vs = _FlipVS()

    chunks = rag.retrieve(
        query="policy",
        context=None,
        vectorstore=vs,
        doc_types=["policy"],
        config=rag.RetrievalConfig(allow_fallback=True, min_chunk_chars=0),
    )

    assert chunks
    # More than 1 call means fallback path happened
    assert vs.as_retriever_calls >= 2
