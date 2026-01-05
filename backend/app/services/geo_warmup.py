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
        for c in t.destinations:
            c = (c or "").strip()
            if c:
                cities.add(c)

    if not cities:
        logger.info("geo_warmup_no_cities")
        return

    try:
        geo = GeoResolver(settings)
    except GeoError as exc:
        logger.warning("geo_warmup_disabled err=%r", exc)
        return

    sem = asyncio.Semaphore(int(getattr(settings, "geo_warm_concurrency", 6)))

    async def resolve_one(city: str) -> None:
        async with sem:
            try:
                # run sync call in a worker thread
                country = await asyncio.to_thread(geo.city_to_country, city)
                logger.debug("geo_warmup city=%s country=%s", city, country)
            except Exception as exc:
                # Don't kill startup because one city is ambiguous/bad
                logger.debug("geo_warmup_failed city=%s err=%r", city, exc)

    await asyncio.gather(*(resolve_one(city) for city in sorted(cities)))
    logger.info("geo_warmup_done cities=%d", len(cities))
