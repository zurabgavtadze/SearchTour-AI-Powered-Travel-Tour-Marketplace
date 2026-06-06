# app/services/lcel_pipeline.py
from __future__ import annotations

import inspect
import logging
from collections.abc import Mapping, Sequence
from typing import Any, Awaitable, Callable, cast

from langchain_core.runnables import RunnableLambda, RunnablePassthrough

from app.schemas.chat import ChatResponse
from app.services import executor as executor_svc
from app.services import planner as planner_svc
from app.services import router as router_svc
from app.services import sources as sources_svc
from app.settings import Settings
from app.services.chat_core import build_chat_response

logger = logging.getLogger("searchtour.lcel_pipeline")


async def _maybe_await(value: Any) -> Any:
    if inspect.isawaitable(value):
        return await value
    return value


# A helper type: a sync callable returning an awaitable (mypy-friendly)
AsyncFn = Callable[[dict[str, Any]], Awaitable[Any]]


def _build_lcel_graph(*, request_id: str, settings: Settings):
    """
    Build a single LCEL runnable graph.
    Input shape: {"question": str, "context": Any, "locale": str|None}
    Output: ChatResponse
    """

    route_step = RunnableLambda(
        lambda x: {
            **x,
            "decision": router_svc.route_with_settings(
                x["question"],
                locale=x.get("locale"),
                settings=settings,
            ),
        }
    )

    plan_step = RunnableLambda(
        lambda x: {
            **x,
            "plan": planner_svc.build_plan(
                question=x["question"],
                decision=x["decision"],
                context=x.get("context"),
            ),
        }
    )

    async def _exec_async(x: dict[str, Any]) -> dict[str, Any]:
        tour_repo = await _maybe_await(sources_svc.get_tour_repo(settings))
        exec_result = await executor_svc.execute_plan(
            request_id=request_id,
            question=x["question"],
            plan=x["plan"],
            context=x.get("context"),
            tour_repo=tour_repo,
            settings=settings,
        )
        return {**x, "exec_result": exec_result}

    # Wrap async fn in a sync callable returning an awaitable (typed)
    exec_step: RunnableLambda = RunnableLambda(cast(AsyncFn, _exec_async))

    async def _to_response_async(x: dict[str, Any]) -> ChatResponse:
        exec_result = x["exec_result"]
        tool_results_typed: Mapping[str, Any] = exec_result.tool_results
        retrieved_chunks: Sequence[Any] = exec_result.retrieved_chunks

        logger.info(
            "request_id=%s lcel_ok tools=%s chunks=%d",
            request_id,
            list(tool_results_typed.keys()),
            len(retrieved_chunks),
        )

        resp = await build_chat_response(
            request_id=request_id,
            question=x["question"],
            intent=x["decision"].intent,
            tool_results=tool_results_typed,
            retrieved_chunks=retrieved_chunks,
            settings=settings,
        )
        return resp

    response_step: RunnableLambda = RunnableLambda(cast(AsyncFn, _to_response_async))

    return RunnablePassthrough() | route_step | plan_step | exec_step | response_step


async def run_lcel_pipeline(
    *,
    request_id: str,
    question: str,
    context: Any,  # ChatContext | None
    settings: Settings,
) -> ChatResponse:
    """
    LCEL pipeline as a single composed graph.
    """
    locale = getattr(context, "locale", None) if context is not None else None
    graph = _build_lcel_graph(request_id=request_id, settings=settings)

    out = await _maybe_await(graph.ainvoke({"question": question, "context": context, "locale": locale}))
    # mypy: ainvoke returns Any, but we know this pipeline ends in ChatResponse
    return cast(ChatResponse, out)
