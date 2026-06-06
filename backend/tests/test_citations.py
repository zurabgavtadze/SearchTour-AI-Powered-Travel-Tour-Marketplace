# tests/test_citations.py
from __future__ import annotations

from typing import Any

from app.services.citations import (
    extract_citation_tokens,
    extract_source_ids,
    format_citations,
    inject_citation_markers,
    citations_to_source_map,
    CitationBuildOptions,
)
from app.services.rag_retrieve import RetrievedChunk


def _mk_chunk(
    *,
    doc_type: str,
    chunk_id: str,
    title: str = "T",
    path: str = "policies/x.md",
    text: str = "Some policy text that is long enough to be a snippet.",
    extra_meta: dict[str, Any] | None = None,
) -> RetrievedChunk:
    meta: dict[str, Any] = {
        "doc_type": doc_type,
        "chunk_id": chunk_id,
        "title": title,
        "path": path,
        "chunk_index": 0,
        "chunk_start": 10,
        "chunk_len": 50,
    }
    if extra_meta:
        meta.update(extra_meta)
    return RetrievedChunk(text=text, metadata=meta)


def test_extract_citation_tokens_keeps_order_and_dedupes() -> None:
    answer = "A [policy:aaa111] B [tool:price_quote] C [policy:aaa111] D [guide:bbb222]"
    tokens = extract_citation_tokens(answer)
    assert tokens == ["policy:aaa111", "tool:price_quote", "guide:bbb222"]


def test_extract_source_ids_filters_out_tool_markers_and_invalid_tokens() -> None:
    answer = "A [policy:aaa111] B [tool:price_quote] C [guide:bbb222] D [bad/id]"
    ids_ = extract_source_ids(answer)
    assert ids_ == ["policy:aaa111", "guide:bbb222"]


def test_format_citations_only_returns_sources_referenced_in_answer_by_default() -> None:
    c1 = _mk_chunk(doc_type="policy", chunk_id="c-1", title="Policy One")
    c2 = _mk_chunk(doc_type="policy", chunk_id="c-2", title="Policy Two")

    sid1 = c1.source_id
    sid2 = c2.source_id

    answer = f"Here. [{sid2}] And tool info [tool:price_quote]"

    citations = format_citations([c1, c2], answer=answer)
    assert [c.source_id for c in citations] == [sid2]
    assert citations[0].title == "Policy Two"
    assert citations[0].snippet  # non-empty
    assert citations[0].url == path_for("policies/x.md")


def test_format_citations_include_unreferenced_true_appends_others() -> None:
    c1 = _mk_chunk(doc_type="policy", chunk_id="c-1", title="Policy One")
    c2 = _mk_chunk(doc_type="guide", chunk_id="c-2", title="Guide Two")

    answer = f"Only cite [{c1.source_id}]"
    citations = format_citations(
        [c1, c2],
        answer=answer,
        options=CitationBuildOptions(include_unreferenced=True),
    )

    # order: cited first, then remaining
    assert [c.source_id for c in citations] == [c1.source_id, c2.source_id]


def test_format_citations_no_answer_returns_all_deduped_in_retrieval_order() -> None:
    c1 = _mk_chunk(doc_type="policy", chunk_id="c-1", title="Policy One")
    c1_dup = _mk_chunk(doc_type="policy", chunk_id="c-1", title="Policy One (dup)")
    c2 = _mk_chunk(doc_type="guide", chunk_id="c-2", title="Guide Two")

    citations = format_citations([c1, c1_dup, c2], answer=None)

    assert len(citations) == 2
    assert [c.source_id for c in citations] == [c1.source_id, c2.source_id]


def test_format_citations_respects_max_citations() -> None:
    chunks = [_mk_chunk(doc_type="policy", chunk_id=f"c-{i}", title=f"T{i}") for i in range(20)]
    citations = format_citations(chunks, answer=None, options=CitationBuildOptions(max_citations=5))
    assert len(citations) == 5


def test_inject_citation_markers_appends_sources_when_answer_has_none() -> None:
    c1 = _mk_chunk(doc_type="policy", chunk_id="c-1", title="Policy One")
    answer = "No citations here."

    citations = format_citations([c1], answer=None)
    out = inject_citation_markers(answer, citations)

    assert "### Sources" in out
    assert f"[{c1.source_id}]" in out


def test_inject_citation_markers_does_nothing_if_answer_already_has_source_citation() -> None:
    c1 = _mk_chunk(doc_type="policy", chunk_id="c-1", title="Policy One")
    answer = f"Has one citation [{c1.source_id}] already."

    citations = format_citations([c1], answer=None)
    out = inject_citation_markers(answer, citations)

    assert out == answer


def test_citations_to_source_map_dedupes_by_source_id() -> None:
    c1 = _mk_chunk(doc_type="policy", chunk_id="c-1", title="Policy One")
    c2 = _mk_chunk(doc_type="policy", chunk_id="c-2", title="Policy Two")

    citations = format_citations([c1, c2], answer=None)
    m = citations_to_source_map(citations)
    assert set(m.keys()) == {c1.source_id, c2.source_id}


def path_for(p: str) -> str:
    # helper so it's easy to adjust later if you change url mapping
    return p
