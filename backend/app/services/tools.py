from __future__ import annotations

import logging
import re
from dataclasses import dataclass
from datetime import date, timedelta
from decimal import Decimal, ROUND_HALF_UP
from typing import Any, Iterable, Literal, Mapping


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
    # days_before_departure >= threshold => rate
    # ordered high -> low thresholds
    tiers: tuple[tuple[int, Decimal], ...] = (
        (30, Decimal("0.90")),
        (15, Decimal("0.50")),
        (8,  Decimal("0.25")),
        (0,  Decimal("0.00")),
    )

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

        # If user cancels after departure date => 0 refund
        if days_before < 0:
            refund_rate = Decimal("0.00")
        else:
            refund_rate = Decimal("0.00")
            for min_days, rate in self._refund.tiers:
                if days_before >= min_days:
                    refund_rate = rate
                    break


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
            tours = [t for t in tours if any(c.casefold() == want for c in _iter_tour_cities(t))]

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

def _iter_tour_cities(t: Tour) -> list[str]:
    """
    Cities we consider when user searches by a city:
    - destinations (list)
    - start_city/end_city
    - itinerary day dicts: from_city/to_city
    """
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

    seen: set[str] = set()
    uniq: list[str] = []
    for c in out:
        k = c.casefold()
        if k not in seen:
            seen.add(k)
            uniq.append(c)

    return uniq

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

    # Ignore tour IDs like "tour 5DCAT"
    if re.search(r"\btour\s+[A-Z0-9]{4,10}\b", q, re.I):
        return None

    m = re.search(r"\bto\s+([A-Z][a-zA-Z\-]+)\b", q)
    if m:
        return m.group(1)

    m = re.search(r"\bin\s+([A-Z][a-zA-Z\-]+)\b", q)
    if m:
        return m.group(1)

    m = re.search(r"\b([A-Z][a-zA-Z\-]+)\s+tours?\b", q)
    if m:
        return m.group(1)
    
    # ✅ NEW: if user just writes "Paris" or "Rome"
    # treat it as destination (simple + deterministic)
    simple = q.strip()
    if re.fullmatch(r"[A-Za-z][A-Za-z\-\s]{1,40}", simple) and " " not in simple:
        return simple


    return None

def _looks_like_country(name: str) -> bool:
    # very simple heuristic: countries often have > 1 word or are in a known list
    # keep it deterministic and cheap
    n = name.casefold().strip()
    if " " in n:
        return True
    return n in {
        "france", "italy", "spain", "germany", "portugal", "greece",
        "turkey", "usa", "united states", "uk", "united kingdom",
        "georgia", "armenia", "azerbaijan",
    }

# -------------------------
# NEW: trip_type + travel_style extraction
# -------------------------

_TRIP_TYPE_MAP = {
    "small group": "Small Group",
    "small-group": "Small Group",
    "family": "Family",
    "family-friendly": "Family",
    "private": "Private",
    "large group": "Large Group",
    "large-group": "Large Group",
}

_TRAVEL_STYLE_MAP = {
    "adventure": "Adventure",
    "active": "Active",
    "classic": "Classic",
    "relaxed": "Relaxed",
    "leisure": "Relaxed",
    "cultural": "Cultural",
    "heritage": "Cultural",
    "food": "Food & Wine",
    "wine": "Food & Wine",
}


def _extract_trip_type(question: str) -> str | None:
    q = (question or "").casefold()
    for key, value in _TRIP_TYPE_MAP.items():
        if key in q:
            return value
    return None


def _extract_travel_style(question: str) -> str | None:
    q = (question or "").casefold()
    for key, value in _TRAVEL_STYLE_MAP.items():
        if key in q:
            return value
    return None

_PRICE_Q_RE = re.compile(r"\b(price|total|cost|how much)\b", re.I)

def _is_price_question(q: str) -> bool:
    return bool(_PRICE_Q_RE.search(q or ""))

def _extract_travelers(q: str) -> int | None:
    # "for 4 people", "4 travelers", "for 2 persons"
    m = re.search(r"\bfor\s+(\d{1,3})\s+(people|persons|travelers|travellers)\b", q, re.I)
    if m:
        return int(m.group(1))
    m = re.search(r"\b(\d{1,3})\s+(people|persons|travelers|travellers)\b", q, re.I)
    if m:
        return int(m.group(1))
    return None

def _extract_tour_id(question: str, context: Any) -> str | None:
    try:
        tid = getattr(context, "tour_id", None)
        if tid:
            return str(tid)
    except Exception:
        pass

    m = re.search(r"\btour\s+([A-Z0-9]{4,10})\b", question, re.I)
    if m:
        return m.group(1).upper()

    return None



# -------------------------
# NEW: refund helpers
# -------------------------


def _extract_paid_amount(q: str) -> str | None:
    # "paid 1000", "paid 1000 EUR", "amount paid is 500"
    m = re.search(r"\bpaid\s+(\d+(?:[.,]\d+)?)\b", q, re.I)
    if m:
        return m.group(1).replace(",", ".")
    m = re.search(r"\bamount\s+paid\s+(?:is\s+)?(\d+(?:[.,]\d+)?)\b", q, re.I)
    if m:
        return m.group(1).replace(",", ".")
    return None

def _extract_days_before_departure(q: str) -> int | None:
    # "10 days before departure"
    m = re.search(r"\b(\d{1,3})\s+days?\s+before\s+departure\b", q, re.I)
    if m:
        return int(m.group(1))
    return None

async def run_tools(
    *,
    question: str,
    context: Any = None,
    tour_repo: Any,
    settings: Any = None,
) -> dict[str, Any]:
    tours: list[Tour] = list(tour_repo.all())
    svc = ToolsService(tours)

    results: dict[str, Any] = {}
    logger.info("run_tools_called question=%r", question)


    # -------------------------
    # NEW: price_quote tool
    # -------------------------
    if _is_price_question(question):
        tour_id = _extract_tour_id(question, context)
        travelers = _extract_travelers(question) or 1

        if tour_id:
            try:
                quote = svc.price_quote(tour_id=tour_id, travelers=travelers)
                results["price_quote"] = quote.model_dump(mode="json")
                return results  # ✅ IMPORTANT: don't also run tour_search for price questions
            except ToolError as exc:
                results["price_quote"] = {
                    "error": {"code": exc.code, "message": exc.message, "details": exc.details},
                }
                return results  # ✅ deterministic error back, still skip tour_search

   
    # NEW: refund_calc tool (trigger only when inputs exist)
    tour_id = _extract_tour_id(question, context)
    paid_amount = _extract_paid_amount(question)
    days_before = _extract_days_before_departure(question)

    if tour_id and paid_amount and days_before is not None:
        cancel_date = date.today()
        departure_date = cancel_date + timedelta(days=days_before)

        try:
            refund = svc.refund_calc(
                tour_id=tour_id,
                cancel_date=cancel_date,
                departure_date=departure_date,
                paid_amount=paid_amount,
            )
            results["refund_calc"] = refund.model_dump(mode="json")
            return results
        except ToolError as exc:
            results["refund_calc"] = {
                "error": {"code": exc.code, "message": exc.message, "details": exc.details},
            }
            return results

    # -------------------------
    # tour_search (always fallback if price/refund didn't return)
    # -------------------------
    destination = _guess_destination(question)
    trip_type = _extract_trip_type(question)
    travel_style = _extract_travel_style(question)

    base_flt = TourFilter(
        destination=None,  # country handled later via geo
        trip_type=trip_type,
        travel_style=travel_style,
        q=question,
        limit=10,
        offset=0,
        sort="price_asc",
    )
    base_results = svc.tour_search(base_flt)

    matched_tour_ids: set[str] = set()
    matched_cities_by_tour_id: dict[str, list[str]] = {}
    city_country_cache: dict[str, str | None] = {}

    geo: GeoResolver | None = None
    if destination and settings is not None:
        try:
            geo = GeoResolver(settings)
        except Exception as exc:
            logger.warning("geo_init_failed err=%r", exc)
            geo = None

    match_mode: Literal["country", "city", "none"] = "none"

    if destination and geo is not None and _looks_like_country(destination):
        for t in base_results:
            for city in _iter_tour_cities(t):
                cached_country = city_country_cache.get(city)

                # if already tried and got None => skip
                if cached_country is None and city in city_country_cache:
                    continue

                resolved_country: str | None = cached_country
                if resolved_country is None:
                    try:
                        resolved_country = geo.city_to_country(city)  # str | None
                    except Exception:
                        city_country_cache[city] = None
                        continue
                    city_country_cache[city] = resolved_country

                if resolved_country is not None and resolved_country.casefold() == destination.casefold():
                    matched_tour_ids.add(t.id)
                    matched_cities_by_tour_id.setdefault(t.id, []).append(city)

    if destination and matched_tour_ids:
        tours_out = [t for t in base_results if t.id in matched_tour_ids]
        match_mode = "country"
    elif destination:
        city_flt = TourFilter(
            destination=destination,
            trip_type=trip_type,
            travel_style=travel_style,
            q=question,
            limit=10,
            offset=0,
            sort="price_asc",
        )
        tours_out = svc.tour_search(city_flt)
        match_mode = "city"
    else:
        tours_out = base_results
        match_mode = "none"


    results["tour_search"] = {
        "destination": destination,
        "match_mode": match_mode,
        "matched_cities_by_tour_id": matched_cities_by_tour_id,
        "count": len(tours_out),
        "items": [
            {
                "id": t.id,
                "title": t.title,
                "slug": t.slug,
                "destinations": t.destinations,
                "start_city": getattr(t, "start_city", None),
                "end_city": getattr(t, "end_city", None),
                "trip_type": getattr(t, "trip_type", None),
                "travel_style": list(getattr(t, "travel_style", []) or []),
                "overview": getattr(t, "overview", None),
                "highlights": list(getattr(t, "highlights", []) or []),
                "operator": getattr(t, "operator", None),
                "price_per_person": t.price_per_person,
                "currency": t.currency,
                "duration_days": t.duration_days,
                "age_range": getattr(t, "age_range", None),
                "service_level": getattr(t, "service_level", None),

                # ✅ new rich fields (pure truth from Tour JSON)
                "itinerary": list(getattr(t, "itinerary", []) or []),
                "included": list(getattr(t, "included", []) or []),
                "excluded": list(getattr(t, "excluded", []) or []),

                "max_group_size": getattr(t, "max_group_size", None),

            }
            for t in tours_out
        ],
    }
    return results
