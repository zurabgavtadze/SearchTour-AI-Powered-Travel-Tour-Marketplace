import pytest

from app.schemas.plan import Intent
from app.services.chat_core import build_chat_response


class FakeSettings:
    enable_llm = False
    enable_debug_trace = True
    max_answer_chars = 8000
    chat_model = "fake"


class FakeChunk:
    def __init__(self, source_id: str, text: str, path: str):
        self.source_id = source_id
        self.text = text
        self.metadata = {"path": path}


@pytest.mark.asyncio
async def test_tour_policy_combo_answer_uses_evidence_not_pricing_form():
    """
    User asks multi-part:
    - tours to Italy
    - kids friendly / age restrictions
    - deposit policy
    - price for 3 people

    We simulate:
    - tool_results contains a tour_search hit for Italy with price_per_person + age_range
    - retrieved_chunks contains policy chunk mentioning deposit
    - retrieved_chunks contains guide chunk mentioning ages/kids rules

    Expected:
    - answer is NOT the generic pricing form
    - answer includes: tour title, age rule, deposit info, and computed price for 3
    """

    tool_results = {
        "tour_search": {
            "items": [
                {
                    "id": "4DITF",
                    "title": "Italy and France",
                    "price_per_person": 2400.0,
                    "currency": "EUR",
                    "age_range": "+16",
                    "service_level": "Easy",
                    "duration_days": 4,
                }
            ]
        }
    }

    chunks = [
        FakeChunk(
            "policy:deposit1",
            "Deposit: A deposit is required to confirm a booking. The remaining balance is due before departure.",
            "policies/payments-and-deposits.md",
        ),
        FakeChunk(
            "guide:ages1",
            "Age restrictions: Many tours have a minimum age (e.g., 16+). Always check the tour age range.",
            "guides/why/ages/index.md",
        ),
    ]

    resp = await build_chat_response(
        request_id="RID",
        question="Do you have tours to Italy and are they kids friendly? What is the deposit policy and how much is it for 3 people?",
        intent=Intent.other,  # important: should NOT force pricing flow
        tool_results=tool_results,
        retrieved_chunks=chunks,
        settings=FakeSettings(),
        user_language="en",
        original_text="Do you have tours to Italy and are they kids friendly? What is the deposit policy and how much is it for 3 people?",
        debug_trace={},
    )

    text = resp.answer.lower()

    # 1) MUST NOT show pricing form
    assert "to calculate the price" not in text
    assert "please provide" not in text
    assert "tour id" not in text

    # 2) MUST include Italy tour
    assert "italy and france".lower() in text or "italy".lower() in text

    # 3) MUST include age restriction (kids friendly answer)
    # (we accept either "16" or "+16" wording)
    assert "16" in text or "+16" in text or "minimum age" in text or "age" in text

    # 4) MUST include deposit policy
    assert "deposit" in text

    # 5) MUST include price per person and total for 3
    # 2400 * 3 = 7200
    assert "2400" in text
    assert "7200" in text

    # optional: ensure citations exist (if your citation system builds them)
    # We don't make this strict because formatting varies.
    assert resp.citations is not None
