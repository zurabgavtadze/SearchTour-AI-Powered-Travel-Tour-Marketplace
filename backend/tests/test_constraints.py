# backend/tests/test_constraints.py
from __future__ import annotations

from app.schemas.tour import Tour
from app.services.constraints import (
    apply_constraints,
    extract_constraints,
    _parse_age_range,
)


def _tour(**kwargs) -> Tour:
    base = dict(
        id="T1",
        slug="t1",
        title="Test Tour",
        destinations=["Paris"],
        trip_type="Small Group",
        travel_style=["Adventure"],
        currency="EUR",
        price_per_person=1000.0,
        duration_days=7,
        max_group_size=12,
        age_range=None,
        service_level=None,
        start_city="Paris",
        end_city="Paris",
        operator="TestOp",
        tags=[],
        highlights=[],
        itinerary=[],
        included=[],
        excluded=[],
    )
    base.update(kwargs)
    return Tour(**base)


def test_extract_constraints_age_and_group_type():
    c = extract_constraints("Small group tours in France for a 13-year-old")
    assert c.age == 13
    assert c.group_type == "Small Group"


def test_parse_age_range_formats():
    assert _parse_age_range("+16") == (16, None)
    assert _parse_age_range("16+") == (16, None)
    assert _parse_age_range("12-17") == (12, 17)
    assert _parse_age_range("12 – 17") == (12, 17)
    assert _parse_age_range("Ages 6+") == (6, None)



def test_apply_constraints_filters_by_min_age():
    tours = [
        _tour(id="A", title="Adults Only", age_range="16+"),
        _tour(id="B", title="Teens OK", age_range="12+"),
    ]
    c = extract_constraints("Small group for a 13-year-old")
    res = apply_constraints(tours=tours, constraints=c)

    eligible_ids = {t.id for t in res.eligible}
    excluded = {e.tour_id: e.reason for e in res.excluded}

    assert eligible_ids == {"B"}
    assert "A" in excluded
    assert excluded["A"].startswith("Minimum age is 16")


def test_apply_constraints_filters_by_group_size():
    tours = [
        _tour(id="A", max_group_size=4),
        _tour(id="B", max_group_size=10),
    ]
    c = extract_constraints("Tours for 6 people")
    res = apply_constraints(tours=tours, constraints=c)

    eligible_ids = {t.id for t in res.eligible}
    excluded = {e.tour_id: e.reason for e in res.excluded}

    assert eligible_ids == {"B"}
    assert excluded["A"] == "Max group size is 4."


def test_apply_constraints_filters_by_trip_type_mismatch():
    tours = [
        _tour(id="A", trip_type="Family"),
        _tour(id="B", trip_type="Small Group"),
    ]
    c = extract_constraints("small group tours")
    res = apply_constraints(tours=tours, constraints=c)

    eligible_ids = {t.id for t in res.eligible}
    excluded = {e.tour_id: e.reason for e in res.excluded}

    assert eligible_ids == {"B"}
    assert excluded["A"] == "Trip type is Family."
