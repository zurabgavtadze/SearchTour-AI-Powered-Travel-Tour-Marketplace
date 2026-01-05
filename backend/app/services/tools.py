from __future__ import annotations

import logging
import re
from dataclasses import dataclass
from datetime import date
from decimal import Decimal, ROUND_HALF_UP
from typing import Any, Iterable, Mapping

from pydantic import BaseModel, ConfigDict, Field, PositiveInt

from app.schemas.tour import Tour, TourFilter
from app.services.geo import GeoResolver

logger = logging.getLogger("searchtour.tools")


# -----------------------------
# Errors (tool-layer, not HTTP)
# -----------------------------
class ToolError(Exception):
    """A deterministic business-logic error (convert to HTTP 400 in the API layer)."""

    def __init__(self, code: str, message: str, details: Mapping[str, Any] | None = None) -> None:
        super().__init__(message)
        self.code = code
        self.message = message
        self.details = dict(details or {})


# -----------------------------
# Money + tool outputs
# -----------------------------
_MONEY_Q = Decimal("0.01")


def _to_decimal(value: int | float | str | Decimal) -> Decimal:
    # Convert safely; avoid float surprises by string-casting floats.
    if isinstance(value, Decimal):
        return value
    if isinstance(value, float):
        return Decimal(str(value))
    return Decimal(value)


def _money(value: Decimal) -> Decimal:
    return value.quantize(_MONEY_Q, rounding=ROUND_HALF_UP)


class Money(BaseModel):
    model_config = ConfigDict(frozen=True)

    amount: Decimal = Field(..., description="Monetary amount (quantized to 0.01).")
    currency: str = Field(..., min_length=3, max_length=8, description="ISO-like currency code, e.g. EUR.")

    @classmethod
    def of(cls, amount: int | float | str | Decimal, currency: str) -> "Money":
        return cls(amount=_money(_to_decimal(amount)), currency=currency.upper())


class QuoteResult(BaseModel):
    """Output of price_quote (structured truth)."""

    model_config = ConfigDict(frozen=True)

    tour_id: str
    travelers: PositiveInt

    unit_price: Money
    subtotal: Money

    discount_rate: Decimal = Field(Decimal("0"), ge=0, le=1)
    discount_amount: Money
    total: Money


class RefundResult(BaseModel):
    """Output of refund_calc (structured truth)."""

    model_config = ConfigDict(frozen=True)

    tour_id: str
    paid_amount: Money

    days_before_departure: int = Field(..., description="departure_date - cancel_date (days)")
    refund_rate: Decimal = Field(..., ge=0, le=1)

    refundable_amount: Money
    non_refundable_amount: Money


# Optional: explicit input schemas (nice for future tool-calling / validation)
class PriceQuoteInput(BaseModel):
    tour_id: str
    travelers: PositiveInt


class RefundCalcInput(BaseModel):
    tour_id: str
    cancel_date: date
    departure_date: date
    paid_amount: Decimal


# -----------------------------
# Policies (configurable)
# -----------------------------
@dataclass(frozen=True, slots=True)
class PricingPolicy:
    """Group discount only (simple + deterministic)."""

    group_discount_min_travelers: int = 6
    group_discount_rate: Decimal = Decimal("0.10")  # 10%


@dataclass(frozen=True, slots=True)
class RefundPolicy:
    """
    Simple, deterministic cancellation policy:
    - full refund if cancel >= full_refund_days_before_departure
    - partial refund if cancel >= partial_refund_days_before_departure
    - otherwise no refund
    """

    full_refund_days_before_departure: int = 30
    partial_refund_days_before_departure: int = 7
    partial_refund_rate: Decimal = Decimal("0.50")  # 50%


# -----------------------------
# Main tool service
# -----------------------------
class ToolsService:
    """
    Deterministic tools over structured truth (Tour JSON loaded into Tour models).

    Design goals:
    - no I/O inside tools (load tours elsewhere, inject here)
    - pure + testable
    - raises ToolError (API layer maps to HTTP)
    """

    def __init__(
        self,
        tours: Iterable[Tour],
        *,
        pricing_policy: PricingPolicy | None = None,
        refund_policy: RefundPolicy | None = None,
        default_currency: str = "EUR",
    ) -> None:
        self._tours_by_id: dict[str, Tour] = {t.id: t for t in tours}
        self._pricing = pricing_policy or PricingPolicy()
        self._refund = refund_policy or RefundPolicy()
        self._default_currency = default_currency.upper()

    # ---------
    # Helpers
    # ---------
    def _get_tour(self, tour_id: str) -> Tour:
        tour = self._tours_by_id.get(tour_id)
        if not tour:
            raise ToolError("tour_not_found", f"Tour not found: {tour_id}", {"tour_id": tour_id})
        return tour

    def _tour_currency(self, tour: Tour) -> str:
        cur = (tour.currency or self._default_currency).upper()
        return cur

    # --------------------
    # Tool: price_quote()
    # --------------------
    def price_quote(self, tour_id: str, travelers: int) -> QuoteResult:
        if travelers <= 0:
            raise ToolError(
                "invalid_travelers", "travelers must be a positive integer", {"travelers": travelers}
            )

        tour = self._get_tour(tour_id)

        if tour.max_group_size is not None and travelers > tour.max_group_size:
            raise ToolError(
                "group_too_large",
                "Requested travelers exceeds tour max_group_size",
                {"travelers": travelers, "max_group_size": tour.max_group_size},
            )

        currency = self._tour_currency(tour)
        unit = _to_decimal(tour.price_per_person)
        subtotal = unit * _to_decimal(travelers)

        discount_rate = Decimal("0")
        if travelers >= self._pricing.group_discount_min_travelers:
            discount_rate = self._pricing.group_discount_rate

        discount_amount = subtotal * discount_rate
        total = subtotal - discount_amount

        return QuoteResult(
            tour_id=tour.id,
            travelers=travelers,
            unit_price=Money.of(unit, currency),
            subtotal=Money.of(subtotal, currency),
            discount_rate=discount_rate,
            discount_amount=Money.of(discount_amount, currency),
            total=Money.of(total, currency),
        )

    # --------------------
    # Tool: refund_calc()
    # --------------------
    def refund_calc(
        self,
        tour_id: str,
        cancel_date: date,
        departure_date: date,
        paid_amount: int | float | str | Decimal,
    ) -> RefundResult:
        tour = self._get_tour(tour_id)
        currency = self._tour_currency(tour)

        paid = _to_decimal(paid_amount)
        if paid < 0:
            raise ToolError("invalid_paid_amount", "paid_amount must be >= 0", {"paid_amount": str(paid)})

        days_before = (departure_date - cancel_date).days

        # If user cancels after departure date, deterministic answer: 0 refund.
        if days_before < 0:
            refund_rate = Decimal("0")
        elif days_before >= self._refund.full_refund_days_before_departure:
            refund_rate = Decimal("1")
        elif days_before >= self._refund.partial_refund_days_before_departure:
            refund_rate = self._refund.partial_refund_rate
        else:
            refund_rate = Decimal("0")

        refundable = paid * refund_rate
        non_refundable = paid - refundable

        return RefundResult(
            tour_id=tour.id,
            paid_amount=Money.of(paid, currency),
            days_before_departure=days_before,
            refund_rate=refund_rate,
            refundable_amount=Money.of(refundable, currency),
            non_refundable_amount=Money.of(non_refundable, currency),
        )

    # --------------------
    # Tool: tour_search()
    # --------------------
    def tour_search(self, flt: TourFilter) -> list[Tour]:
        """
        Deterministic filtering over Tour objects.
        Output is always subset of structured data.
        Compatible with app.schemas.tour.TourFilter.
        """
        tours = list(self._tours_by_id.values())

        # ---- Field filters (deterministic) ----
        if flt.destination:
            want = flt.destination.casefold()
            tours = [t for t in tours if any(d.casefold() == want for d in t.destinations)]

        if flt.trip_type:
            want = flt.trip_type.casefold()
            tours = [t for t in tours if (t.trip_type or "").casefold() == want]

        if flt.travel_style:
            want = flt.travel_style.casefold()
            tours = [t for t in tours if any((s or "").casefold() == want for s in (t.travel_style or []))]

        if flt.min_price is not None:
            mp = _to_decimal(flt.min_price)
            tours = [t for t in tours if _to_decimal(t.price_per_person) >= mp]

        if flt.max_price is not None:
            mp = _to_decimal(flt.max_price)
            tours = [t for t in tours if _to_decimal(t.price_per_person) <= mp]

        # ---- Optional q ranking (deterministic) ----
        if flt.q:
            q_tokens = _tokenize(flt.q)

            def score(t: Tour) -> int:
                hay = " ".join(
                    [
                        t.title,
                        " ".join(t.destinations),
                        t.trip_type or "",
                        " ".join(t.travel_style or []),
                        " ".join(t.tags or []),
                    ]
                )
                hay_tokens = _tokenize(hay)
                return sum(1 for tok in q_tokens if tok in hay_tokens)

            tours.sort(key=score, reverse=True)

        # ---- Sorting ----
        if flt.sort == "price_asc":
            tours.sort(key=lambda t: _to_decimal(t.price_per_person))
        elif flt.sort == "price_desc":
            tours.sort(key=lambda t: _to_decimal(t.price_per_person), reverse=True)
        elif flt.sort == "name_asc":
            tours.sort(key=lambda t: (t.title or "").casefold())
        elif flt.sort == "name_desc":
            tours.sort(key=lambda t: (t.title or "").casefold(), reverse=True)

        # ---- Pagination ----
        offset = int(flt.offset or 0)
        limit = int(flt.limit or 50)
        limit = max(1, min(limit, 200))

        return tours[offset : offset + limit]


def _tokenize(text: str) -> set[str]:
    cleaned = "".join(ch.lower() if ch.isalnum() else " " for ch in text)
    return {tok for tok in cleaned.split() if len(tok) >= 2}


# -----------------------------
# Orchestrator used by /chat
# -----------------------------
def _guess_destination(question: str) -> str | None:
    q = (question or "").strip()
    if not q:
        return None

    m = re.search(r"\bto\s+([A-Z][a-zA-Z\-]+)\b", q)
    if m:
        return m.group(1)

    m = re.search(r"\b([A-Z][a-zA-Z\-]+)\s+tours?\b", q)
    if m:
        return m.group(1)

    return None


async def run_tools(
    *,
    question: str,
    context: Any = None,
    tour_repo: Any,
    settings: Any = None,
) -> dict[str, Any]:
    """
    Deterministic adapter between chat pipeline and ToolsService.

    - Uses GeoResolver to map tour cities -> countries.
    - If user asks for a country (e.g. "Georgia"), we match tours that include
      ANY city located in that country.
    - Otherwise falls back to city matching.
    """
    tours: list[Tour] = list(tour_repo.all())
    svc = ToolsService(tours)

    destination = _guess_destination(question)

    # 1) Base results from deterministic search (NO destination filter here)
    base_flt = TourFilter(
        destination=None,   # IMPORTANT: don't treat "Georgia" as a city
        q=question,
        limit=10,
        offset=0,
        sort="price_asc",
    )
    base_results = svc.tour_search(base_flt)

    matched_tour_ids: set[str] = set()
    matched_cities_by_tour_id: dict[str, list[str]] = {}

    # Request-local cache so we don't call Mapbox repeatedly for the same city
    city_country_cache: dict[str, str | None] = {}

    geo: GeoResolver | None = None
    if destination and settings is not None:
        try:
            geo = GeoResolver(settings)
        except Exception as exc:
            logger.warning("geo_init_failed err=%r", exc)
            geo = None

    # 2) Country match mode (only if geo available + destination extracted)
    if destination and geo is not None:
        for t in base_results:
            for city in t.destinations:
                if city in city_country_cache:
                    country = city_country_cache[city]
                else:
                    try:
                        country = geo.city_to_country(city)
                    except Exception as exc:
                        logger.debug("geo_city_to_country_failed city=%s err=%r", city, exc)
                        city_country_cache[city] = None
                        continue
                    city_country_cache[city] = country

                if country and country.casefold() == destination.casefold():
                    matched_tour_ids.add(t.id)
                    matched_cities_by_tour_id.setdefault(t.id, []).append(city)

    # 3) Final results selection
    if destination and matched_tour_ids:
        results = [t for t in base_results if t.id in matched_tour_ids]
        match_mode = "country"
    elif destination:
        # fallback: maybe destination is a city like "Tbilisi"
        city_flt = TourFilter(
            destination=destination,
            q=question,
            limit=10,
            offset=0,
            sort="price_asc",
        )
        results = svc.tour_search(city_flt)
        match_mode = "city"
    else:
        results = base_results
        match_mode = "none"

    return {
        "tour_search": {
            "destination": destination,
            "match_mode": match_mode,
            "matched_cities_by_tour_id": matched_cities_by_tour_id,
            "count": len(results),
            "items": [
                {
                    "id": t.id,
                    "title": t.title,
                    "slug": t.slug,
                    "destinations": t.destinations,
                    "price_per_person": t.price_per_person,
                    "currency": t.currency,
                    "duration_days": t.duration_days,
                }
                for t in results
            ],
        }
    }
