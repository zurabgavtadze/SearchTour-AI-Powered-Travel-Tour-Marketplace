# backend/tests/test_city_only_queries.py
from __future__ import annotations

from pathlib import Path

import pytest

from app.services import router as router_svc
from app.schemas.plan import Intent
from app.services.sources import JsonDirTourRepository
from app.services.tools import run_tools


def _repo_root() -> Path:
    # tests/ -> backend/ -> repo root
    return Path(__file__).resolve().parents[2]


def test_router_city_only_triggers_tools() -> None:
    decision = router_svc.route("Paris")

    assert decision.intent == Intent.other
    assert decision.needs_tools is True
    # needs_rag may be True in your design; don't overconstrain unless you want to lock it:
    assert decision.needs_rag is True


@pytest.mark.asyncio
async def test_run_tools_city_only_returns_tours() -> None:
    tours_dir = _repo_root() / "frontend" / "content" / "tours"
    repo = JsonDirTourRepository(tours_dir)

    # settings=None prevents GeoResolver usage from trying to init / network
    results = await run_tools(question="Paris", tour_repo=repo, settings=None)

    assert "tour_search" in results
    ts = results["tour_search"]
    assert ts["count"] >= 1

    # Optional: ensure at least one returned tour actually mentions Paris somewhere useful
    assert any(
        "paris" in " ".join(map(str, item.get("destinations", []))).lower()
        or "paris" in str(item.get("start_city", "")).lower()
        or "paris" in str(item.get("end_city", "")).lower()
        for item in ts.get("items", [])
    )
