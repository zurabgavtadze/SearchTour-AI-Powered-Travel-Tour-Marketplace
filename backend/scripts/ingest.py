from __future__ import annotations

import argparse
import logging
from dataclasses import dataclass

from app.settings import get_settings
from app.services import rag_ingest
from app.services import sources
from app.store import chroma

logger = logging.getLogger("searchtour.scripts.ingest")


@dataclass(frozen=True, slots=True)
class Args:
    reset: bool
    dry_run: bool
    chunk_size: int
    chunk_overlap: int


def _parse_args() -> Args:
    p = argparse.ArgumentParser(description="Build/update Chroma from narrative documents.")
    p.add_argument("--reset", action="store_true", help="Delete persisted Chroma dir before ingest (dev only).")
    p.add_argument("--dry-run", action="store_true", help="Chunk, but do not write to vector store.")
    p.add_argument("--chunk-size", type=int, default=900)
    p.add_argument("--chunk-overlap", type=int, default=120)
    ns = p.parse_args()
    return Args(
        reset=bool(ns.reset),
        dry_run=bool(ns.dry_run),
        chunk_size=int(ns.chunk_size),
        chunk_overlap=int(ns.chunk_overlap),
    )


def main() -> int:
    args = _parse_args()
    settings = get_settings()

    if args.reset:
        chroma.reset_store(settings)

    docs = sources.load_documents(settings)
    if not docs:
        logger.warning("No documents found in %s", settings.docs_dir)
        return 0

    vectorstore = chroma.get_vectorstore(settings)

    config = rag_ingest.IngestConfig(chunk_size=args.chunk_size, chunk_overlap=args.chunk_overlap)
    result = rag_ingest.ingest_documents(docs, vectorstore=vectorstore, config=config, dry_run=args.dry_run)

    logger.info(
        "ingest_done documents=%d chunks=%d upserted=%d dry_run=%s",
        result.documents,
        result.chunks,
        result.upserted,
        args.dry_run,
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
