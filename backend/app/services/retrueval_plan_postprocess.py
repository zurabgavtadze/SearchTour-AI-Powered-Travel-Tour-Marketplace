# app/services/retrieval_plan_postprocess.py
from __future__ import annotations

from dataclasses import dataclass
from typing import Any, Iterable

GUIDE_AGES_PREFIX = "guides/why/ages/"
GUIDE_SERVICE_LEVEL_PREFIX = "guides/why/service-level/"

GUIDE_HINTS = (
    "kid",
    "kids",
    "child",
    "children",
    "age",
    "ages",
    "age restriction",
    "minimum age",
    "family-friendly",
    "service level",
)

POLICY_HINTS = (
    "deposit",
    "refund",
    "cancel",
    "cancellation",
    "payment",
    "payments",
    "terms",
    "privacy",
    "policy",
)

DOC_ORDER = ("tour", "policy", "guide")


def _ordered_unique_doc_types(doc_types: Iterable[str]) -> list[str]:
    s = {d.strip().lower() for d in doc_types if isinstance(d, str) and d.strip()}
    return [d for d in DOC_ORDER if d in s]


def _ensure_list(x: Any) -> list[Any]:
    return x if isinstance(x, list) else []


def _text_has_any(text: str, hints: Iterable[str]) -> bool:
    tl = (text or "").lower()
    return any(h in tl for h in hints)


def postprocess_retrieval_plan(plan: Any, *, question: str) -> Any:
    """
    Mutates plan in-place (simple + safe) and returns it.
    Assumes plan has attribute `.queries` which is list[dict]-like items:
      {"query": str, "doc_types": list[str], "paths_prefixes": list[str] | None}
    """
    queries = getattr(plan, "queries", None)
    if not isinstance(queries, list) or not queries:
        return plan

    q_global = question or ""

    for q in queries:
        if not isinstance(q, dict):
            continue

        q_text = (q.get("query") or "") if isinstance(q.get("query"), str) else ""
        text = f"{q_global}\n{q_text}"

        doc_types = _ensure_list(q.get("doc_types"))
        doc_types = [str(d) for d in doc_types if isinstance(d, str)]

        needs_guide = _text_has_any(text, GUIDE_HINTS)
        needs_policy = _text_has_any(text, POLICY_HINTS)

        # Force correct doc types
        if needs_guide and "guide" not in [d.lower() for d in doc_types]:
            doc_types.append("guide")
        if needs_policy and "policy" not in [d.lower() for d in doc_types]:
            doc_types.append("policy")

        # Optional: tighten guide paths when we know the topic
        paths = q.get("paths_prefixes")
        paths_list = _ensure_list(paths)
        paths_list = [str(p) for p in paths_list if isinstance(p, str) and p.strip()]

        tl = text.lower()
        if "service level" in tl:
            if GUIDE_SERVICE_LEVEL_PREFIX not in paths_list:
                paths_list.append(GUIDE_SERVICE_LEVEL_PREFIX)
        if any(k in tl for k in ("age", "kid", "child", "children", "family")):
            if GUIDE_AGES_PREFIX not in paths_list:
                paths_list.append(GUIDE_AGES_PREFIX)

        # Write back
        q["doc_types"] = _ordered_unique_doc_types(doc_types)
        q["paths_prefixes"] = paths_list or None

    return plan
