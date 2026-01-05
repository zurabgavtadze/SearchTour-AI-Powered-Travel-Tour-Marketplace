from __future__ import annotations

import re
from dataclasses import dataclass
from typing import Iterable, Sequence

from app.schemas.chat import Citation
from app.services.rag_retrieve import RetrievedChunk

# Matches inline citations like: [policy_cancel_2] or [tour:paris_family_1]
# Also matches tool citations like: [tool:price_quote] (we ignore tool markers here)
_CITATION_TOKEN_RE = re.compile(r"\[([^\[\]\n]{1,80})\]")

# Conservative: allow ids like "policy_1", "tour:rome_2", "guide.trip_types.3"
_SOURCE_ID_RE = re.compile(r"^[a-zA-Z0-9][a-zA-Z0-9:_\.\-]{0,79}$")


@dataclass(frozen=True, slots=True)
class CitationBuildOptions:
    """
    Controls how we derive the outgoing citations list from retrieved chunks + answer text.
    """
    max_citations: int = 12
    snippet_chars: int = 240
    include_unreferenced: bool = False  # if False and answer provided, keep only cited sources


def extract_citation_tokens(answer: str) -> list[str]:
    """
    Extract tokens inside [...] in order of appearance (deduped, stable order).
    Includes tool markers like 'tool:price_quote' — callers can filter.
    """
    seen: set[str] = set()
    out: list[str] = []
    for m in _CITATION_TOKEN_RE.finditer(answer or ""):
        token = (m.group(1) or "").strip()
        if not token:
            continue
        if token in seen:
            continue
        seen.add(token)
        out.append(token)
    return out


def extract_source_ids(answer: str) -> list[str]:
    """
    Returns only *source* citation ids (filters out tool markers), in stable order.
    """
    tokens = extract_citation_tokens(answer)
    out: list[str] = []
    for t in tokens:
        if t.lower().startswith("tool:"):
            continue
        if _SOURCE_ID_RE.match(t):
            out.append(t)
    return out


def _trim_snippet(text: str, n: int) -> str:
    s = (text or "").strip()
    s = re.sub(r"\s+", " ", s)
    if n <= 0 or len(s) <= n:
        return s
    return s[: n - 1].rstrip() + "…"


def _dedupe_chunks_by_source_id(chunks: Sequence[RetrievedChunk]) -> list[RetrievedChunk]:
    """
    Keep first occurrence of each source_id (stable). Retrieval may return duplicates.
    """
    seen: set[str] = set()
    out: list[RetrievedChunk] = []
    for c in chunks:
        sid = (c.source_id or "").strip()
        if not sid or sid in seen:
            continue
        seen.add(sid)
        out.append(c)
    return out


def format_citations(
    chunks: Sequence[RetrievedChunk],
    *,
    answer: str | None = None,
    options: CitationBuildOptions = CitationBuildOptions(),
) -> list[Citation]:
    """
    Build a clean citations list from retrieved chunks.
    If `answer` is provided and include_unreferenced=False, we keep only sources actually cited in answer.

    This returns citations in a stable order:
    - If answer provided: in the order they appear in the answer
    - Else: in the order retrieval returned (after dedupe)

    Notes:
    - Tool citations like [tool:price_quote] are not returned here; they belong in `tool_results`.
    """
    if not chunks:
        return []

    chunks_unique = _dedupe_chunks_by_source_id(chunks)

    # Filter to what the model actually cited (strong grounding), unless configured otherwise.
    cited_source_ids: list[str] = []
    if answer:
        cited_source_ids = extract_source_ids(answer)

    by_id: dict[str, RetrievedChunk] = {c.source_id: c for c in chunks_unique if c.source_id}

    ordered_ids: list[str]
    if answer and not options.include_unreferenced:
        # Keep only ids that are both cited and exist in retrieved chunks.
        ordered_ids = [sid for sid in cited_source_ids if sid in by_id]
    elif answer and options.include_unreferenced:
        # First what’s cited, then the rest.
        ordered_ids = [sid for sid in cited_source_ids if sid in by_id]
        for c in chunks_unique:
            if c.source_id not in ordered_ids:
                ordered_ids.append(c.source_id)
    else:
        ordered_ids = [c.source_id for c in chunks_unique if c.source_id]

    citations: list[Citation] = []
    for sid in ordered_ids[: options.max_citations]:
        c = by_id.get(sid)
        if not c:
            continue
        citations.append(
            Citation(
                source_id=c.source_id,
                title=(c.title or "").strip() or None,
                url_or_path=(c.url_or_path or "").strip() or None,
                snippet=_trim_snippet(c.text or "", options.snippet_chars) or None,
            )
        )

    return citations


def inject_citation_markers(answer: str, citations: Sequence[Citation]) -> str:
    """
    Optional helper: if the model forgot citations entirely, we preserve explainability by appending
    a Sources section. We do NOT try to rewrite the answer inline (too risky).
    """
    a = (answer or "").strip()
    if not citations:
        return a

    # If answer already contains at least one source citation, do nothing.
    if extract_source_ids(a):
        return a

    lines: list[str] = [a, "", "### Sources"]
    for c in citations:
        label = f"[{c.source_id}]"
        title = c.title or c.url_or_path or "Source"
        # Keep it simple; frontend can render clickable links via url_or_path.
        lines.append(f"- {label} {title}")
    return "\n".join(lines).strip()


def citations_to_source_map(citations: Iterable[Citation]) -> dict[str, Citation]:
    """
    Utility for quick lookup / debugging / UI mapping.
    """
    out: dict[str, Citation] = {}
    for c in citations:
        if c.source_id and c.source_id not in out:
            out[c.source_id] = c
    return out
