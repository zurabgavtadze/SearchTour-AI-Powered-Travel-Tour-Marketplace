from __future__ import annotations

import hashlib
import time
from dataclasses import dataclass
from typing import Any, Iterable, Mapping, Protocol, Sequence

from pydantic import BaseModel, Field


# ---- Protocols (keep this module decoupled from your concrete models) ----
class NarrativeDocument(Protocol):
    """
    Expected shape of a narrative doc returned by services/sources.py.

    Your real model can be Pydantic, dataclass, whatever — as long as it has:
      - doc_id: stable id (path-based is fine)
      - text: full text content
      - metadata: dict with fields like doc_type, tour_id, language, title, etc.
    """
    doc_id: str
    text: str
    metadata: dict[str, Any]


class VectorStore(Protocol):
    """
    Minimal vector store interface compatible with LangChain's Chroma wrapper.
    """
    def add_texts(
        self,
        texts: list[str],
        metadatas: list[dict[str, Any]] | None = None,
        ids: list[str] | None = None,
    ) -> Any: ...

    # optional but supported by many stores/wrappers
    def delete(self, ids: list[str] | None = None, **kwargs: Any) -> Any: ...  # pragma: no cover


# ---- Public models ----
class IngestConfig(BaseModel):
    chunk_size: int = Field(default=900, ge=200, le=5000)
    chunk_overlap: int = Field(default=140, ge=0, le=1000)
    batch_size: int = Field(default=64, ge=1, le=512)

    # If True, tries to record chunk start offsets (depends on splitter support).
    add_start_index: bool = True

    # Useful when you want to rebuild embeddings after changing chunking rules.
    # When True, we best-effort delete by ids before re-adding.
    upsert: bool = True


class IngestStats(BaseModel):
    docs_seen: int
    docs_indexed: int
    chunks_written: int
    seconds: float


class Chunk(BaseModel):
    chunk_id: str
    text: str
    metadata: dict[str, Any]


# ---- Internal helpers ----
def _require_langchain_splitter() -> Any:
    """
    Lazy import so your API can run even if ingestion deps aren't installed yet.
    """
    try:
        # LangChain splitters are often in this package now:
        # pip install langchain-text-splitters
        from langchain_text_splitters import RecursiveCharacterTextSplitter  # type: ignore
        return RecursiveCharacterTextSplitter
    except Exception as e:  # noqa: BLE001
        raise RuntimeError(
            "Missing ingestion deps. Install these (example):\n"
            '  python -m pip install "langchain-text-splitters" \n'
            "Then retry ingestion."
        ) from e


def _stable_chunk_id(doc_id: str, chunk_index: int, chunk_text: str) -> str:
    """
    Deterministic ID => stable upserts and repeatable ingestion.
    """
    h = hashlib.blake2b(chunk_text.encode("utf-8"), digest_size=10).hexdigest()
    return f"{doc_id}::c{chunk_index:05d}::{h}"


def _merge_metadata(
    base: Mapping[str, Any],
    *,
    doc_id: str,
    chunk_id: str,
    chunk_index: int,
    start_index: int | None,
    text: str,
) -> dict[str, Any]:
    meta = dict(base)
    meta.update(
        {
            "doc_id": doc_id,
            "chunk_id": chunk_id,
            "chunk_index": chunk_index,
            "chunk_len": len(text),
        }
    )
    if start_index is not None:
        meta["chunk_start"] = start_index
    return meta


# ---- Core API ----
def chunk_documents(
    docs: Sequence[NarrativeDocument],
    *,
    config: IngestConfig,
) -> list[Chunk]:
    """
    Split narrative documents into chunks with strong metadata.

    Returns a flat list of chunks ready to embed+store.
    """
    Splitter = _require_langchain_splitter()

    splitter = Splitter(
        chunk_size=config.chunk_size,
        chunk_overlap=config.chunk_overlap,
        add_start_index=config.add_start_index,
        # Good defaults for mixed markdown/text:
        separators=["\n\n", "\n", ". ", " ", ""],
    )

    chunks: list[Chunk] = []

    for d in docs:
        raw = (d.text or "").strip()
        if not raw:
            continue

        # create_documents gives us metadata (and may include "start_index")
        lc_docs = splitter.create_documents([raw], metadatas=[{"_source_doc_id": d.doc_id}])

        for i, part in enumerate(lc_docs):
            text = (part.page_content or "").strip()
            if not text:
                continue

            chunk_id = _stable_chunk_id(d.doc_id, i, text)

            # Best-effort start index extraction:
            start_index: int | None = None
            try:
                # Some splitter versions store it like this
                start_index = int(part.metadata.get("start_index"))  # type: ignore[arg-type]
            except Exception:  # noqa: BLE001
                start_index = None

            meta = _merge_metadata(
                d.metadata,
                doc_id=d.doc_id,
                chunk_id=chunk_id,
                chunk_index=i,
                start_index=start_index,
                text=text,
            )

            chunks.append(Chunk(chunk_id=chunk_id, text=text, metadata=meta))

    # sanity: ensure unique ids
    seen: set[str] = set()
    for c in chunks:
        if c.chunk_id in seen:
            raise ValueError(f"Duplicate chunk_id generated: {c.chunk_id}")
        seen.add(c.chunk_id)

    return chunks


def embed_and_upsert(
    chunks: Sequence[Chunk],
    *,
    vectorstore: VectorStore,
    config: IngestConfig,
) -> int:
    """
    Write chunks into the vector store.

    We assume the vectorstore is already constructed with an embeddings function/model.
    (That construction belongs in store/chroma.py so you have ONE gateway.)
    """
    if not chunks:
        return 0

    total = 0
    bs = config.batch_size

    for start in range(0, len(chunks), bs):
        batch = chunks[start : start + bs]
        ids = [c.chunk_id for c in batch]
        texts = [c.text for c in batch]
        metas = [c.metadata for c in batch]

        if config.upsert and hasattr(vectorstore, "delete"):
            # Best-effort delete-by-id to emulate upsert across store versions.
            try:
                vectorstore.delete(ids=ids)
            except TypeError:
                # Some wrappers use positional ids
                vectorstore.delete(ids)  # type: ignore[arg-type]
            except Exception:
                # If delete isn't supported or fails, we still try to add.
                pass

        vectorstore.add_texts(texts=texts, metadatas=metas, ids=ids)
        total += len(batch)

    return total


def ingest_documents(
    docs: Sequence[NarrativeDocument],
    *,
    vectorstore: VectorStore,
    config: IngestConfig | None = None,
) -> IngestStats:
    """
    End-to-end ingestion:
      docs -> chunks -> (embed+upsert) -> stats
    """
    cfg = config or IngestConfig()
    t0 = time.perf_counter()

    chunks = chunk_documents(docs, config=cfg)
    written = embed_and_upsert(chunks, vectorstore=vectorstore, config=cfg)

    dt = time.perf_counter() - t0
    return IngestStats(
        docs_seen=len(docs),
        docs_indexed=sum(1 for d in docs if (d.text or "").strip()),
        chunks_written=written,
        seconds=dt,
    )
