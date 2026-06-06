from __future__ import annotations

import re
import hashlib
from typing import Any, Protocol, Sequence, TYPE_CHECKING

from pydantic import BaseModel, Field, ConfigDict, model_validator

from langchain_core.documents import Document


# schemas/chat.py should define ChatContext (tour_id, page_type, language, etc.)
if TYPE_CHECKING:
    from app.schemas.chat import ChatContext
    from app.schemas.tour import TourFilter
else:
    # runtime-only placeholders; keep the module importable even if opened alone
    ChatContext = Any  # type: ignore[misc,assignment]
    TourFilter = Any   # type: ignore[misc,assignment]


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
    Downstream contract:
    - Works with runtime retrieval: RetrievedChunk(text=..., metadata=...)
    - Works with tests that pass: source_id/doc_type/title/url_or_path directly
    """

    model_config = ConfigDict(populate_by_name=True, extra="ignore")

    text: str
    metadata: dict[str, Any] = Field(default_factory=dict)

    # Optional explicit fields (tests pass these)
    doc_type: str | None = None
    title: str | None = None
    url_or_path: str | None = None

    # If provided, use it exactly (tests expect [policy:abc])
    explicit_source_id: str | None = Field(default=None, alias="source_id")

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
        Prefer explicit source_id (e.g. 'policy:abc') when provided.
        Otherwise compute stable source id.
        """
        if isinstance(self.explicit_source_id, str) and self.explicit_source_id.strip():
            return self.explicit_source_id.strip()

        raw = self.chunk_id or self.doc_id or self.text
        digest = hashlib.sha1(raw.encode("utf-8")).hexdigest()[:12]

        dt = self.doc_type or self.metadata.get("doc_type") or "doc"
        dt = re.sub(r"[^a-zA-Z0-9:_\.\-]", "_", str(dt))[:24]

        return f"{dt}:{digest}"

    @property
    def title_or_none(self) -> str | None:
        # prefer explicit field, else metadata
        if self.title:
            return self.title
        v = self.metadata.get("title")
        return str(v) if v else None

    @property
    def url_or_path_or_none(self) -> str | None:
        # prefer explicit field, else metadata
        if self.url_or_path:
            return self.url_or_path
        v = self.metadata.get("path") or self.metadata.get("url")
        return str(v) if v else None

    @model_validator(mode="after")
    def _sync_fields_into_metadata(self) -> "RetrievedChunk":
        """
        Keep metadata consistent so the rest of your pipeline works the same.
        """
        if self.doc_type and "doc_type" not in self.metadata:
            self.metadata["doc_type"] = self.doc_type
        if self.title and "title" not in self.metadata:
            self.metadata["title"] = self.title
        if self.url_or_path:
            self.metadata.setdefault("path", self.url_or_path)
        return self

class RetrievalConfig(BaseModel):
    top_k: int = Field(default=6, ge=1, le=50)
    per_doc_type_k: int = Field(default=4, ge=1, le=50)
    min_chunk_chars: int = Field(default=50, ge=0, le=10_000)
    allow_fallback: bool = True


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
    dest_match = re.search(
        r"\b(?:to|in)\s+([A-Z][a-z]+(?:\s+[A-Z][a-z]+){0,2})\b",
        query,
    )
    destination: str | None = dest_match.group(1) if dest_match else None

    return TourFilter(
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
    doc_types: list[str] = ["policy", "guide"]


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
    Chroma requires exactly one top-level operator when combining filters.
    So if we have multiple constraints, we wrap them in {"$and": [...]}.

    Also: only apply tour_id filter when retrieving doc_type == "tour",
    because policy/guide docs in your current ingestion do not store tour_id.
    """
    clauses: list[dict[str, Any]] = []

    # --- tour_id (ONLY for tour docs) ---
    try:
        tour_id = getattr(context, "tour_id", None)
        if tour_id and ("tour" in doc_types):
            clauses.append({"tour_id": str(tour_id)})
    except Exception:
        pass

    # NOTE (V1 invariant):
    # Language is a transport concern. Retrieval runs on normalized English queries.
    # Do not filter by locale unless you have a multilingual-indexed corpus.



    # --- doc_type restriction ---
    if len(doc_types) == 1:
        clauses.append({"doc_type": doc_types[0]})
    else:
        clauses.append({"doc_type": {"$in": doc_types}})

    # --- optional extracted hints ---
    if extracted is not None and "tour" in doc_types:
        for field in ("destination", "trip_type", "travel_style"):
            val = getattr(extracted, field, None)
            if val:
                clauses.append({field: val})


    # Chroma: single constraint can be a plain dict; multiple must be $and.
    if not clauses:
        return {}
    if len(clauses) == 1:
        return clauses[0]
    return {"$and": clauses}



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
    context: Any,
    vectorstore: Any,
    doc_types: list[str] | None = None,
    paths_prefixes: list[str] | None = None,
    config: RetrievalConfig | None = None,
) -> list[RetrievedChunk]:
    cfg = config or RetrievalConfig()

    extracted: TourFilter | None = None
    try:
        extracted = extract_filters(query)
    except Exception:
        extracted = None

    if doc_types is None:
        doc_types = _infer_doc_types(query, context)

    use_split_search = len(doc_types) > 1
    all_docs: list[Document] = []

    if use_split_search:
        for dt in doc_types:
            where = _build_metadata_filter(context=context, extracted=extracted, doc_types=[dt])
            try:
                retriever = vectorstore.as_retriever(search_kwargs={"k": cfg.per_doc_type_k, "filter": where})
                all_docs.extend(_safe_invoke_retriever(retriever, query))
            except Exception:
                all_docs.extend(vectorstore.similarity_search(query, k=cfg.per_doc_type_k, filter=where))
    else:
        where = _build_metadata_filter(context=context, extracted=extracted, doc_types=doc_types)
        try:
            retriever = vectorstore.as_retriever(search_kwargs={"k": cfg.top_k, "filter": where})
            all_docs = _safe_invoke_retriever(retriever, query)
        except Exception:
            all_docs = vectorstore.similarity_search(query, k=cfg.top_k, filter=where)

    chunks = _dedupe_by_chunk_id(_normalize_docs(all_docs))

    # filter: min chars
    if cfg.min_chunk_chars > 0:
        chunks = [c for c in chunks if len(c.text) >= cfg.min_chunk_chars]

    # filter: paths_prefixes (ALWAYS apply if provided)
    if paths_prefixes:
        def ok(c: RetrievedChunk) -> bool:
            path = c.url_or_path_or_none
            if not isinstance(path, str) or not path:
                return False
            return any(path.startswith(pfx) for pfx in paths_prefixes)

        chunks = [c for c in chunks if ok(c)]

    # fallback search if nothing found
    if not chunks and cfg.allow_fallback:
        where = _build_metadata_filter(context=context, extracted=None, doc_types=doc_types)
        try:
            retriever = vectorstore.as_retriever(search_kwargs={"k": cfg.top_k, "filter": where})
            chunks = _normalize_docs(_safe_invoke_retriever(retriever, query))
        except Exception:
            chunks = _normalize_docs(vectorstore.similarity_search(query, k=cfg.top_k, filter=where))

        chunks = _dedupe_by_chunk_id(chunks)

        if cfg.min_chunk_chars > 0:
            chunks = [c for c in chunks if len(c.text) >= cfg.min_chunk_chars]

        if paths_prefixes:
            chunks = [c for c in chunks if ok(c)]

    return chunks[: cfg.top_k]



