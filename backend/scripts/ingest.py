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
    p.add_argument("--dry-run", action="store_true", help="Chunk only; do not write to vector store.")
    p.add_argument("--chunk-size", type=int, default=900)
    p.add_argument("--chunk-overlap", type=int, default=140)
    ns = p.parse_args()
    return Args(
        reset=bool(ns.reset),
        dry_run=bool(ns.dry_run),
        chunk_size=int(ns.chunk_size),
        chunk_overlap=int(ns.chunk_overlap),
    )


def main() -> int:
    logging.basicConfig(level=logging.INFO)

    args = _parse_args()
    settings = get_settings()

    if args.reset:
        chroma.reset_store(settings)

    docs = sources.load_documents(settings)
    if not docs:
        logger.warning("No documents found in %s", settings.docs_dir)
        return 0

    config = rag_ingest.IngestConfig(
        chunk_size=args.chunk_size,
        chunk_overlap=args.chunk_overlap,
    )

    # Dry-run = chunk only (no vectorstore, no embeddings)
    if args.dry_run:
        chunks = rag_ingest.chunk_documents(docs, config=config)
        logger.info(
            "dry_run_ok docs_seen=%d docs_indexed=%d chunks=%d",
            len(docs),
            sum(1 for d in docs if (d.text or "").strip()),
            len(chunks),
        )
        return 0

    vectorstore = chroma.get_vectorstore(settings)
    stats = rag_ingest.ingest_documents(docs, vectorstore=vectorstore, config=config)

    logger.info(
        "ingest_done docs_seen=%d docs_indexed=%d chunks_written=%d seconds=%.2f",
        stats.docs_seen,
        stats.docs_indexed,
        stats.chunks_written,
        stats.seconds,
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
