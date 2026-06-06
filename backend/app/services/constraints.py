# backend/app/services/constraints.py
from __future__ import annotations

import re
from dataclasses import dataclass
from typing import Iterable

from app.schemas.tour import Tour

# ---------- Models ----------

@dataclass(frozen=True, slots=True)
class UserConstraints:
    age: int | None = None
    travelers: int | None = None
    group_type: str | None = None  # e.g. "Small Group", "Family", "Private", "Large Group"


@dataclass(frozen=True, slots=True)
class Exclusion:
    tour_id: str
    reason: str  # short, user-facing, deterministic


@dataclass(frozen=True, slots=True)
class ConstraintResult:
    eligible: list[Tour]
    excluded: list[Exclusion]


# ---------- Extraction ----------

_AGE_PATTERNS: list[re.Pattern[str]] = [
    re.compile(r"\b(\d{1,2})\s*-\s*year\s*-\s*old\b", re.I),       # "13-year-old"
    re.compile(r"\b(\d{1,2})\s*year\s*old\b", re.I),              # "13 year old"
    re.compile(r"\bage\s*(\d{1,2})\b", re.I),                     # "age 13"
    re.compile(r"\bfor\s+a\s+(\d{1,2})\s*year\s*old\b", re.I),    # "for a 13 year old"
]

def extract_constraints(question: str) -> UserConstraints:
    q = question or ""

    age: int | None = None
    for pat in _AGE_PATTERNS:
        m = pat.search(q)
        if m:
            try:
                age = int(m.group(1))
                break
            except ValueError:
                pass

    travelers: int | None = None
    m = re.search(r"\bfor\s+(\d{1,3})\s+(people|persons|travelers|travellers)\b", q, re.I)
    if m:
        travelers = int(m.group(1))

    group_type: str | None = None
    ql = q.casefold()
    # Keep consistent with tools.py maps
    if "small group" in ql or "small-group" in ql:
        group_type = "Small Group"
    elif "family" in ql or "family-friendly" in ql:
        group_type = "Family"
    elif "private" in ql:
        group_type = "Private"
    elif "large group" in ql or "large-group" in ql:
        group_type = "Large Group"

    return UserConstraints(age=age, travelers=travelers, group_type=group_type)


# ---------- Age parsing ----------

def _parse_age_range(age_range: str | None) -> tuple[int | None, int | None]:
    if not age_range:
        return (None, None)

    s = age_range.strip()

    # "+16"
    m = re.search(r"^\s*\+\s*(\d{1,2})\s*$", s)
    if m:
        val = int(m.group(1))
        return (val, None)

    # "16+"
    m = re.search(r"^\s*(\d{1,2})\s*\+\s*$", s)
    if m:
        val = int(m.group(1))
        return (val, None)

    # "12-17" or "12 – 17"
    m = re.search(r"^\s*(\d{1,2})\s*[-–]\s*(\d{1,2})\s*$", s)
    if m:
        lo = int(m.group(1))
        hi = int(m.group(2))
        if lo > hi:
            lo, hi = hi, lo
        return (lo, hi)

    # fallback: single number => treat as min age
    m = re.search(r"\b(\d{1,2})\b", s)
    if m:
        val = int(m.group(1))
        if 0 <= val <= 99:
            return (val, None)

    return (None, None)


# ---------- Core evaluation ----------

def apply_constraints(
    *,
    tours: Iterable[Tour],
    constraints: UserConstraints,
) -> ConstraintResult:
    eligible: list[Tour] = []
    excluded: list[Exclusion] = []

    for t in tours:
        reason = _exclusion_reason(t, constraints)
        if reason is None:
            eligible.append(t)
        else:
            excluded.append(Exclusion(tour_id=t.id, reason=reason))

    return ConstraintResult(eligible=eligible, excluded=excluded)


def _exclusion_reason(tour: Tour, c: UserConstraints) -> str | None:
    # group size constraint (structured truth)
    if c.travelers is not None and tour.max_group_size is not None:
        if c.travelers > tour.max_group_size:
            return f"Max group size is {tour.max_group_size}."

    # group type constraint (structured truth-ish; depends on data quality)
    if c.group_type and tour.trip_type:
        if tour.trip_type.casefold() != c.group_type.casefold():
            return f"Trip type is {tour.trip_type}."

    # age constraint (from structured field age_range)
    if c.age is not None:
        min_age, max_age = _parse_age_range(tour.age_range)
        if min_age is not None and c.age < min_age:
            return f"Minimum age is {min_age}+."
        if max_age is not None and c.age > max_age:
            return f"Maximum age is {max_age}."

    return None

def applicable_age_labels(age: int) -> list[str]:
    """
    Returns doc keys / labels that should be used to retrieve the right guides.
    These map directly to your existing docs under:
    content/docs/guides/why/ages/
    """
    labels: list[str] = ["all-ages"]

    if age >= 6:
        labels.append("6-plus")
    if age >= 12:
        labels.append("12-plus")
    if age >= 16:
        labels.append("16-plus")

    return labels
