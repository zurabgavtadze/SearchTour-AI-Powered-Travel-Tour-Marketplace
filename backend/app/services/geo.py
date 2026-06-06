from __future__ import annotations

from functools import lru_cache
from typing import Optional, Mapping, cast


import httpx

from app.settings import Settings


class GeoError(RuntimeError):
    pass


# Cache across resolver instances, keyed by (token, city).
@lru_cache(maxsize=2048)
def _mapbox_city_to_country(token: str, city: str) -> Optional[str]:
    city = city.strip()
    if not city:
        return None

    url = f"https://api.mapbox.com/geocoding/v5/mapbox.places/{city}.json"
    params = cast(
        Mapping[str, str | int | float | bool | None],
        {
            "access_token": token,
            # Cities might appear as "place" or "locality" depending on the region/data.
            "types": "place,locality",
            "limit": 5,
            "language": "en",
            "autocomplete": "false",
        },
    )


    try:
        r = httpx.get(url, params=params, timeout=5.0)
    except httpx.HTTPError as exc:
        raise GeoError(f"Mapbox request failed: {exc!r}") from exc

    if r.status_code != 200:
        # Keep it deterministic and debuggable
        raise GeoError(f"Mapbox error status={r.status_code} body={r.text[:200]!r}")

    data = r.json()
    features = data.get("features") or []
    if not features:
        return None

    # Pick the first feature that actually contains a country in context.
    for feat in features:
        for ctx in feat.get("context", []) or []:
            ctx_id = (ctx.get("id") or "")
            if ctx_id.startswith("country."):
                return (ctx.get("text") or None)

    return None


class GeoResolver:
    """
    Resolves city → country using Mapbox Geocoding API.
    Deterministic-ish and cached.
    """

    def __init__(self, settings: Settings) -> None:
        token = getattr(settings, "mapbox_access_token", None)
        if not token:
            raise GeoError("MAPBOX_ACCESS_TOKEN is not configured")
        self._token = token

    def city_to_country(self, city: str) -> Optional[str]:
        return _mapbox_city_to_country(self._token, city)
