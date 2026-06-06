# pyright: reportGeneralTypeIssues=false
from __future__ import annotations

from enum import Enum
from typing import Any

from pydantic import (
    AliasChoices,
    BaseModel,
    ConfigDict,
    Field,
    field_validator,
    model_validator,
)


# ---------- Small, stable enums (do NOT over-enforce domain values early) ----------

class TourSort(str, Enum):
    name_asc = "name_asc"
    name_desc = "name_desc"
    price_asc = "price_asc"
    price_desc = "price_desc"


# ---------- Core Structured Truth Model ----------

class Tour(BaseModel):
    """
    Canonical tour record for the whole backend.

    Key design goals:
    - Stable contract for /tours + tools.
    - Backward-compatible ingestion via AliasChoices.
    - Normalized fields (lists are always lists; price is always float).
    - No business logic (no pricing totals, refunds, etc).
    """

    model_config = ConfigDict(
        extra="forbid",        # strict contract; fail fast if JSON drifts
        frozen=True,           # immutable => safer, hashable-ish, fewer side effects
        validate_assignment=False,
        str_strip_whitespace=True,
    )

    # Identity
    id: str = Field(min_length=1, max_length=128)
    slug: str | None = Field(default=None, min_length=1, max_length=160)

    # Display
    title: str = Field(
        validation_alias=AliasChoices("title", "name"),
        min_length=1,
        max_length=200,
        description="Public tour title (canonical). Accepts legacy 'name'.",
    )

    # Locations / categorization
    destinations: list[str] = Field(
        default_factory=list,
        validation_alias=AliasChoices("destinations", "destination"),
        description="Canonical list of destinations. Accepts legacy single 'destination'.",
    )

    trip_type: str | None = Field(
        default=None,
        min_length=1,
        max_length=64,
        description="Structured category: e.g. Family / Private / Large Group.",
    )

    travel_style: list[str] = Field(
        default_factory=list,
        validation_alias=AliasChoices("travel_style", "travelStyle", "style"),
        description="Canonical list. Accepts legacy string or list.",
    )

    # Pricing (structured truth)
    currency: str = Field(default="EUR", pattern=r"^[A-Z]{3}$")
    price_per_person: float = Field(
        validation_alias=AliasChoices("price_per_person", "pricePerPerson", "price"),
        ge=0,
        description="Canonical numeric price per traveler. Accepts legacy 'price'.",
    )

    # Optional structured attributes (safe defaults)
    duration_days: int | None = Field(default=None, ge=1, le=365)
    max_group_size: int | None = Field(default=None, ge=1, le=500)

    # Narrative pointers (optional): keep as references only (RAG ingests text elsewhere)
    summary: str | None = Field(default=None, max_length=4000)

    tags: list[str] = Field(default_factory=list)

    # ---- Narrative content (from JSON, safe for assistant use) ----
    overview: str | None = Field(default=None, max_length=8000)
    highlights: list[str] = Field(default_factory=list)
    itinerary: list[dict[str, Any]] = Field(default_factory=list)
    included: list[dict[str, Any]] = Field(default_factory=list)
    excluded: list[dict[str, Any]] = Field(default_factory=list)


    # ---- Meta / constraints ----
    age_range: str | None = Field(default=None, max_length=64)
    service_level: str | None = Field(default=None, max_length=64)

    # ---- Geo / operator ----
    start_city: str | None = Field(default=None, max_length=128)
    end_city: str | None = Field(default=None, max_length=128)
    operator: str | None = Field(default=None, max_length=128)

    # ✅ new: resolved countries (do NOT replace cities/destinations)
    start_country: str | None = Field(default=None, max_length=128)
    end_country: str | None = Field(default=None, max_length=128)
    destination_countries: list[str] = Field(default_factory=list)


    @field_validator("destination_countries", mode="before")
    @classmethod
    def _countries_to_list(cls, v: Any) -> list[str]:
        if v is None:
            return []
        if isinstance(v, str):
            return [v]
        if isinstance(v, list):
            return [str(x) for x in v if str(x).strip()]
        raise TypeError("destination_countries must be a string or list of strings")

    @field_validator("destinations", mode="before")
    @classmethod
    def _destinations_to_list(cls, v: Any) -> list[str]:
        if v is None:
            return []
        if isinstance(v, str):
            return [v]
        if isinstance(v, list):
            return [str(x) for x in v if str(x).strip()]
        raise TypeError("destinations must be a string or list of strings")

    @field_validator("travel_style", mode="before")
    @classmethod
    def _style_to_list(cls, v: Any) -> list[str]:
        if v is None:
            return []
        if isinstance(v, str):
            return [v]
        if isinstance(v, list):
            return [str(x) for x in v if str(x).strip()]
        raise TypeError("travel_style must be a string or list of strings")

    @field_validator("highlights", mode="before")
    @classmethod
    def _listify_strings(cls, v: Any) -> list[str]:
        if v is None:
            return []
        if isinstance(v, str):
            return [v]
        if isinstance(v, list):
            out: list[str] = []
            for x in v:
                if isinstance(x, str) and x.strip():
                    out.append(x.strip())
            return out
        raise TypeError("Expected string or list of strings")

    @field_validator("included", "excluded", mode="before")
    @classmethod
    def _listify_kv_items(cls, v: Any) -> list[dict[str, Any]]:
        if v is None:
            return []
        if isinstance(v, dict):
            return [dict(v)]
        if isinstance(v, list):
            out: list[dict[str, Any]] = []
            for x in v:
                if isinstance(x, dict) and x:
                    out.append(dict(x))
            return out
        raise TypeError("included/excluded must be a dict or list of dicts")



    @model_validator(mode="after")
    def _basic_sanity(self) -> "Tour":
        # Ensure destinations are unique but preserve order (simple + deterministic)
        if self.destinations:
            seen: set[str] = set()
            deduped: list[str] = []
            for d in self.destinations:
                ds = d.strip()
                if not ds:
                    continue
                key = ds.casefold()
                if key in seen:
                    continue
                seen.add(key)
                deduped.append(ds)
            object.__setattr__(self, "destinations", deduped)  # frozen model
        return self


class TourFilter(BaseModel):
    """
    Input contract for deterministic tour search/filtering.
    This is used by:
    - GET /tours query params mapping
    - services/tools.py tour_search(...)
    """

    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)

    destination: str | None = Field(default=None, min_length=1, max_length=64)
    trip_type: str | None = Field(default=None, min_length=1, max_length=64)
    travel_style: str | None = Field(default=None, min_length=1, max_length=64)
    q: str | None = Field(default=None, max_length=200)

    min_price: float | None = Field(default=None, ge=0)
    max_price: float | None = Field(default=None, ge=0)

    sort: TourSort = Field(default=TourSort.name_asc)
    limit: int = Field(default=50, ge=1, le=200)
    offset: int = Field(default=0, ge=0)

    @model_validator(mode="after")
    def _range_checks(self) -> "TourFilter":
        if self.min_price is not None and self.max_price is not None:
            if self.min_price > self.max_price:
                raise ValueError("min_price cannot be greater than max_price")
        return self
