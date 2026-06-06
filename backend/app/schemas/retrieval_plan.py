from __future__ import annotations

from dataclasses import dataclass
import re
from typing import Any, Iterable, Literal


from pydantic import BaseModel, ConfigDict, Field

from app.schemas.plan import DocType, RagSubQuery
from app.settings import Settings
from app.services.llm.client import get_chat_model


class RetrievalPlanModel(BaseModel):
    """
    Strict structured output from LLM.
    Keep it small + deterministic.
    """
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)

    queries: list[RagSubQuery] = Field(default_factory=list, max_length=4)


@dataclass(frozen=True, slots=True)
class RetrievalPlanResult:
    queries: list[RagSubQuery]


_PROMPT = """You are helping a Retrieval-Augmented Generation (RAG) system.

Given a user question in English, generate up to 4 focused retrieval sub-queries.
Each sub-query MUST:
- be short (<= 12 words)
- target ONE intent only
- include doc_types from: policy, guide, tour
- optionally include paths_prefixes when the query clearly targets a guide sub-area:
  - guides/why/ages
  - guides/why/trip-types
  - guides/why/travel-style
  - guides/why/service-level

Rules:
- Output ONLY valid JSON matching this schema:
  {{ "queries": [ {{ "query": "...", "doc_types": [...], "paths_prefixes": null }}, ... ] }}
- Do NOT include explanations.
- If the question is simple, return 1 query.
- If question contains pricing/refund math, do NOT create policy queries for it (tools handle math).

User question:
{question}
"""


_ALLOWED_DOC_TYPES: set[str] = {"policy", "guide", "tour"}
_ALLOWED_PREFIXES: tuple[str, ...] = (
    "guides/why/ages/",
    "guides/why/trip-types/",
    "guides/why/travel-style/",
    "guides/why/service-level/",
)

_WS = re.compile(r"\s+")


def _sanitize_queries(raw: Iterable[Any], *, fallback_question: str) -> list[RagSubQuery]:
    """
    Convert any LLM-ish output into safe RagSubQuery objects.
    - cap at 4
    - drop empties
    - doc_types must be subset of allowed
    - paths_prefixes must be allowed prefixes only, else None
    - keep queries short and stable
    """
    out: list[RagSubQuery] = []

    def _norm_query(s: str) -> str:
        s = _WS.sub(" ", (s or "").strip())
        # hard cap characters to protect vectorstore / logs
        if len(s) > 120:
            s = s[:120].rstrip()
        return s

    def _safe_doc_types(v: Any) -> list[DocType]:
        if not isinstance(v, list):
            return []
        cleaned: list[str] = []
        for x in v:
            if isinstance(x, str):
                t = x.strip().lower()
                if t in _ALLOWED_DOC_TYPES and t not in cleaned:
                    cleaned.append(t)
        # If model gave none or garbage, default to broad
        if not cleaned:
            return ["policy", "guide", "tour"]
        return cleaned  # type: ignore[return-value]

    def _safe_prefixes(v: Any) -> list[str] | None:
        if v is None:
            return None
        if not isinstance(v, list):
            return None
        cleaned: list[str] = []
        for x in v:
            if not isinstance(x, str):
                continue
            p = x.strip()
            # normalize to folder-style prefixes
            if p and not p.endswith("/"):
                p = p + "/"
            if any(p.startswith(ap) for ap in _ALLOWED_PREFIXES):
                if p not in cleaned:
                    cleaned.append(p)
        return cleaned or None

    for item in raw:
        if len(out) >= 4:
            break

        q = None
        dts = None
        pfx = None

        # handle dict OR pydantic model OR any object with attrs
        if isinstance(item, dict):
            q = item.get("query")
            dts = item.get("doc_types")
            pfx = item.get("paths_prefixes")
        else:
            q = getattr(item, "query", None)
            dts = getattr(item, "doc_types", None)
            pfx = getattr(item, "paths_prefixes", None)

        if not isinstance(q, str):
            continue
        qn = _norm_query(q)
        if not qn:
            continue

        out.append(
            RagSubQuery(
                query=qn,
                doc_types=_safe_doc_types(dts),
                paths_prefixes=_safe_prefixes(pfx),
            )
        )

    if not out:
        out = [RagSubQuery(query=_norm_query(fallback_question), doc_types=["policy", "guide", "tour"])]

    return out


async def build_retrieval_plan_async(*, settings: Settings, question: str) -> RetrievalPlanResult:
    """
    LLM → structured plan. Fail-safe: returns 1 default query if anything goes wrong.
    """
    q = (question or "").strip()
    if not q:
        return RetrievalPlanResult(queries=[])

    prompt = _PROMPT.format(question=q)
    model = get_chat_model(settings)

    try:
        msg = await model.ainvoke(prompt)
        text = getattr(msg, "content", "") or ""
        plan = RetrievalPlanModel.model_validate_json(text)

        safe = _sanitize_queries(plan.queries, fallback_question=q)
        return RetrievalPlanResult(queries=safe)

    except Exception:
        # fail-safe single query
        return RetrievalPlanResult(
            queries=[RagSubQuery(query=q, doc_types=["policy", "guide", "tour"])]
        )

