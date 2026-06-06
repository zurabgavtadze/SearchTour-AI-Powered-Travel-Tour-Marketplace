import pytest
import types
from app.services.tools import run_tools
from app.schemas.tour import Tour
from app.schemas.tour import Tour, TourFilter
from app.services.tools import ToolsService


def make_tour(id, title, destinations):
    return Tour(
        id=id,
        title=title,
        destinations=destinations,
        price_per_person=1000,
        currency="EUR",
    )


class FakeRepo:
    def __init__(self, tours):
        self._tours = tours

    def all(self):
        return self._tours


class FakeGeo:
    def city_to_country(self, city: str):
        return {
            "Paris": "France",
            "Berlin": "Germany",
            "Rome": "Italy",
        }.get(city)


@pytest.mark.asyncio
async def test_run_tools_country_match(monkeypatch):
    tours = [
        make_tour("A", "Italy and France", ["Rome", "Paris"]),
        make_tour("B", "France and Germany", ["Paris", "Berlin"]),
        make_tour("C", "Caucasus Adventure", ["Tbilisi", "Baku"]),
    ]

    # mock GeoResolver
    monkeypatch.setattr(
        "app.services.tools.GeoResolver",
        lambda settings: FakeGeo(),
    )

    result = await run_tools(
        question="tours in France",
        tour_repo=FakeRepo(tours),
        settings=types.SimpleNamespace(mapbox_access_token="x"),
    )

    items = result["tour_search"]["items"]
    ids = {t["id"] for t in items}

    assert ids == {"A", "B"}




def make_tour(id, title, destinations, trip_type=None, travel_style=None):
    return Tour(
        id=id,
        title=title,
        destinations=destinations,
        trip_type=trip_type,
        travel_style=travel_style or [],
        price_per_person=1000,
        currency="EUR",
    )


def test_tour_search_trip_type_and_style():
    tours = [
        make_tour("A", "Adventure Small Group France", ["Paris"], "Small Group", ["Adventure"]),
        make_tour("B", "Family Relaxed Italy", ["Rome"], "Family", ["Relaxed"]),
        make_tour("C", "Private Classic Germany", ["Berlin"], "Private", ["Classic"]),
    ]

    svc = ToolsService(tours)

    flt = TourFilter(
        trip_type="Small Group",
        travel_style="Adventure",
        limit=10,
    )

    results = svc.tour_search(flt)

    assert len(results) == 1
    assert results[0].id == "A"
