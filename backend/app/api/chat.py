from __future__ import annotations

import inspect
import logging
import time
import uuid
import re
from dataclasses import dataclass
from typing import Any, Final, Mapping, Sequence

from fastapi import APIRouter, Depends, HTTPException, Request, Response, status

from app.schemas.chat import ChatRequest, ChatResponse, ChatContext, ChatMeta, ToolResult, ToolResultStatus, ToolName
from app.settings import Settings, get_settings
from app.services import citations as citations_svc
from app.services import llm as llm_svc
from app.services import rag_retrieve as rag_svc
from app.services import sources as sources_svc
from app.services import tools as tools_svc

logger = logging.getLogger("searchtour.api.chat")
router = APIRouter(tags=["chat"])

X_REQUEST_ID: Final[str] = "x-request-id"

_POLICY_RE = re.compile(r"\b(policy|cancellation|refund|terms|privacy)\b", re.I)

def is_policy_question(q: str) -> bool:
    return bool(_POLICY_RE.search(q))


# ---- Optional dependency: rate limiting (chat should not hard-break early on) ----
try:
    from app.observability.rate_limit import get_chat_rate_limit, rate_limit_dependency  # type: ignore

    async def chat_rate_limit(
        request: Request,
        response: Response,
        settings: Settings = Depends(get_settings),
    ) -> None:
        dep = rate_limit_dependency(get_chat_rate_limit(settings))
        await dep(request, response)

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

    max_chars = getattr(settings, "max_question_chars", 4000)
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
    - tools.py => deterministic truth
    - rag_retrieve.py => narrative truth retrieval
    - llm.py => language formatting
    - citations.py => explainability output
    """

    settings: Settings

    async def run(self, req: ChatRequest, *, ctx: RequestContext) -> ChatResponse:
        t0 = _now_ms()
        question = _validate_question(req.question, settings=self.settings)

        # 1) Structured truth (tours)
        try:
            tour_repo = await _maybe_await(sources_svc.get_tour_repo(self.settings))
        except Exception as exc:
            logger.exception("request_id=%s tours_repo_init_failed err=%r", ctx.request_id, exc)
            raise HTTPException(status_code=500, detail="Failed to load tours data.") from exc

        # 2) Tools (deterministic)
        t_tools0 = _now_ms()
        ToolError = getattr(tools_svc, "ToolError", Exception)
        try:
            tool_results = await _maybe_await(
                tools_svc.run_tools(
                    question=question,
                    context=req.context,
                    tour_repo=tour_repo,
                    settings=self.settings,
                )
            )
        except ToolError as exc:
            raise HTTPException(status_code=400, detail=str(exc)) from exc
        except Exception as exc:
            logger.exception("request_id=%s tools_failed err=%r", ctx.request_id, exc)
            raise HTTPException(status_code=500, detail="Tool execution failed.") from exc
        t_tools1 = _now_ms()

        if not isinstance(tool_results, Mapping):
            logger.warning("request_id=%s tools_returned_non_mapping type=%s", ctx.request_id, type(tool_results))
            tool_results_typed: Mapping[str, Any] = {}
        else:
            tool_results_typed = tool_results


        # 3) RAG (soft fail)
        retrieved_chunks: Sequence[Any] = ()
        t_rag0 = _now_ms()
        if getattr(self.settings, "enable_rag", False):
            try:
                from app.store import chroma as chroma_store

                vectorstore = chroma_store.get_vectorstore(self.settings)
                retrieved_chunks = rag_svc.retrieve(
                    query=question,
                    context=req.context,
                    vectorstore=vectorstore,
                )
            except Exception as exc:
                logger.warning("request_id=%s rag_failed err=%r", ctx.request_id, exc)
                retrieved_chunks = ()
        t_rag1 = _now_ms()


        # 4) Build answer (LLM or deterministic)
        t_llm0 = _now_ms()
        answer: str  # ensure defined in all branches

        if getattr(self.settings, "enable_llm", False):
            LLMError = getattr(llm_svc, "LLMError", Exception)
            try:
                prompt = llm_svc.build_prompt(
                    settings=self.settings,
                    question=question,
                    retrieved_chunks=retrieved_chunks,
                    tool_results=tool_results_typed,
                )
                answer = await _maybe_await(
                    llm_svc.generate_answer(
                        settings=self.settings,
                        prompt=prompt,
                    )
                )
            except LLMError as exc:
                logger.warning("request_id=%s llm_failed err=%r", ctx.request_id, exc)
                answer = llm_svc.fallback_answer(
                    question=question,
                    tool_results=tool_results_typed,
                    retrieved_chunks=retrieved_chunks,
                )
        else:
            # No LLM: if policy question and we have chunks, answer from chunks
            if is_policy_question(question) and retrieved_chunks:
                answer = llm_svc.answer_from_chunks(
                    question=question,
                    retrieved_chunks=retrieved_chunks,
                )
            else:
                answer = llm_svc.fallback_answer(
                    question=question,
                    tool_results=tool_results_typed,
                    retrieved_chunks=retrieved_chunks,
                )

        t_llm1 = _now_ms()

        # 5) Citations (build AFTER answer exists)
        try:
            citations = citations_svc.format_citations(retrieved_chunks, answer=answer)
        except Exception as exc:
            logger.warning("request_id=%s citations_failed err=%r", ctx.request_id, exc)
            citations = []

        t1 = _now_ms()
        timings = {
            "total_ms": t1 - t0,
            "tools_ms": t_tools1 - t_tools0,
            "rag_ms": t_rag1 - t_rag0,
            "llm_ms": t_llm1 - t_llm0,
        }

        logger.info(
            "request_id=%s chat_ok timings=%s q=%s tools=%s chunks=%d",
            ctx.request_id,
            timings,
            _safe_preview(question),
            list(tool_results_typed.keys()),
            len(retrieved_chunks),
        )

        tools: list[ToolResult] = []
        for name, output in tool_results_typed.items():
            try:
                tool_name = ToolName(name)
            except ValueError:
                logger.warning("request_id=%s unknown_tool_name=%r", ctx.request_id, name)
                continue

            tools.append(
                ToolResult(
                    name=tool_name,
                    status=ToolResultStatus.ok,
                    output=output if isinstance(output, dict) else {"value": output},
                    error=None,
                )
            )


        meta = ChatMeta(
            request_id=ctx.request_id,
            retrieved_chunks=len(retrieved_chunks),
            model=getattr(self.settings, "chat_model", None),
        )

        return ChatResponse(
            answer=answer,
            citations=citations,
            tools=tools,
            meta=meta,
        )



def get_pipeline(settings: Settings = Depends(get_settings)) -> ChatPipeline:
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
    pipeline: ChatPipeline = Depends(get_pipeline),
) -> ChatResponse:
    ctx = _build_request_context(request)
    response.headers[X_REQUEST_ID] = ctx.request_id
    # ---- bridge frontend fields into context (Single Source of Truth: context drives tools/RAG) ----
    if req.context is None:
        req.context = ChatContext(tour_id=req.tour_id)
    elif req.context.tour_id is None and req.tour_id is not None:
        req.context.tour_id = req.tour_id

    return await pipeline.run(req, ctx=ctx)
