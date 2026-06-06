# app/services/executor.py
from __future__ import annotations

import inspect
import logging
import time
from collections.abc import Mapping
from typing import Any, Sequence

from app.schemas.executor import ExecResultModel
from app.schemas.tour import Tour
from app.services import rag_retrieve as rag_svc
from app.services import slot_recovery
from app.services import tools as tools_svc
from app.services.constraints import (
    applicable_age_labels,
    apply_constraints,
    extract_constraints,
)
from app.settings import Settings
from app.store import session_state

logger = logging.getLogger("searchtour.executor")


def _now_ms() -> int:
    return time.perf_counter_ns() // 1_000_000


async def _maybe_await(value: Any) -> Any:
    if inspect.isawaitable(value):
        return await value
    return value


def _get_arg(args: Any, key: str, default: Any = None) -> Any:
    """
    Backward-compatible arg reader.

    Supports:
    - dict-like args: {"query": "..."}
    - pydantic args model: args.query
    """
    if args is None:
        return default
    if isinstance(args, Mapping):
        return args.get(key, default)
    return getattr(args, key, default)

def _as_list(value: Any) -> list[Any] | None:
    if value is None:
        return None
    if isinstance(value, list):
        return value
    # allow pydantic list-like or tuples
    if isinstance(value, tuple):
        return list(value)
    return None


def _apply_constraints_to_tour_search(
    *,
    question: str,
    tool_results: dict[str, Any],
) -> None:
    ts = tool_results.get("tour_search")
    if not isinstance(ts, dict):
        return

    raw_items = ts.get("items")
    if not isinstance(raw_items, list) or not raw_items:
        return

    c = extract_constraints(question)
    if c.age is None and c.travelers is None and c.group_type is None:
        return  # nothing to enforce
    

    if c.age is not None:
        ts["applied_age_labels"] = applicable_age_labels(c.age)


    tours: list[Tour] = []
    for item in raw_items:
        if not isinstance(item, dict):
            continue
        try:
            tours.append(Tour.model_validate(item))
        except Exception:
            continue

    if not tours:
        return

    cr = apply_constraints(tours=tours, constraints=c)
    eligible_ids = {t.id for t in cr.eligible}

    filtered_items = [
        it for it in raw_items
        if isinstance(it, dict) and it.get("id") in eligible_ids
    ]

    ts["raw_count"] = len(raw_items)
    ts["count"] = len(filtered_items)
    ts["items"] = filtered_items

    ts["constraints_used"] = {
        "age": c.age,
        "travelers": c.travelers,
        "group_type": c.group_type,
    }

    ts["excluded"] = [
        {"tour_id": ex.tour_id, "reason": ex.reason}
        for ex in cr.excluded[:5]
    ]

    ts["excluded_count"] = len(cr.excluded)



def _dedupe_chunks_by_source_id(chunks: Sequence[Any]) -> list[Any]:
    """
    Keep first occurrence of each source_id (stable).
    """
    seen: set[str] = set()
    out: list[Any] = []
    for c in chunks:
        sid = getattr(c, "source_id", None)
        if not isinstance(sid, str) or not sid:
            out.append(c)
            continue
        if sid in seen:
            continue
        seen.add(sid)
        out.append(c)
    return out

def _age_prefixes_from_tool_results(tool_results: dict[str, Any]) -> list[str] | None:
    ts = tool_results.get("tour_search")
    if not isinstance(ts, dict):
        return None
    labels = ts.get("applied_age_labels")
    if not isinstance(labels, list) or not labels:
        return None
    # map labels -> actual docs paths
    base = "guides/why/ages/"
    return [f"{base}{lab}.md" for lab in labels] + [f"{base}ages-info.md"]

def _should_skip_rag_due_to_tools(tool_results: dict[str, Any]) -> bool:
    """
    Optimization: If tools already produced a definitive calculation,
    RAG retrieval is unnecessary noise/latency.
    """
    if not isinstance(tool_results, dict):
        return False

    if "price_quote" in tool_results:
        return True
    if "refund_calc" in tool_results:
        return True

    return False

async def execute_plan(
    *,
    request_id: str,
    question: str,
    plan: Any,  # Plan type (avoid import cycles)
    context: Any,  # ChatContext | None
    tour_repo: Any,
    settings: Settings,
    session_id: str | None = None,
    history: list[Any] | None = None,
) -> ExecResultModel:
    t0 = _now_ms()

    tool_results_typed: dict[str, Any] = {}
    retrieved_chunks_list: list[Any] = []

    tools_ms = 0
    rag_ms = 0

    debug_trace: dict[str, Any] = {
        "plan_intent": getattr(plan, "intent", None),
        "actions": [],
        "rag_enabled": bool(getattr(settings, "enable_rag", False)),
        "llm_enabled": bool(getattr(settings, "enable_llm", False)),
    }


    actions = list(getattr(plan, "actions", []) or [])

    logger.info(
    "request_id=%s plan_actions=%s",
    request_id,
    [(getattr(a, "kind", None), getattr(a, "name", None)) for a in actions],
)


    # Execute actions in order (important for future multi-step plans)
    for a in actions:
        kind = getattr(a, "kind", None)
        name = getattr(a, "name", None)
        debug_trace["actions"].append({"kind": kind, "name": name})


        # ---- tools ----

        if kind == "tool" and name == "run_tools":
            t_tools0 = _now_ms()
            ToolError = getattr(tools_svc, "ToolError", Exception)

            # --- pending-slot recovery (multi-turn) ---
            question_for_tools = question
            pending = session_state.get_pending(session_id) if session_id else None
            if pending:
                rr = slot_recovery.resolve_slots(
                    kind=pending.kind,
                    question=question,
                    history=history,
                    pending=pending,
                )
                if rr.has_all():
                    question_for_tools = slot_recovery.synthesize_question(rr.kind, rr.slots)

            try:
                tool_results = await _maybe_await(
                    tools_svc.run_tools(
                        question=question_for_tools,
                        context=context,
                        tour_repo=tour_repo,
                        settings=settings,
                    )
                )
            except ToolError:
                raise
            except Exception as exc:
                logger.exception("request_id=%s tools_failed err=%r", request_id, exc)
                raise

            if isinstance(tool_results, Mapping):
                # merge (later keys overwrite earlier ones)
                tool_results_typed.update(dict(tool_results))

                # ✅ V2 Step 1B: enforce constraints at truth/output level
                _apply_constraints_to_tour_search(question=question, tool_results=tool_results_typed)
                debug_trace["tool_keys"] = sorted(tool_results_typed.keys())

            else:
                logger.warning(
                    "request_id=%s tools_returned_non_mapping type=%s",
                    request_id,
                    type(tool_results),
                )

            tools_ms += _now_ms() - t_tools0
            continue

        # ---- rag ----
        if kind == "rag" and name == "retrieve":
            if not getattr(settings, "enable_rag", False):
                continue
            if _should_skip_rag_due_to_tools(tool_results_typed):
                continue

            t_rag0 = _now_ms()
            try:
                from app.store import chroma as chroma_store

                vectorstore = chroma_store.get_vectorstore(settings)

                args = getattr(a, "args", None)

                # Back-compat single query fields
                query = _get_arg(args, "query", question) or question
                doc_types = _get_arg(args, "doc_types", None)
                paths_prefixes = _get_arg(args, "paths_prefixes", None)

                # NEW: multi-query plan support
                queries = _get_arg(args, "queries", None)
                queries_list = _as_list(queries)



                # If guide docs and no explicit prefixes, auto-add age prefixes (existing behavior)
                def _maybe_fill_age_prefixes(dt: Any, pp: Any) -> Any:
                    if (
                        not pp
                        and dt
                        and isinstance(dt, (list, tuple))
                        and "guide" in dt
                    ):
                        return _age_prefixes_from_tool_results(tool_results_typed)
                    return pp

                # ---- Multi query retrieval ----
                if queries_list:
                    for sq in queries_list:
                        sq_query = _get_arg(sq, "query", None)
                        if not sq_query:
                            continue

                        sq_doc_types = _get_arg(sq, "doc_types", doc_types)
                        sq_paths_prefixes = _get_arg(sq, "paths_prefixes", paths_prefixes)
                        sq_paths_prefixes = _maybe_fill_age_prefixes(sq_doc_types, sq_paths_prefixes)

                        chunks = await _maybe_await(
                            rag_svc.retrieve(
                                query=sq_query,
                                context=context,
                                vectorstore=vectorstore,
                                doc_types=sq_doc_types if sq_doc_types else None,
                                paths_prefixes=sq_paths_prefixes,
                            )
                        )
                        retrieved_chunks_list.extend(list(chunks or []))

                else:
                    # ---- Single query retrieval (current behavior) ----
                    paths_prefixes = _maybe_fill_age_prefixes(doc_types, paths_prefixes)

                    chunks = await _maybe_await(
                        rag_svc.retrieve(
                            query=query,
                            context=context,
                            vectorstore=vectorstore,
                            doc_types=doc_types if doc_types else None,
                            paths_prefixes=paths_prefixes,
                        )
                    )
                    retrieved_chunks_list.extend(list(chunks or []))

                debug_trace["rag_chunks"] = len(retrieved_chunks_list)

            except Exception as exc:
                logger.warning("request_id=%s rag_failed err=%r", request_id, exc)
            finally:
                rag_ms += _now_ms() - t_rag0
            continue

        # Unknown action types are ignored (forward-compatible)

    retrieved_chunks_list = _dedupe_chunks_by_source_id(retrieved_chunks_list)

    t1 = _now_ms()
    logger.info(
        "request_id=%s exec_ok actions=%d tools=%d chunks=%d total_ms=%d",
        request_id,
        len(actions),
        len(tool_results_typed),
        len(retrieved_chunks_list),
        t1 - t0,
    )

    return ExecResultModel(
        tool_results=tool_results_typed,
        retrieved_chunks=retrieved_chunks_list,
        tools_ms=tools_ms,
        rag_ms=rag_ms,
        missing_inputs=[],
        debug_trace=debug_trace,
    )

