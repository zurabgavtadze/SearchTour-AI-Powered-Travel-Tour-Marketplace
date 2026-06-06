from __future__ import annotations

from app.schemas.retrieval_plan import _sanitize_queries


def test_sanitize_queries_filters_and_caps():
    raw = [
        {"query": "   ", "doc_types": ["policy"]},  # empty -> drop
        {"query": "Refund math please", "doc_types": ["policy", "HACK", "guide"], "paths_prefixes": ["guides/why/ages"]},
        {"query": "Family trips", "doc_types": ["tour"], "paths_prefixes": ["guides/why/trip-types/"]},
        {"query": "Luxury style", "doc_types": [], "paths_prefixes": ["../../evil"]},  # prefixes -> None
        {"query": "Extra one should be dropped", "doc_types": ["policy"]},  # cap at 4
    ]

    out = _sanitize_queries(raw, fallback_question="fallback")

    assert len(out) == 4
    assert out[0].query == "Refund math please"
    assert out[0].doc_types == ["policy", "guide"]
    # normalize: "guides/why/ages" -> "guides/why/ages/"
    assert out[0].paths_prefixes == ["guides/why/ages/"]

    assert out[2].paths_prefixes is None  # "../../evil" removed
