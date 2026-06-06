from __future__ import annotations

import inspect
import logging
import time
import uuid
import asyncio

from dataclasses import dataclass
from typing import Any, Final, Protocol, cast
from app.services.llm.translator import normalize_input_async


from fastapi import APIRouter, Depends, HTTPException, Request, Response, status

from app.schemas.chat import (
    ChatContext,
    ChatRequest,
    ChatResponse,
)
from app.services import executor as executor_svc
from app.services import planner as planner_svc
from app.services import router as router_svc
from app.services import sources as sources_svc
from app.services import tools as tools_svc
from app.settings import Settings, get_settings
from app.services.lcel_pipeline import run_lcel_pipeline
from app.services.chat_core import build_chat_response




logger = logging.getLogger("searchtour.api.chat")
router = APIRouter(tags=["chat"])

X_REQUEST_ID: Final[str] = "x-request-id"

# ---- Optional dependency: rate limiting (chat should not hard-break early on) ----
# ---- Optional dependency: rate limiting (chat should not hard-break early on) ----
try:
    from app.observability.rate_limit import get_write_rate_limit, rate_limit_dependency

    async def chat_rate_limit(
        request: Request,
        response: Response,
        settings: Settings = Depends(get_settings),
    ) -> None:
        dep = rate_limit_dependency(get_write_rate_limit, scope="chat")

        # IMPORTANT: in this repo the dependency expects (request, settings)
        try:
            out = dep(request, settings)
        except TypeError:
            # fallback for implementations that only accept request
            out = dep(request)

        await _maybe_await(out)

except Exception:  # pragma: no cover
    async def chat_rate_limit(
        request: Request,
        response: Response,
        settings: Settings = Depends(get_settings),
    ) -> None:
        return None


@dataclass(frozen=True, slots=True)
class RequestContext:
    request_id: str
    client_host: str | None
    user_agent: str | None


def _build_request_context(request: Request) -> RequestContext:
    rid = (request.headers.get(X_REQUEST_ID) or "").strip() or uuid.uuid4().hex
    client = request.client.host if request.client else None
    ua = request.headers.get("user-agent")
    return RequestContext(request_id=rid, client_host=client, user_agent=ua)


def _now_ms() -> int:
    return time.perf_counter_ns() // 1_000_000


async def _maybe_await(value: Any) -> Any:
    if inspect.isawaitable(value):
        return await value
    return value


def _validate_question(question: str, *, settings: Settings) -> str:
    q = (question or "").strip()
    if not q:
        raise HTTPException(status_code=422, detail="Question is empty.")

    max_chars = getattr(settings, "max_question_chars", 2000)
    if len(q) > max_chars:
        raise HTTPException(status_code=413, detail=f"Question too long (max {max_chars} chars).")

    return q


def _safe_preview(text: str, n: int = 200) -> str:
    t = (text or "").replace("\n", " ").strip()
    return t if len(t) <= n else (t[:n] + "…")


@dataclass(slots=True)
class ChatPipeline:
    """
    Orchestration only:
    - router -> planner -> executor (tools + rag)
    - llm composes text (optional)
    - citations built after answer exists
    """

    settings: Settings

    async def run(self, req: ChatRequest, *, ctx: RequestContext) -> ChatResponse:
        question_raw = _validate_question(req.question, settings=self.settings)

        # Ensure context exists early (B plan)
        if req.context is None:
            req.context = ChatContext(tour_id=req.tour_id)
        elif req.context.tour_id is None and req.tour_id is not None:
            req.context.tour_id = req.tour_id

        trace: dict[str, Any] = {}

       # --- Phase 1: normalize BEFORE router/tools/RAG ---
        norm = await normalize_input_async(settings=self.settings, question=question_raw)
        req.context.user_language = norm.user_language
        req.context.original_text = norm.original_text
        req.context.question_en = norm.question_en

        question = norm.question_en  # downstream uses English

        trace["normalize"] = {
            "user_language": norm.user_language,
            "confidence": norm.confidence,
            "question_en_preview": (norm.question_en or "")[:120],
        }


        logger.info(
            "normalize user_lang=%s conf=%s q_en=%r",
            norm.user_language,
            norm.confidence,
            (norm.question_en or "")[:120],
        )


        # 1) Router -> Decision
        locale = req.context.locale if req.context is not None else None
        decision = router_svc.route_with_settings(
            question,
            locale=locale,
            settings=self.settings,
        )
        trace["router"] = {
            "intent": getattr(decision, "intent", None),
            "needs_tools": getattr(decision, "needs_tools", None),
            "needs_rag": getattr(decision, "needs_rag", None),
            "doc_types": getattr(decision, "doc_types", None),
        }

        # 2) Planner -> Plan (+ planner trace)
        plan, plan_trace = await planner_svc.build_plan_async(
            question=question,
            decision=decision,
            context=req.context,
            settings=self.settings,
        )
        trace["planner"] = plan_trace

        logger.info("retrieval_planning trace=%s", trace.get("planner"))

        plan_dump = getattr(plan, "model_dump", None)
        plan_repr = plan_dump() if callable(plan_dump) else repr(plan)

        logger.info(
            "request_id=%s decision=%s needs_tools=%s needs_rag=%s plan=%s",
            ctx.request_id,
            getattr(decision, "intent", None),
            getattr(decision, "needs_tools", None),
            getattr(decision, "needs_rag", None),
            plan_repr,
        )

        # 3) Structured truth (tours repo)
        try:
            tour_repo = await _maybe_await(sources_svc.get_tour_repo(self.settings))
        except Exception as exc:
            logger.exception("request_id=%s tours_repo_init_failed err=%r", ctx.request_id, exc)
            raise HTTPException(status_code=500, detail="Failed to load tours data.") from exc

        # 4) Execute plan (tools + rag)
        timeout_s = int(getattr(self.settings, "chat_exec_timeout_s", 15))

        try:
            exec_result = await asyncio.wait_for(
                executor_svc.execute_plan(
                    request_id=ctx.request_id,
                    question=question,
                    plan=plan,
                    context=req.context,
                    tour_repo=tour_repo,
                    settings=self.settings,
                    session_id=req.session_id,
                    history=req.history,
                ),
                timeout=timeout_s,
            )
        except asyncio.TimeoutError:
            logger.exception("request_id=%s execute_plan_timeout timeout_s=%d", ctx.request_id, timeout_s)
            raise HTTPException(
                status_code=504,
                detail="Chat execution timed out (LLM/tools may be stuck).",
            )
        except getattr(tools_svc, "ToolError", Exception) as exc:
            raise HTTPException(status_code=400, detail=str(exc)) from exc
        except Exception as exc:
            logger.exception("request_id=%s executor_failed err=%r", ctx.request_id, exc)
            raise HTTPException(status_code=500, detail="Execution failed.") from exc

        trace["executor"] = getattr(exec_result, "debug_trace", None) or {}
        trace["timings_ms"] = {
            "tools_ms": getattr(exec_result, "tools_ms", None),
            "rag_ms": getattr(exec_result, "rag_ms", None),
        }

        tool_results_typed = exec_result.tool_results
        retrieved_chunks = exec_result.retrieved_chunks

        # 5) Compose final response
        resp = await build_chat_response(
            request_id=ctx.request_id,
            question=question,
            intent=decision.intent,
            tool_results=tool_results_typed,
            retrieved_chunks=retrieved_chunks,
            settings=self.settings,
            user_language=(req.context.user_language if req.context else None),
            original_text=req.context.original_text if req.context else None,
            debug_trace=trace,
        )

        return resp


@dataclass
class LCELPipelineAdapter:
    settings: Settings

    async def run(self, req: ChatRequest, *, ctx: RequestContext) -> ChatResponse:
        # run_lcel_pipeline is async in prod, but tests may monkeypatch it with a sync function
        result = run_lcel_pipeline(
            request_id=ctx.request_id,
            question=req.question,
            context=req.context,
            settings=self.settings,
        )
        return cast(ChatResponse, await _maybe_await(result))


class ChatPipelineProtocol(Protocol):
    async def run(self, req: ChatRequest, *, ctx: RequestContext) -> ChatResponse: ...



def get_pipeline(settings: Settings = Depends(get_settings)) -> ChatPipelineProtocol:
    if settings.enable_lcel:
        return LCELPipelineAdapter(settings=settings)
    return ChatPipeline(settings=settings)


@router.post(
    "/chat",
    response_model=ChatResponse,
    status_code=status.HTTP_200_OK,
    dependencies=[Depends(chat_rate_limit)],
)
async def chat(
    req: ChatRequest,
    request: Request,
    response: Response,
    pipeline: ChatPipelineProtocol = Depends(get_pipeline),
) -> ChatResponse:
    ctx = _build_request_context(request)
    response.headers[X_REQUEST_ID] = ctx.request_id

    # Bridge frontend fields into context (Single Source of Truth: context drives tools/RAG)
    if req.context is None:
        req.context = ChatContext(tour_id=req.tour_id)
    elif req.context.tour_id is None and req.tour_id is not None:
        req.context.tour_id = req.tour_id

    return await pipeline.run(req, ctx=ctx) 
