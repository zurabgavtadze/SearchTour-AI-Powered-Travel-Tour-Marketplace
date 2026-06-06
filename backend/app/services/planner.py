# app/services/planner.py
from __future__ import annotations

from typing import Any

from app.schemas.chat import ChatContext
from app.schemas.plan import (
    Plan,
    RagRetrieveAction,
    RagRetrieveArgs,
    RagSubQuery,
    RouterDecision,
    ToolRunArgs,
    ToolRunToolsAction,
)

def _norm_query(s: str) -> str:
    # normalize for dedupe: lowercase + collapse whitespace
    return " ".join((s or "").lower().split())

def _paths_prefixes_for_query(question: str, doc_types: list[str]) -> list[str] | None:
    q = (question or "").lower()

    if "guide" not in doc_types:
        return None

    if any(k in q for k in ("age", "ages", "year old", "years old", "kid", "child", "children", "teen", "minor", "16+", "12+", "6+")):
        return ["guides/why/ages/"]

    if any(k in q for k in ("small group", "private", "family", "large group")):
        return ["guides/why/trip-types/"]

    if any(k in q for k in ("adventure", "luxury", "cultural", "budget")):
        return ["guides/why/travel-style/"]

    if any(k in q for k in ("service level", "easy", "active", "pace", "difficulty")):
        return ["guides/why/service-level/"]

    return None


def _postprocess_planned_queries(
    planned: list[RagSubQuery] | list[dict],
    *,
    router_doc_types: list[str],
    original_question: str = "",
) -> list[RagSubQuery]:
    """
    Deterministic guardrails for retrieval plans:
    1) Restrict doc_types to router-allowed
    2) Add paths_prefixes for guide queries if missing
    3) Limit to max 4 queries
    """
    allowed = set(router_doc_types or ["policy", "guide", "tour"])
    out: list[RagSubQuery] = []
    seen: set[str] = set()

    for item in (planned or [])[:4]:
        if isinstance(item, dict):
            query = (item.get("query") or "").strip()
            raw_dts = list(item.get("doc_types") or [])
            pfx = item.get("paths_prefixes", None)
        else:
            query = (getattr(item, "query", "") or "").strip()
            raw_dts = list(getattr(item, "doc_types", []) or [])
            pfx = getattr(item, "paths_prefixes", None)

        if not query:
            continue
        # Let the postprocessor see the whole context (question + subquery)
        combined = f"{original_question}\n{query}".strip()
        
        key = _norm_query(query)
        if key in seen:
            continue
        seen.add(key)



        dts = [dt for dt in raw_dts if dt in allowed]
        if not dts:
            order = ["tour", "policy", "guide"]
            dts = [x for x in order if x in allowed]


        if "guide" in dts and pfx is None:
            pfx = _paths_prefixes_for_query(combined, dts)

        out.append(RagSubQuery(query=query, doc_types=dts, paths_prefixes=pfx))

    return out[:4]


def build_plan(*, question: str, decision: RouterDecision, context: ChatContext | None) -> Plan:
    _ = context

    actions: list[ToolRunToolsAction | RagRetrieveAction] = []

    if decision.needs_tools:
        actions.append(ToolRunToolsAction(args=ToolRunArgs(question=question)))

    if decision.needs_rag:
        doc_types = list(decision.doc_types)
        actions.append(
            RagRetrieveAction(
                args=RagRetrieveArgs(
                    query=question,
                    doc_types=doc_types,
                    paths_prefixes=_paths_prefixes_for_query(question, doc_types),
                )
            )
        )

    return Plan(intent=decision.intent, actions=actions, response_language=decision.response_language)


async def build_plan_async(
    *,
    question: str,
    decision: RouterDecision,
    context: ChatContext | None,
    settings: Any,
) -> tuple[Plan, dict[str, Any]]:
    trace: dict[str, Any] = {"retrieval_planning": {"enabled": False}}
    plan = build_plan(question=question, decision=decision, context=context)

    if (
        decision.needs_rag
        and getattr(settings, "enable_retrieval_planning", False)
        and getattr(settings, "enable_llm", False)
    ):
        trace["retrieval_planning"]["enabled"] = True
        try:
            from app.schemas.retrieval_plan import build_retrieval_plan_async

            rp = await build_retrieval_plan_async(settings=settings, question=question)

            planned = _postprocess_planned_queries(
                list(getattr(rp, "queries", []) or []),
                router_doc_types=list(decision.doc_types),
                original_question=question,
            )

            trace["retrieval_planning"]["queries"] = [
                {"query": q.query, "doc_types": q.doc_types, "paths_prefixes": q.paths_prefixes}
                for q in planned
            ][:4]

            if planned:
                # remove the single-query rag action
                new_actions = [
                    a for a in plan.actions
                    if not (getattr(a, "kind", None) ==  "rag" and getattr(a, "name", None) == "retrieve")
                ]
                # add multi-query rag action
                new_actions.append(
                    RagRetrieveAction(
                        args=RagRetrieveArgs(
                            queries=planned,
                            query=None,
                            doc_types=[],
                            paths_prefixes=None,
                        )
                    )
                )
                plan = Plan(intent=plan.intent, actions=new_actions, response_language=plan.response_language)

        except Exception as exc:
            trace["retrieval_planning"]["error"] = repr(exc)

    return plan, trace
