# tests/test_tools_refund_price.py
from __future__ import annotations

from dataclasses import dataclass
from typing import Iterable, List

import pytest

from app.schemas.tour import Tour
from app.services import tools as tools_svc


@dataclass
class FakeTourRepo:
    """Minimal tour_repo compatible with tools.run_tools()."""
    _tours: List[Tour]

    def all(self) -> Iterable[Tour]:
        return list(self._tours)


def make_tour(
    *,
    id: str,
    title: str,
    slug: str,
    destinations: list[str],
    price_per_person: float,
    currency: str = "EUR",
    duration_days: int = 5,
    max_group_size: int | None = None,
) -> Tour:
    """
    Build a Tour instance with fields that are commonly required in your project.
    If your Tour schema requires extra fields, add them here once and tests stay clean.
    """
    return Tour(
        id=id,
        title=title,
        slug=slug,
        destinations=destinations,
        price_per_person=price_per_person,
        currency=currency,
        duration_days=duration_days,
        max_group_size=max_group_size,
        # Optional-ish fields (safe defaults)
        trip_type=None,
        travel_style=[],
        tags=[],
    )


@pytest.fixture()
def tour_repo() -> FakeTourRepo:
    tours = [
        make_tour(
            id="5DCAT",
            title="Caucasus Adventure",
            slug="5-day-caucasus-adventure",
            destinations=["Baku", "Tbilisi"],
            price_per_person=1245.0,
            currency="EUR",
            duration_days=5,
        ),
        make_tour(
            id="ATG6D",
            title="Escape Armenia and Georgia",
            slug="from-yerevan-to-tbilisi-escape-tour",
            destinations=["Yerevan", "Tbilisi"],
            price_per_person=1450.0,
            currency="EUR",
            duration_days=6,
        ),
    ]
    return FakeTourRepo(tours)


@pytest.mark.asyncio
async def test_refund_calc_happy_path(tour_repo: FakeTourRepo) -> None:
    question = "I paid 1000 and cancel 10 days before departure for tour 5DCAT"

    out = await tools_svc.run_tools(question=question, context=None, tour_repo=tour_repo, settings=None)

    assert "refund_calc" in out, out
    rc = out["refund_calc"]

    assert rc["tour_id"] == "5DCAT"
    assert rc["days_before_departure"] == 10
    assert rc["refund_rate"] == "0.25"  # 8–14 days => 25%

    assert rc["paid_amount"]["amount"] == "1000.00"
    assert rc["paid_amount"]["currency"] == "EUR"

    assert rc["refundable_amount"]["amount"] == "250.00"
    assert rc["non_refundable_amount"]["amount"] == "750.00"


@pytest.mark.asyncio
async def test_price_quote_for_4_people(tour_repo: FakeTourRepo) -> None:
    question = "How much is tour 5DCAT for 4 people?"

    out = await tools_svc.run_tools(question=question, context=None, tour_repo=tour_repo, settings=None)

    assert "price_quote" in out, out
    pq = out["price_quote"]

    assert pq["tour_id"] == "5DCAT"
    assert pq["travelers"] == 4

    assert pq["unit_price"]["amount"] == "1245.00"
    assert pq["subtotal"]["amount"] == "4980.00"
    assert pq["discount_rate"] == "0"
    assert pq["discount_amount"]["amount"] == "0.00"
    assert pq["total"]["amount"] == "4980.00"
    assert pq["total"]["currency"] == "EUR"


@pytest.mark.asyncio
async def test_refund_does_not_run_when_missing_days_or_paid_amount(tour_repo: FakeTourRepo) -> None:
    # Missing days-before-departure
    question = "I paid 1000 for tour 5DCAT. What is my refund?"

    out = await tools_svc.run_tools(question=question, context=None, tour_repo=tour_repo, settings=None)

    # With your current tools.py, refund_calc should NOT trigger unless all inputs exist.
    assert "refund_calc" not in out, out

    # Then it should fall back to tour_search
    assert "tour_search" in out, out
    ts = out["tour_search"]
    assert isinstance(ts["items"], list)
    assert ts["count"] >= 1


@pytest.mark.asyncio
async def test_refund_returns_error_when_tour_not_found(tour_repo: FakeTourRepo) -> None:
    question = "I paid 1000 and cancel 10 days before departure for tour NOPE123"

    out = await tools_svc.run_tools(question=question, context=None, tour_repo=tour_repo, settings=None)

    assert "refund_calc" in out, out
    rc = out["refund_calc"]
    assert "error" in rc
    assert rc["error"]["code"] == "tour_not_found"
