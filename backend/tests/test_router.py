# tests/test_router.py
from __future__ import annotations

import pytest

from app.schemas.plan import Intent
from app.services import router as router_svc


@pytest.mark.parametrize(
    ("question", "locale", "intent", "needs_tools", "needs_rag", "doc_types"),
    [
        # ---- pricing ----
        (
            "How much is tour 5DCAT for 4 people?",
            None,
            Intent.pricing,
            True,
            False,
            ["tour"],
        ),
        (
            "total cost of tour 5DCAT",
            "en-US",
            Intent.pricing,
            True,
            False,
            ["tour"],
        ),
        # ---- policy ----
        (
            "What is your cancellation policy?",
            None,
            Intent.policy,
            False,
            True,
            ["policy"],
        ),
        (
            "privacy policy",
            "en-GB",
            Intent.policy,
            False,
            True,
            ["policy"],
        ),
        # ---- refund ----
        (
            "I want a refund for tour 5DCAT",
            None,
            Intent.refund,
            True,
            False,
            ["policy"],
        ),
        (
            "I paid 1000 and cancel 10 days before departure for tour 5DCAT",
            None,
            Intent.refund,
            True,
            False,
            ["policy"],
        ),
        (
            "cancel my tour, amount paid is 500",
            None,
            Intent.refund,
            True,
            False,
            ["policy"],
        ),
        # ---- other ----
        (
            "Suggest tours for Georgia and Armenia",
            None,
            Intent.other,
            True,
            True,
            ["tour", "policy", "guide"],
        ),
        # --- paris ---
        (
            "Paris cancellation policy",
            None,
            Intent.other,
            True,
            True,
            ["tour", "policy", "guide"],
        ),
    ],
)
def test_route_decisions(
    question: str,
    locale: str | None,
    intent: Intent,
    needs_tools: bool,
    needs_rag: bool,
    doc_types: list[str],
) -> None:
    decision = router_svc.route(question, locale=locale)

    assert decision.intent == intent
    assert decision.needs_tools is needs_tools
    assert decision.needs_rag is needs_rag
    assert decision.doc_types == doc_types


def test_route_locale_sets_response_language() -> None:
    decision = router_svc.route("privacy policy", locale="ka-GE")
    assert decision.response_language == "ka"

    decision2 = router_svc.route("privacy policy", locale=None)
    assert decision2.response_language == "en"

def test_refund_policy_routes_to_policy():
    from app.services.router import route
    from app.schemas.plan import Intent

    d = route("What is your refund policy?")
    assert d.intent == Intent.policy
    assert d.needs_rag is True
    assert d.needs_tools is False
    assert d.doc_types == ["policy"]
