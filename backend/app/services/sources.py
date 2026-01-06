# app/services/sources.py
from __future__ import annotations

import json
import logging
import re
from dataclasses import dataclass
from functools import lru_cache
from pathlib import Path
from typing import Any, Mapping, Protocol, Sequence

from pydantic import ValidationError

from app.schemas.tour import Tour
from app.settings import Settings

logger = logging.getLogger("searchtour.sources")


# ----------------------------
# Tours repository (structured truth)
# ----------------------------
class TourRepository(Protocol):
    def all(self) -> Sequence[Tour]: ...
    def get(self, tour_id: str) -> Tour | None: ...


_PRICE_RE = re.compile(r"([\d.,]+)")


def _parse_price(value: Any) -> float | None:
    """
    Accepts:
      - 1245
      - 1245.0
      - "1245"
      - "1,245€"
      - "1245€"
    Returns float or None.
    """
    if value is None:
        return None
    if isinstance(value, (int, float)):
        return float(value)
    if isinstance(value, str):
        m = _PRICE_RE.search(value)
        if not m:
            return None
        num = m.group(1).replace(",", "")
        try:
            return float(num)
        except ValueError:
            return None
    return None


def _normalize_tour_payload(raw: Mapping[str, Any]) -> dict[str, Any]:
    """
    Adapter layer: convert frontend JSON shape -> backend Tour schema shape.

    Goal:
    - Keep Tour model strict (extra='forbid' ok)
    - Only emit keys that Tour actually supports
    - Convert known mismatches (price_eur -> price_per_person, etc.)
    """
    data: dict[str, Any] = dict(raw)

    # 1) price mapping: JSON has price_eur like "1245€"
    if "price_per_person" not in data and "price_eur" in data:
        parsed = _parse_price(data.get("price_eur"))
        if parsed is not None:
            data["price_per_person"] = parsed

    # 2) destinations fallback: if JSON has start_city/end_city
    if "destinations" not in data:
        start = data.get("start_city")
        end = data.get("end_city")
        dests: list[str] = []
        if isinstance(start, str) and start.strip():
            dests.append(start.strip())
        if isinstance(end, str) and end.strip() and end.strip() not in dests:
            dests.append(end.strip())
        if dests:
            data["destinations"] = dests

    # 3) name/title compatibility (only if missing)
    if "name" not in data and isinstance(data.get("title"), str):
        data["name"] = data["title"]

    # 4) keep only fields Tour allows
    allowed = set(Tour.model_fields.keys())
    return {k: v for k, v in data.items() if k in allowed}


@dataclass(slots=True)
class JsonDirTourRepository:
    """
    Loads one Tour per JSON file:

      settings.tours_json_dir/
        <id>.json
        <id>.json
        ...

    Cached in-memory per process. Reload requires server restart.
    """

    tours_dir: Path
    _loaded: bool = False
    _items: list[Tour] | None = None
    _by_id: dict[str, Tour] | None = None

    def _load_if_needed(self) -> None:
        if self._loaded:
            return

        if not self.tours_dir.exists():
            logger.warning("tours_dir_missing dir=%s", self.tours_dir)
            self._items = []
            self._by_id = {}
            self._loaded = True
            return

        if not self.tours_dir.is_dir():
            raise NotADirectoryError(f"tours_json_dir must be a directory: {self.tours_dir}")

        tours: list[Tour] = []
        by_id: dict[str, Tour] = {}

        for p in sorted(self.tours_dir.glob("*.json")):
            try:
                raw_obj = json.loads(p.read_text(encoding="utf-8"))
                if not isinstance(raw_obj, dict):
                    raise ValueError("tour json must be an object")

                payload = _normalize_tour_payload(raw_obj)
                tour = Tour.model_validate(payload)

                tours.append(tour)
                by_id[tour.id] = tour

            except ValidationError as exc:
                logger.warning("tour_file_invalid path=%s validation_errors=%s", p, exc.errors())
            except Exception as exc:
                logger.warning("tour_file_invalid path=%s err=%r", p, exc)

        self._items = tours
        self._by_id = by_id
        self._loaded = True
        logger.info("tours_loaded count=%d dir=%s", len(tours), self.tours_dir)

    def all(self) -> Sequence[Tour]:
        self._load_if_needed()
        return list(self._items or [])

    def get(self, tour_id: str) -> Tour | None:
        self._load_if_needed()
        return (self._by_id or {}).get(tour_id)


@lru_cache(maxsize=8)
def _repo_for_dir(dir_str: str) -> JsonDirTourRepository:
    return JsonDirTourRepository(Path(dir_str).expanduser())


async def get_tour_repo(settings: Settings) -> TourRepository:
    # async wrapper so API endpoints can `await` it
    return _repo_for_dir(str(settings.tours_json_dir))


# ----------------------------
# Narrative docs (for RAG ingestion + retrieval)
# ----------------------------
@dataclass(frozen=True, slots=True)
class NarrativeDoc:
    doc_id: str
    text: str
    metadata: dict[str, Any]


def load_documents(settings: Settings) -> list[NarrativeDoc]:
    """
    Load narrative docs (policies/guides) from settings.docs_dir.

    IMPORTANT:
    - Ingest **.md/.txt** files, not TSX pages.
    - docs_dir MUST be explicitly configured; we refuse to default to ".".
    """
    docs_dir_raw = getattr(settings, "docs_dir", None)
    if not docs_dir_raw:
        logger.warning("docs_dir_not_set")
        return []

    docs_dir = Path(str(docs_dir_raw)).expanduser()
    if not docs_dir.exists() or not docs_dir.is_dir():
        logger.warning("docs_dir_missing_or_not_dir dir=%s", docs_dir)
        return []

    out: list[NarrativeDoc] = []
    for p in sorted(docs_dir.rglob("*")):
        if not p.is_file():
            continue
        if p.suffix.lower() not in {".md", ".txt"}:
            continue

        text = p.read_text(encoding="utf-8").strip()
        if not text:
            continue

        rel = str(p.relative_to(docs_dir))
        rel_l = rel.lower()

        # crude but deterministic doc_type classification
        doc_type = "policy" if ("polic" in rel_l or "terms" in rel_l) else "guide"

        out.append(
            NarrativeDoc(
                doc_id=rel,
                text=text,
                metadata={
                    "doc_type": doc_type,
                    "title": p.stem.replace("-", " ").replace("_", " ").title(),
                    "path": rel,
                    "language": getattr(settings, "default_language", "en"),
                },
            )
        )

    logger.info("docs_loaded count=%d dir=%s", len(out), docs_dir)
    return out
