# backend/app/services/tour_docs.py
from __future__ import annotations

from dataclasses import asdict
from typing import Any

from app.schemas.tour import Tour
from app.services.sources import NarrativeDoc


def _to_primitive(v: Any) -> str | int | float | bool | None:
    """
    Chroma metadata values must be primitive:
    str | int | float | bool | None

    - lists/tuples/sets -> comma-joined string
    - dict -> stringified (compact)
    - everything else -> str(...)
    """
    if v is None:
        return None
    if isinstance(v, (str, int, float, bool)):
        return v
    if isinstance(v, (list, tuple, set)):
        return ", ".join([str(x).strip() for x in v if str(x).strip()]) or None
    if isinstance(v, dict):
        # keep deterministic ordering
        items = sorted((str(k), str(vv)) for k, vv in v.items())
        return "; ".join([f"{k}={vv}" for k, vv in items]) or None
    return str(v)


def load_tour_documents(tours: list[Tour]) -> list[NarrativeDoc]:
    out: list[NarrativeDoc] = []

    for t in tours:
        # text = what you want embedded
        parts: list[str] = []
        parts.append(f"Title: {t.title}")

        if getattr(t, "overview", None):
            parts.append(f"Overview: {t.overview}")

        highlights = list(getattr(t, "highlights", []) or [])
        if highlights:
            parts.append("Highlights:\n- " + "\n- ".join([str(x) for x in highlights]))

        itinerary = list(getattr(t, "itinerary", []) or [])
        if itinerary:
            parts.append("Itinerary:\n- " + "\n- ".join([str(x) for x in itinerary]))

        included = list(getattr(t, "included", []) or [])
        if included:
            parts.append("Included:\n- " + "\n- ".join([str(x) for x in included]))

        excluded = list(getattr(t, "excluded", []) or [])
        if excluded:
            parts.append("Excluded:\n- " + "\n- ".join([str(x) for x in excluded]))

        text = "\n\n".join([p for p in parts if str(p).strip()]).strip()
        if not text:
            continue

        # metadata MUST be primitive-only
        meta_raw = {
            "doc_type": "tour",
            "doc_id": t.id,
            "tour_id": t.id,
            "title": t.title,
            "language": "en",
            "destinations": getattr(t, "destinations", None),
            "start_city": getattr(t, "start_city", None),
            "end_city": getattr(t, "end_city", None),
            "trip_type": getattr(t, "trip_type", None),
            "travel_style": getattr(t, "travel_style", None),
            "operator": getattr(t, "operator", None),
        }
        metadata = {k: _to_primitive(v) for k, v in meta_raw.items()}

        out.append(
            NarrativeDoc(
                doc_id=f"tour:{t.id}",
                text=text,
                metadata=metadata,
            )
        )

    return out
