from __future__ import annotations

import json
import logging
from dataclasses import dataclass
from functools import lru_cache
from pathlib import Path
from typing import Any, Iterable, Mapping, Protocol, Sequence

from app.schemas.tour import Tour
from app.settings import Settings

logger = logging.getLogger("searchtour.sources")


@dataclass(frozen=True, slots=True)
class NarrativeDocument:
    """
    Canonical narrative document for RAG ingestion.

    - `text` is the raw content.
    - `metadata` becomes vector-store metadata.
    """
    doc_id: str
    title: str
    path: Path
    text: str
    metadata: Mapping[str, Any]


class TourRepository(Protocol):
    def all(self) -> Sequence[Tour]: ...
    def get(self, tour_id: str) -> Tour | None: ...


class JsonTourRepository:
    """
    Tours JSON repo with auto-reload on file change (mtime).
    """

    def __init__(self, path: Path) -> None:
        self._path = path
        self._mtime: float | None = None
        self._items: list[Tour] = []
        self._by_id: dict[str, Tour] = {}

    def _load_if_needed(self) -> None:
        try:
            stat = self._path.stat()
        except FileNotFoundError:
            logger.warning("tours_json_missing path=%s", self._path)
            self._mtime = None
            self._items = []
            self._by_id = {}
            return

        if self._mtime is not None and stat.st_mtime == self._mtime:
            return

        raw = json.loads(self._path.read_text(encoding="utf-8"))

        if isinstance(raw, dict) and isinstance(raw.get("tours"), list):
            items = raw["tours"]
        elif isinstance(raw, list):
            items = raw
        else:
            raise ValueError("Unexpected tours JSON format (expected list or {tours: [...]})")

        tours: list[Tour] = []
        by_id: dict[str, Tour] = {}

        for obj in items:
            if not isinstance(obj, dict):
                continue
            tour = Tour.model_validate(obj)
            tours.append(tour)
            by_id[tour.id] = tour

        self._mtime = stat.st_mtime
        self._items = tours
        self._by_id = by_id
        logger.info("tours_loaded count=%d path=%s", len(tours), self._path)

    def all(self) -> Sequence[Tour]:
        self._load_if_needed()
        return list(self._items)

    def get(self, tour_id: str) -> Tour | None:
        self._load_if_needed()
        return self._by_id.get(tour_id)


@lru_cache(maxsize=8)
def _repo_for_path(path_str: str) -> JsonTourRepository:
    return JsonTourRepository(Path(path_str).expanduser())


async def get_tour_repo(settings: Settings) -> TourRepository:
    # async wrapper so your endpoints can `await` it
    return _repo_for_path(str(settings.tours_json_path))


def load_tours(settings: Settings) -> Sequence[Tour]:
    return _repo_for_path(str(settings.tours_json_path)).all()


def _iter_doc_files(docs_dir: Path) -> Iterable[Path]:
    exts = {".md", ".txt"}
    if not docs_dir.exists():
        return []
    return (p for p in docs_dir.rglob("*") if p.is_file() and p.suffix.lower() in exts)


def load_documents(settings: Settings) -> list[NarrativeDocument]:
    """
    Loads narrative docs from settings.docs_dir with simple conventions:
      docs/policies/*.md -> doc_type="policy"
      docs/why*.md       -> doc_type="guide"
      docs/tours/<id>.*  -> doc_type="tour", tour_id=<id>
    """
    docs_dir = Path(settings.docs_dir).expanduser()
    out: list[NarrativeDocument] = []

    for path in _iter_doc_files(docs_dir):
        rel = path.relative_to(docs_dir)
        text = path.read_text(encoding="utf-8")

        doc_type = "doc"
        tour_id: str | None = None

        parts = rel.parts
        if parts and parts[0].lower() == "policies":
            doc_type = "policy"
        elif parts and parts[0].lower() == "tours" and len(parts) >= 2:
            doc_type = "tour"
            tour_id = Path(parts[1]).stem
        elif rel.name.lower().startswith("why"):
            doc_type = "guide"

        doc_id = str(rel).replace("\\", "/")
        title = path.stem.replace("-", " ").strip() or doc_id

        meta: dict[str, Any] = {"doc_type": doc_type, "path": doc_id, "title": title}
        if tour_id:
            meta["tour_id"] = tour_id

        out.append(NarrativeDocument(doc_id=doc_id, title=title, path=path, text=text, metadata=meta))

    logger.info("documents_loaded count=%d dir=%s", len(out), docs_dir)
    return out
