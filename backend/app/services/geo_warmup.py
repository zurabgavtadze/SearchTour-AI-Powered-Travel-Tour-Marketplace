from __future__ import annotations

import asyncio
import logging
from typing import Iterable

from app.schemas.tour import Tour
from app.services.geo import GeoResolver, GeoError
from app.settings import Settings

logger = logging.getLogger("searchtour.geo_warmup")


async def warm_city_country_cache(*, settings: Settings, tours: Iterable[Tour]) -> None:
    """
    Warm the Mapbox geocode cache for all unique cities in the tours dataset.

    - Runs on startup.
    - Uses threads because GeoResolver uses sync httpx under the hood.
    - Concurrency-limited to avoid spiky startup.
    """
    cities: set[str] = set()
    for t in tours:
        for c in _iter_tour_cities(t):
            cities.add(c)


    if not cities:
        logger.info("geo_warmup_no_cities")
        return

    try:
        resolver = GeoResolver(settings)
    except GeoError as exc:
        logger.warning("geo_warmup_disabled err=%r", exc)
        return

    sem = asyncio.Semaphore(int(getattr(settings, "geo_warm_concurrency", 6)))

    async def resolve_one(city: str) -> None:
        async with sem:
            try:
                # run sync call in a worker thread
                resolved_country: str | None
                resolved_country = await asyncio.to_thread(resolver.city_to_country, city)
                logger.debug("geo_warmup city=%s country=%s", city, resolved_country)
            except Exception as exc:
                # Don't kill startup because one city is ambiguous/bad
                logger.debug("geo_warmup_failed city=%s err=%r", city, exc)

    await asyncio.gather(*(resolve_one(city) for city in sorted(cities)))
    logger.info("geo_warmup_done cities=%d", len(cities))


def _iter_tour_cities(t: Tour) -> list[str]:
    out: list[str] = []

    for dest in (t.destinations or []):
        if isinstance(dest, str) and dest.strip():
            out.append(dest.strip())

    for city_opt in (t.start_city, t.end_city):
        if isinstance(city_opt, str) and city_opt.strip():
            out.append(city_opt.strip())


    itin = getattr(t, "itinerary", None) or []
    if isinstance(itin, list):
        for day in itin:
            if not isinstance(day, dict):
                continue
            for key in ("from_city", "to_city"):
                v = day.get(key)
                if isinstance(v, str) and v.strip():
                    out.append(v.strip())

    # stable unique
    seen: set[str] = set()
    uniq: list[str] = []
    for x in out:
        k = x.casefold()
        if k not in seen:
            seen.add(k)
            uniq.append(x)
    return uniq
