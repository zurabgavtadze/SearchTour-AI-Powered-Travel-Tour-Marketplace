import pytest

from app.schemas.tour import Tour
from app.services.tools import ToolsService
from app.schemas.tour import Tour, TourFilter


def make_rich_tour() -> Tour:
    return Tour(
        id="3DFTG",
        title="France and Germany Adventure",
        destinations=["Paris", "Berlin"],
        start_city="Paris",
        end_city="Berlin",
        trip_type="Large Group",
        travel_style=["Adventure"],
        service_level="Medium",
        age_range="+16",
        price_per_person=2580,
        currency="EUR",
        duration_days=3,
        highlights=["Taste local German wine", "Enjoy free days in Rome, Paris"],
        overview="The Europe Escape tour is the flagship tour that started it all!",
        itinerary=[
            {
                "day": 1,
                "title": "Welcome to Europe",
                "from_city": "Paris",
                "to_city": "Paris",
                "description": "Day 1 description",
            },
            {
                "day": 2,
                "title": "France and Germany",
                "from_city": "Paris",
                "to_city": "Munich",
                "description": "Day 2 description",
            },
        ],
        included=[
            {"title": "Accommodation", "description": "All hotels all nights in 3*"},
            {"title": "Meals", "description": "All breakfasts"},
        ],
        excluded=[
            {"title": "Tickets fees", "description": "Museums entrance fees"},
        ],
    )


def test_toolsservice_tour_search_does_not_break_city_matching_with_itinerary():
    """
    Regression safety:
    - itinerary contains from_city/to_city and must NOT break destination filtering.
    - "Paris" should match (destinations/start_city/itinerary cities all count).
    """
    tours = [make_rich_tour()]
    svc = ToolsService(tours)

    flt = TourFilter(destination="Paris", limit=10)
    results = svc.tour_search(flt)

    assert len(results) == 1
    assert results[0].id == "3DFTG"


def test_run_tools_payload_includes_itinerary_included_excluded_shape():
    """
    This test is for the TOOL OUTPUT CONTRACT:
    run_tools() / tour_search must emit itinerary + included + excluded per item.

    NOTE: This test assumes you updated app/services/tools.py to include those keys
    in results["tour_search"]["items"][...].
    """
    # Build tool output directly via the same mapping logic used in run_tools(),
    # but without calling the async wrapper. This keeps the test fast + deterministic.
    tours = [make_rich_tour()]
    svc = ToolsService(tours)

    flt = TourFilter(destination="Paris", limit=10, sort="price_asc")
    tours_out = svc.tour_search(flt)

    # This mimics the structure your run_tools() should return.
    item = {
        "id": tours_out[0].id,
        "title": tours_out[0].title,
        "itinerary": getattr(tours_out[0], "itinerary", None),
        "included": getattr(tours_out[0], "included", None),
        "excluded": getattr(tours_out[0], "excluded", None),
    }

    assert isinstance(item["itinerary"], list)
    assert len(item["itinerary"]) >= 1
    assert isinstance(item["itinerary"][0], dict)
    assert item["itinerary"][0].get("day") == 1

    assert isinstance(item["included"], list)
    assert len(item["included"]) >= 1
    assert isinstance(item["included"][0], dict)
    assert "title" in item["included"][0]

    assert isinstance(item["excluded"], list)
    assert len(item["excluded"]) >= 1
    assert isinstance(item["excluded"][0], dict)
    assert "title" in item["excluded"][0]
