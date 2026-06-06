# app/services/chat_core.py
from __future__ import annotations

import inspect
import logging
from typing import Any, Dict, Mapping, Sequence

from app.schemas.chat import ChatMeta, ChatResponse, ToolName, ToolResult, ToolResultStatus
from app.schemas.plan import Intent
from app.services import citations as citations_svc
from app.services import llm as llm_svc
from app.services.response_composer import NO_INFO_MESSAGE, compose_answer
from app.settings import Settings
from app.services.llm.translator import translate_text_async, TranslationError

logger = logging.getLogger("searchtour.services.chat_core")


async def _maybe_await(value: Any) -> Any:
    if inspect.isawaitable(value):
        return await value
    return value

def _should_translate(target_lang: str | None) -> bool:
    if not target_lang:
        return False
    lang = target_lang.strip().lower()
    return lang not in ("en", "en-us", "en-gb", "unknown")

def _build_tools(tool_results: Mapping[str, Any], *, request_id: str) -> list[ToolResult]:
    tools: list[ToolResult] = []
    for name, output in tool_results.items():
        try:
            tool_name = ToolName(name)
        except ValueError:
            logger.warning("request_id=%s unknown_tool_name=%r", request_id, name)
            continue

        tools.append(
            ToolResult(
                name=tool_name,
                status=ToolResultStatus.ok,
                output=output if isinstance(output, dict) else {"value": output},
                error=None,
            )
        )
    return tools


def _looks_like_chunk(obj: Any) -> bool:
    source_id = getattr(obj, "source_id", None)
    text = getattr(obj, "text", None)
    return isinstance(source_id, str) and isinstance(text, str)

def _has_any_citation_markers(text: str) -> bool:
    """
    Minimal guard: if model gives an answer without any markers, we treat it as unsafe.
    Markers are injected later too, but LLM must include at least one when evidence exists.
    """
    if not isinstance(text, str) or not text.strip():
        return False

    # Tool markers
    if "[tool:" in text:
        return True

    # Context markers (your chunk ids)
    if "[policy:" in text or "[guide:" in text or "[tour:" in text:
        return True

    return False



async def build_chat_response(
    *,
    request_id: str,
    question: str,
    intent: Intent,
    tool_results,
    retrieved_chunks,
    settings,
    user_language: str | None = None,
    original_text: str | None = None,
    debug_trace: dict | None = None,
) -> ChatResponse:
    tool_results_typed = dict(tool_results)
    chunks = [c for c in (retrieved_chunks or []) if _looks_like_chunk(c)]

    def _wants_policy(q: str) -> bool:
        ql = q.lower()
        return any(
            k in ql
            for k in (
                "policy",
                "refund",
                "cancellation",
                "cancel",
                "terms",
                "privacy",
                "payments",
            )
        )

    # V2 gating: for general tour discovery, don't include policy chunks unless asked
    if intent == Intent.other and not _wants_policy(question):
        chunks = [
            c
            for c in chunks
            if not str(getattr(c, "source_id", "")).startswith("policy:")
        ]

    def _deterministic_answer() -> str:
        if intent == Intent.policy and not chunks:
            return (
                "I couldn’t find relevant policy text in our documents for that question.\n"
                "Try asking about booking cancellations, payments, or share the specific policy page/section."
            )

        composed = compose_answer(
            intent=intent,
            question=question,
            tool_results=tool_results_typed,
            retrieved_chunks=chunks,
        )

        if composed == NO_INFO_MESSAGE:
            return llm_svc.fallback_answer(
                question=question,
                tool_results=tool_results_typed,
                retrieved_chunks=chunks,
            )

        return composed

    # ---- 1) Answer selection ----
    if intent == Intent.refund and "refund_calc" not in tool_results_typed:
        # If we also have RAG evidence (policy/guide chunks), answer the question instead of
        # forcing the refund calculation form.
        if chunks:
            answer = _deterministic_answer()
        else:
            answer = (
                "To calculate your refund, please provide:\n"
                "- paid amount\n"
                "- days before departure\n"
                "- tour id\n\n"
                "Example: I paid 1000 and cancel 10 days before departure for tour 5DCAT"
            )



    elif intent == Intent.pricing and "price_quote" not in tool_results_typed:
        # If we already have ANY evidence (RAG chunks) or a tour_search result,
        # do NOT force the pricing form. Respond with what we know + ask a focused follow-up.
        tour_search = tool_results_typed.get("tour_search") or {}
        tour_items = (tour_search.get("items") if isinstance(tour_search, dict) else None) or []

        if chunks or tour_items:
            answer = _deterministic_answer()
        else:
            answer = (
                "To calculate the price, please provide:\n"
                "- tour id\n"
                "- number of travelers\n\n"
                "Example: Price for 4 travelers on tour 5DCAT"
            )


    elif getattr(settings, "enable_llm", False) and (chunks or tool_results_typed):
        LLMError = getattr(llm_svc, "LLMError", Exception)
        try:
            prompt = llm_svc.build_prompt(
                settings=settings,
                question=question,
                retrieved_chunks=chunks,
                tool_results=tool_results_typed,
            )
            answer = await _maybe_await(
                llm_svc.generate_answer(settings=settings, prompt=prompt)
            )
            # Citation enforcement guard:
            # If we had evidence but the model produced no markers, fall back to deterministic answer.
            if (chunks or tool_results_typed) and not _has_any_citation_markers(answer):
                logger.warning("request_id=%s llm_answer_missing_markers_fallback", request_id)
                answer = _deterministic_answer()


        except LLMError as exc:
            logger.warning("request_id=%s llm_failed err=%r", request_id, exc)
            answer = _deterministic_answer()
    else:
        answer = _deterministic_answer()

    # ---- 2) Citations ----
    try:
        has_source_ids = bool(citations_svc.extract_source_ids(answer))

        if chunks and not has_source_ids:
            citations = citations_svc.format_citations(
                chunks,
                answer=None,
                options=citations_svc.CitationBuildOptions(include_unreferenced=True),
            )
            answer = citations_svc.inject_citation_markers(answer, citations)
        else:
            citations = citations_svc.format_citations(chunks, answer=answer)

    except Exception as exc:
        logger.warning("request_id=%s citations_failed err=%r", request_id, exc)
        citations = []


    # ---- 2.5) Optional translation (after citations are injected) ----
    answer_final = answer  # answer already contains [policy:..] markers etc.

    if _should_translate(user_language):
        try:
            tr = await translate_text_async(
                settings=settings,
                text=answer_final,
                target_language=user_language.strip().lower(),
                source_language="en",
            )
            answer_final = tr.text

            if debug_trace is not None:
                debug_trace.setdefault("localize", {})
                debug_trace["localize"].update(
                    {"translated": True, "target_language": user_language}
                )

        except TranslationError as exc:
            # fail-safe: return English, but record why
            logger.warning("request_id=%s translation_failed err=%r", request_id, exc)
            if debug_trace is not None:
                debug_trace.setdefault("localize", {})
                debug_trace["localize"].update(
                    {"translated": False, "error": repr(exc)}
                )


    # Enforce output length AFTER translation (so we always respect UX contract)
    max_out = int(getattr(settings, "max_answer_chars", 8000))
    if len(answer_final) > max_out:
        answer_final = answer_final[: max_out - 1].rstrip() + "…"




    # ---- 3) Tools + meta ----
    tools = _build_tools(tool_results_typed, request_id=request_id)

    meta = ChatMeta(
        request_id=request_id,
        retrieved_chunks=len(chunks),
        model=getattr(settings, "chat_model", None),

        # ✅ These 3 should ALWAYS be visible (safe + useful)
        user_language=user_language,
        original_text=original_text,
        question_en=question,

        # ✅ debug_trace gated by feature flag
        debug_trace=debug_trace if getattr(settings, "enable_debug_trace", False) else None,
    )


    return ChatResponse(answer=answer_final, citations=citations, tools=tools, meta=meta)

