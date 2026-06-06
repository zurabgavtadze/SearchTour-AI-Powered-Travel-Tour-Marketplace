# tests/test_response_composer.py
from __future__ import annotations

from app.schemas.plan import Intent
from app.services.response_composer import compose_answer, ComposeBudgets
from app.services.rag_retrieve import RetrievedChunk


def test_compose_policy_clips_and_has_source_marker():
    chunks = [
        RetrievedChunk(
            source_id="policy:abc",
            doc_type="policy",
            title="X",
            text="This is a long policy text. " * 50,
            url_or_path="policies/x.md",
            metadata={},
        )
    ]
    ans = compose_answer(
        intent=Intent.policy,
        tool_results={},
        retrieved_chunks=chunks,
        budgets=ComposeBudgets(policy_max=200, total_max=300),
    )
    assert "Policy:" in ans
    assert "[policy:abc]" in ans
    assert len(ans) <= 200


def test_compose_tours_includes_tool_marker():
    tool_results = {
        "tour_search": {
            "destination": "Georgia",
            "items": [
                {"id": "T1", "title": "Georgia Adventure", "duration_days": 7, "price_per_person": 1000, "currency": "USD"},
                {"id": "T2", "title": "Caucasus Highlights", "duration_days": 10, "price_per_person": 1400, "currency": "USD"},
            ],
        }
    }
    ans = compose_answer(
        intent=Intent.other,
        tool_results=tool_results,
        retrieved_chunks=[],
        budgets=ComposeBudgets(tour_max=450, total_max=900),
    )
    assert "Tours:" in ans
    assert "[tool:tour_search]" in ans


def test_compose_pricing_section():
    tool_results = {
        "price_quote": {
            "tour_id": "5DCAT",
            "travelers": 4,
            "unit_price": {"amount": 100, "currency": "USD"},
            "total": {"amount": 400, "currency": "USD"},
        }
    }
    ans = compose_answer(
        intent=Intent.pricing,
        tool_results=tool_results,
        retrieved_chunks=[],
    )
    assert "Pricing:" in ans
    assert "[tool:price_quote]" in ans


def test_compose_total_budget_enforced():
    chunks = [
        RetrievedChunk(
            source_id="policy:abc",
            doc_type="policy",
            title="X",
            text="Z " * 2000,
            url_or_path="policies/x.md",
            metadata={},
        )
    ]
    tool_results = {
        "tour_search": {"destination": "France", "items": [{"id": "T1", "title": "A" * 300}]}
    }
    ans = compose_answer(
        intent=Intent.other,
        tool_results=tool_results,
        retrieved_chunks=chunks,
        budgets=ComposeBudgets(total_max=300),
    )
    assert len(ans) <= 300

import pytest

from app.services.response_composer import compose_answer
from app.schemas.plan import Intent


def test_compose_answer_includes_overview_and_highlights():
    tool_results = {
        "tour_search": {
            "destination": "France",
            "match_mode": "country",
            "matched_cities_by_tour_id": {},
            "count": 1,
            "items": [
                {
                    "id": "A",
                    "title": "France Highlights Tour",
                    "slug": "france-highlights",
                    "destinations": ["Paris"],
                    "start_city": "Paris",
                    "end_city": "Paris",
                    "trip_type": "Small Group",
                    "travel_style": ["Adventure"],
                    "overview": "A wonderful trip exploring France with a strong focus on culture and food.",
                    "highlights": ["Eiffel Tower", "Louvre Museum", "Wine tasting"],
                    "operator": "SearchTour",
                    "price_per_person": 1000,
                    "currency": "EUR",
                    "duration_days": 5,
                }
            ],
        }
    }

    out = compose_answer(
        intent=Intent.other,
        tool_results=tool_results,
        retrieved_chunks=[],
    )

    assert "France Highlights Tour" in out
    assert "Operator: SearchTour" in out
    assert "Highlights:" in out
    assert "Eiffel Tower" in out
    assert "A wonderful trip exploring France" in out

def test_compose_tours_includes_itinerary_included_excluded_when_present():
    tool_results = {
        "tour_search": {
            "destination": "France",
            "items": [
                {
                    "id": "T1",
                    "title": "France Adventure",
                    "duration_days": 3,
                    "price_per_person": 500,
                    "currency": "EUR",
                    "itinerary": [
                        {"day": 1, "title": "Arrival", "from_city": "Paris", "to_city": "Paris"},
                        {"day": 2, "title": "Transfer", "from_city": "Paris", "to_city": "Lyon"},
                    ],
                    "included": [
                        {"title": "Accommodation", "description": "3* hotels"},
                        {"title": "Meals", "description": "Breakfasts"},
                    ],
                    "excluded": [
                        {"title": "Flights", "description": "International flights"},
                    ],
                }
            ],
        }
    }

    ans = compose_answer(
        intent=Intent.other,
        tool_results=tool_results,
        retrieved_chunks=[],
        budgets=ComposeBudgets(tour_max=450, total_max=900),
    )

    assert "Itinerary:" in ans
    assert "Day 1" in ans
    assert "Paris → Paris" in ans
    assert "Included:" in ans
    assert "Accommodation" in ans
    assert "Excluded:" in ans
    assert "Flights" in ans
