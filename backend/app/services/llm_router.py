# app/services/llm_router.py
from __future__ import annotations

import json
import logging

from langchain_core.prompts import ChatPromptTemplate

from app.schemas.plan import RouterDecision
from app.settings import Settings

logger = logging.getLogger("searchtour.llm_router")


class LLMRouterError(RuntimeError):
    """Raised when LLM router fails to produce a valid RouterDecision."""


# IMPORTANT:
# LangChain uses .format() templating, so any literal { or } in the prompt must be escaped as {{ or }}.
_ROUTER_SYSTEM = """\
You are a routing classifier for SearchTour backend.

You MUST output ONLY valid JSON that matches this schema:

{{
  "intent": "refund" | "pricing" | "policy" | "other",
  "doc_types": ["policy" | "guide" | "tour", ...],
  "needs_tools": boolean,
  "needs_rag": boolean,
  "response_language": "en" | "ka" | "..."   // 2-8 chars
}}

Rules:
- Prefer "policy" intent for cancellation/refund terms & conditions questions.
- Prefer "pricing" intent for price/quote/cost questions.
- Prefer "refund" only when user asks to calculate refund or asks about refund amount.
- If unsure, use intent="other".
- doc_types should be conservative: pick the minimum needed.
- If intent is "policy" => usually needs_rag=true, needs_tools=false.
- If intent is "pricing" or "refund" => usually needs_tools=true.
- response_language should be derived from locale if given (e.g., "en-US" -> "en"), else "en".
Return ONLY JSON. No markdown. No extra text.
"""

_ROUTER_USER = """\
question: {question}
locale: {locale}
"""

_prompt = ChatPromptTemplate.from_messages(
    [
        ("system", _ROUTER_SYSTEM),
        ("human", _ROUTER_USER),
    ]
)


def _lang_from_locale(locale: str | None) -> str:
    if not locale:
        return "en"
    lang = str(locale).split("-")[0].strip().lower()
    return lang or "en"


def _parse_router_json(text: str) -> RouterDecision:
    try:
        data = json.loads(text)
    except Exception as exc:
        raise LLMRouterError(f"LLM router returned non-JSON: {text!r}") from exc

    try:
        return RouterDecision.model_validate(data)
    except Exception as exc:
        raise LLMRouterError(f"LLM router returned invalid RouterDecision: {data!r}") from exc


def _get_router_model(settings: Settings):
    # Import here to avoid circular imports during app startup.
    from app.services import llm as llm_svc

    model = llm_svc.get_chat_model(settings)

    # Best-effort deterministic routing
    try:
        model.temperature = 0 
    except Exception:
        pass
    return model


def route_llm(*, question: str, locale: str | None, settings: Settings) -> RouterDecision:
    model = _get_router_model(settings)

    msgs = _prompt.format_messages(question=question.strip(), locale=locale or "")
    msg = model.invoke(msgs)

    decision = _parse_router_json((msg.content or "").strip())

    # Guard against LLM forgetting
    if not decision.response_language:
        decision.response_language = _lang_from_locale(locale)

    return decision
