from __future__ import annotations

import logging
import time
import uuid
from dataclasses import dataclass
from typing import Final, Literal, Sequence

from fastapi import APIRouter, Depends, HTTPException, Query, Request, Response, status
from pydantic import BaseModel, Field

from app.observability.rate_limit import rate_limit_read
from app.schemas.tour import Tour
from app.services import sources as sources_svc
from app.settings import Settings, get_settings

logger = logging.getLogger("searchtour.api.tours")
router = APIRouter(tags=["tours"])

X_REQUEST_ID: Final[str] = "x-request-id"


@dataclass(frozen=True, slots=True)
class RequestContext:
    request_id: str
    client_host: str | None


def _ctx(request: Request) -> RequestContext:
    rid = (request.headers.get(X_REQUEST_ID) or "").strip() or uuid.uuid4().hex
    host = request.client.host if request.client else None
    return RequestContext(request_id=rid, client_host=host)


def _now_ms() -> int:
    return time.perf_counter_ns() // 1_000_000


SortKey = Literal["price_asc", "price_desc", "name_asc", "name_desc"]


class ToursListResponse(BaseModel):
    items: list[Tour]
    total: int
    limit: int = Field(ge=1, le=200)
    offset: int = Field(ge=0)


def _norm(s: str) -> str:
    return s.strip().casefold()


def _matches_query(tour: Tour, q: str) -> bool:
    qq = _norm(q)

    # Tour schema in your project uses title + destinations (list)
    title = getattr(tour, "title", "") or ""
    slug = getattr(tour, "slug", "") or ""
    destinations = getattr(tour, "destinations", None) or []
    trip_type = getattr(tour, "trip_type", "") or ""
    travel_style = getattr(tour, "travel_style", None) or []

    hay = " ".join(
        [
            title,
            slug,
            " ".join(destinations),
            trip_type,
            " ".join(travel_style),
        ]
    )
    return qq in _norm(hay)


def _filter_tours(
    tours: Sequence[Tour],
    *,
    destination: str | None,
    trip_type: str | None,
    travel_style: str | None,
    min_price: float | None,
    max_price: float | None,
    q: str | None,
) -> list[Tour]:
    dest_norm = _norm(destination) if destination else None
    trip_norm = _norm(trip_type) if trip_type else None
    style_norm = _norm(travel_style) if travel_style else None
    q_norm = (q or "").strip()

    out: list[Tour] = []
    for t in tours:
        if dest_norm:
            dlist = [_norm(x) for x in (getattr(t, "destinations", None) or [])]
            if dest_norm not in dlist:
                continue


        if trip_norm and _norm(t.trip_type or "") != trip_norm:
            continue

        if style_norm:
            styles = [_norm(x) for x in (t.travel_style or [])]
            if style_norm not in styles:
                continue

        p = float(t.price_per_person) if t.price_per_person is not None else None
        if min_price is not None and p is not None and p < min_price:
            continue
        if max_price is not None and p is not None and p > max_price:
            continue

        if q_norm and not _matches_query(t, q_norm):
            continue

        out.append(t)

    return out


def _sort_tours(tours: list[Tour], sort: SortKey) -> list[Tour]:
    def price_key(t: Tour) -> float:
        return float(t.price_per_person) if t.price_per_person is not None else float("inf")

    def name_key(t: Tour) -> str:
        title = getattr(t, "title", "") or ""
        return _norm(title)

    if sort == "price_asc":
        return sorted(tours, key=price_key)
    if sort == "price_desc":
        return sorted(tours, key=price_key, reverse=True)
    if sort == "name_desc":
        return sorted(tours, key=name_key, reverse=True)
    return sorted(tours, key=name_key)


@router.get(
    "/tours",
    response_model=ToursListResponse,
    status_code=status.HTTP_200_OK,
    dependencies=[Depends(rate_limit_read)],
)
async def list_tours(
    request: Request,
    response: Response,
    settings: Settings = Depends(get_settings),
    destination: str | None = Query(default=None),
    trip_type: str | None = Query(default=None),
    travel_style: str | None = Query(default=None),
    min_price: float | None = Query(default=None, ge=0),
    max_price: float | None = Query(default=None, ge=0),
    q: str | None = Query(default=None),
    sort: SortKey = Query(default="name_asc"),
    limit: int = Query(default=50, ge=1, le=200),
    offset: int = Query(default=0, ge=0),
) -> ToursListResponse:
    ctx = _ctx(request)
    response.headers[X_REQUEST_ID] = ctx.request_id

    t0 = _now_ms()
    try:
        repo = await sources_svc.get_tour_repo(settings)
        tours = repo.all()
    except Exception as exc:
        logger.exception("request_id=%s tours_load_failed err=%r", ctx.request_id, exc)
        raise HTTPException(status_code=500, detail="Failed to load tours data.") from exc

    filtered = _filter_tours(
        tours,
        destination=destination,
        trip_type=trip_type,
        travel_style=travel_style,
        min_price=min_price,
        max_price=max_price,
        q=q,
    )
    filtered = _sort_tours(filtered, sort)

    total = len(filtered)
    page = filtered[offset : offset + limit]

    logger.info(
        "request_id=%s list_tours_ok total=%d returned=%d ms=%d",
        ctx.request_id,
        total,
        len(page),
        _now_ms() - t0,
    )
    return ToursListResponse(items=list(page), total=total, limit=limit, offset=offset)


@router.get(
    "/tours/{tour_id}",
    response_model=Tour,
    status_code=status.HTTP_200_OK,
    dependencies=[Depends(rate_limit_read)],
)
async def get_tour(
    tour_id: str,
    request: Request,
    response: Response,
    settings: Settings = Depends(get_settings),
) -> Tour:
    ctx = _ctx(request)
    response.headers[X_REQUEST_ID] = ctx.request_id

    repo = await sources_svc.get_tour_repo(settings)
    tour = repo.get(tour_id)
    if tour is None:
        raise HTTPException(status_code=404, detail=f"Tour not found: {tour_id}")
    return tour
