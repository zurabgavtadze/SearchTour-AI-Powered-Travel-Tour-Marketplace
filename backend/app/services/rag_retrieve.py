from __future__ import annotations

import re
from typing import Any, Protocol, Sequence

from pydantic import BaseModel, Field

from langchain_core.documents import Document


# ---- Expected imports from your project (these should exist in your repo) ----
# schemas/chat.py should define ChatContext (tour_id, page_type, language, etc.)
# schemas/tour.py should define TourFilter (destination, trip_type, travel_style, etc.)
try:
    from app.schemas.chat import ChatContext
    from app.schemas.tour import TourFilter
except Exception:  # pragma: no cover
    # Keeps type checkers happy if you open this file in isolation.
    ChatContext = Any  # type: ignore[assignment]
    TourFilter = Any   # type: ignore[assignment]


# ---- Protocols to keep this module decoupled from a specific vectorstore class ----
class SupportsRetriever(Protocol):
    def as_retriever(self, **kwargs: Any) -> Any: ...


class SupportsSimilaritySearch(Protocol):
    def similarity_search(self, query: str, k: int = 4, **kwargs: Any) -> list[Document]: ...


class VectorStore(SupportsRetriever, SupportsSimilaritySearch, Protocol):
    """
    Minimal interface implemented by most LangChain vectorstores (including Chroma wrapper).
    """
    ...


# ---- Public models ----
class RetrievedChunk(BaseModel):
    """
    What downstream code needs:
    - text: the chunk content for prompt/context
    - metadata: used for citations & filtering logic
    """
    text: str
    metadata: dict[str, Any]

    @property
    def chunk_id(self) -> str | None:
        v = self.metadata.get("chunk_id")
        return str(v) if v is not None else None

    @property
    def doc_id(self) -> str | None:
        v = self.metadata.get("doc_id")
        return str(v) if v is not None else None

    @property
    def source_id(self) -> str:
        """
        Stable citation id.
        Prefer chunk_id; fallback to doc_id; fallback to hash(text).
        """
        if self.chunk_id:
            return self.chunk_id
        if self.doc_id:
            return self.doc_id
        return f"chunk::{hash(self.text)}"

    @property
    def title(self) -> str | None:
        v = self.metadata.get("title")
        return str(v) if v else None

    @property
    def url_or_path(self) -> str | None:
        v = self.metadata.get("path") or self.metadata.get("url")
        return str(v) if v else None



# ---- “Advanced RAG” (lightweight) query → filter heuristics ----
_DOC_INTENT_POLICY = re.compile(r"\b(refund|cancell|policy|terms|rules)\b", re.I)
_DOC_INTENT_GUIDE = re.compile(r"\b(what does|mean|definition|why)\b", re.I)

_TRIP_TYPE_MAP: dict[str, str] = {
    "family": "family",
    "private": "private",
    "large group": "large_group",
    "group": "large_group",
}

_TRAVEL_STYLE_MAP: dict[str, str] = {
    "adventure": "adventure",
    "luxury": "luxury",
    "cultural": "cultural",
    "budget": "budget",
}


def extract_filters(query: str) -> TourFilter:
    """
    Optional advanced feature:
    Very conservative rule-based extraction. This should NEVER be the main truth source.
    It just helps retrieval filters a bit.
    """
    q = query.lower()

    trip_type: str | None = None
    for k, v in _TRIP_TYPE_MAP.items():
        if k in q:
            trip_type = v
            break

    travel_style: str | None = None
    for k, v in _TRAVEL_STYLE_MAP.items():
        if k in q:
            travel_style = v
            break

    # Destination extraction is tricky without a known destination list.
    # Keep it conservative: match “to X” or “in X”, 1-3 words, title-case-ish.
    # This is a *hint* only.
    dest_match = re.search(r"\b(?:to|in)\s+([A-Z][a-z]+(?:\s+[A-Z][a-z]+){0,2})\b", query)
    destination: str | None = dest_match.group(1) if dest_match else None

    # Construct TourFilter in a way that won’t break if fields are optional.
    # Your TourFilter should accept None values.
    return TourFilter(  # type: ignore[call-arg]
        destination=destination,
        trip_type=trip_type,
        travel_style=travel_style,
    )


# ---- Filter building ----
def _infer_doc_types(query: str, context: ChatContext | None) -> list[str]:
    """
    Decide which narrative sources we should search:
    - tour: tour descriptions/narratives
    - policy: cancellation/refund/terms
    - guide: “Why SearchTour”, definitions, explainers
    """
    # Default: broad but still “narrative truth”
    doc_types: list[str] = ["tour", "policy", "guide"]

    if _DOC_INTENT_POLICY.search(query):
        doc_types = ["policy"]
    elif _DOC_INTENT_GUIDE.search(query):
        doc_types = ["guide"]

    # If we are on a tour page, “tour” is usually important.
    try:
        if context and getattr(context, "tour_id", None):
            if "tour" not in doc_types:
                doc_types = ["tour"] + doc_types
    except Exception:
        pass

    # Deduplicate while preserving order
    seen: set[str] = set()
    out: list[str] = []
    for d in doc_types:
        if d not in seen:
            out.append(d)
            seen.add(d)
    return out


def _build_metadata_filter(
    *,
    context: ChatContext | None,
    extracted: TourFilter | None,
    doc_types: list[str],
) -> dict[str, Any]:
    """
    Chroma supports rich metadata filtering. In practice, keep it simple:
    - tour_id if context is a specific tour page
    - language if known
    - doc_type restriction based on intent
    - optional destination/trip_type/travel_style hints
    """
    where: dict[str, Any] = {}

    # Strongest grounding: tour page → restrict to that tour’s narrative + also allow policies/guides
    try:
        tour_id = getattr(context, "tour_id", None)
        if tour_id:
            where["tour_id"] = str(tour_id)
    except Exception:
        pass

    # Language grounding (if you store it during ingestion)
    try:
        lang = getattr(context, "language", None)
        if lang:
            where["language"] = str(lang)
    except Exception:
        pass

    # doc_type filter: single-value is safe across wrappers; multi-value can be tricky.
    if len(doc_types) == 1:
        where["doc_type"] = doc_types[0]
    else:
        # Chroma style for “in”
        where["doc_type"] = {"$in": doc_types}

    # Optional hints (only if present; never required)
    if extracted is not None:
        for field in ("destination", "trip_type", "travel_style"):
            val = getattr(extracted, field, None)
            if val:
                where[field] = val

    return where


# ---- Retrieval core ----
def _safe_invoke_retriever(retriever: Any, query: str) -> list[Document]:
    """
    LangChain retrievers are usually Runnable-like and support .invoke(query).
    Some older ones support .get_relevant_documents(query).
    """
    if hasattr(retriever, "invoke"):
        docs = retriever.invoke(query)
        return list(docs or [])
    if hasattr(retriever, "get_relevant_documents"):
        docs = retriever.get_relevant_documents(query)
        return list(docs or [])
    raise TypeError("Unsupported retriever interface. Expected .invoke() or .get_relevant_documents().")


def _normalize_docs(docs: Sequence[Document]) -> list[RetrievedChunk]:
    out: list[RetrievedChunk] = []
    for d in docs:
        text = (d.page_content or "").strip()
        if not text:
            continue
        meta = dict(d.metadata or {})
        out.append(RetrievedChunk(text=text, metadata=meta))
    return out


def _dedupe_by_chunk_id(chunks: Sequence[RetrievedChunk]) -> list[RetrievedChunk]:
    seen: set[str] = set()
    out: list[RetrievedChunk] = []
    for c in chunks:
        key = c.chunk_id or f"fallback::{hash(c.text)}"
        if key in seen:
            continue
        seen.add(key)
        out.append(c)
    return out


def retrieve(
    *,
    query: str,
    context: ChatContext | None,
    vectorstore: VectorStore,
    config: RetrievalConfig | None = None,
) -> list[RetrievedChunk]:
    """
    Runtime retrieval entrypoint.

    Typical flow:
      - infer doc_types intent (policy/guide/tour)
      - extract lightweight filters (optional advanced)
      - build metadata filter
      - retrieve with LangChain retriever
      - fallback if too strict
    """
    cfg = config or RetrievalConfig()

    extracted: TourFilter | None = None
    try:
        extracted = extract_filters(query)
    except Exception:
        extracted = None

    doc_types = _infer_doc_types(query, context)

    # Prefer distributing budget when doc_types is broad, because "$in" filters
    # can behave differently across store versions.
    use_split_search = len(doc_types) > 1

    all_docs: list[Document] = []

    if use_split_search:
        # Query each doc_type separately and merge.
        for dt in doc_types:
            where = _build_metadata_filter(context=context, extracted=extracted, doc_types=[dt])
            retriever = vectorstore.as_retriever(
                search_kwargs={"k": cfg.per_doc_type_k, "filter": where}
            )
            try:
                all_docs.extend(_safe_invoke_retriever(retriever, query))
            except Exception:
                # Fallback to similarity_search if retriever path fails
                all_docs.extend(vectorstore.similarity_search(query, k=cfg.per_doc_type_k, filter=where))
    else:
        where = _build_metadata_filter(context=context, extracted=extracted, doc_types=doc_types)
        try:
            retriever = vectorstore.as_retriever(search_kwargs={"k": cfg.top_k, "filter": where})
            all_docs = _safe_invoke_retriever(retriever, query)
        except Exception:
            # Fallback to similarity_search
            all_docs = vectorstore.similarity_search(query, k=cfg.top_k, filter=where)

    chunks = _normalize_docs(all_docs)
    chunks = _dedupe_by_chunk_id(chunks)

    # Filter tiny chunks (usually garbage for prompting)
    if cfg.min_chunk_chars > 0:
        chunks = [c for c in chunks if len(c.text) >= cfg.min_chunk_chars]

    # If nothing found and fallback is allowed, broaden filters.
    if not chunks and cfg.allow_fallback:
        # remove extracted hints first (destination/trip_type), keep doc_type intent
        where = _build_metadata_filter(context=context, extracted=None, doc_types=doc_types)
        try:
            retriever = vectorstore.as_retriever(search_kwargs={"k": cfg.top_k, "filter": where})
            chunks = _normalize_docs(_safe_invoke_retriever(retriever, query))
        except Exception:
            chunks = _normalize_docs(vectorstore.similarity_search(query, k=cfg.top_k, filter=where))
        chunks = _dedupe_by_chunk_id(chunks)

        # If still empty, drop filters entirely (last resort)
        if not chunks:
            try:
                retriever = vectorstore.as_retriever(search_kwargs={"k": cfg.top_k})
                chunks = _normalize_docs(_safe_invoke_retriever(retriever, query))
            except Exception:
                chunks = _normalize_docs(vectorstore.similarity_search(query, k=cfg.top_k))
            chunks = _dedupe_by_chunk_id(chunks)

        if cfg.min_chunk_chars > 0:
            chunks = [c for c in chunks if len(c.text) >= cfg.min_chunk_chars]

    # Final cap
    return chunks[: cfg.top_k]
