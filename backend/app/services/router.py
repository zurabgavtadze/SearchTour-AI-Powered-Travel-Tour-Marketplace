# app/services/router.py
from __future__ import annotations

import re
from typing import Any

from app.schemas.plan import Intent, RouterDecision

_TOUR_ID_RE = re.compile(r"\b[A-Z0-9]{4,}\b")  # e.g. 5DCAT

_PRICE_RE = re.compile(r"\b(price|pricing|cost|total|quote|how\s+much)\b", re.I)
_REFUND_RE = re.compile(r"\b(refund|refundable|cancel)\b", re.I)
_POLICY_RE = re.compile(r"\b(policy|terms|privacy|booking|cancellation)\b", re.I)

_TOUR_RE = re.compile(r"\b(tour|tours|trip|itinerary|days)\b", re.I)
_DEST_RE = re.compile(r"\b(georgia|armenia|france|italy|germany|spain|portugal|greece|turkey)\b", re.I)

_TRIP_STYLE_RE = re.compile(r"\b(family|small\s+group|private|adventure|luxury|budget|cultural)\b", re.I)

_GUIDE_RE = re.compile(r"\b(what does|what is|meaning of|define|definition|explain)\b", re.I)
_SUGGEST_RE = re.compile(r"\b(suggest|recommend|ideas?|best|top)\b", re.I)

_CITY_LIKE_RE = re.compile(r"^[A-Za-z][A-Za-z\-]{2,40}$")

_CITY_PREFIX_STOPWORDS = {
    "what", "where", "when", "why", "how", "which", "who",
    "privacy", "terms", "policy", "booking", "cancellation", "refund",
    "price", "pricing", "cost", "total", "quote",
}


def _lang_from_locale(locale: str | None) -> str:
    if not locale:
        return "en"
    return (locale.split("-")[0] or "en").lower()


def _needs_policy_extra(q: str) -> bool:
    # DO NOT include refund/cancel here: refund must remain tools-only per tests.
    ql = (q or "").lower()
    return any(k in ql for k in ("deposit", "payment", "payments", "terms", "privacy", "policy"))


def _needs_guide_extra(q: str) -> bool:
    ql = (q or "").lower()
    return any(k in ql for k in ("kids", "kid", "child", "children", "age", "age restriction", "service level"))


def _ordered_doc_types(doc_types: set[str]) -> list[str]:
    order = ["tour", "policy", "guide"]
    return [x for x in order if x in doc_types]


def _augment_for_composite_pricing_or_other(decision: RouterDecision, question: str) -> RouterDecision:
    """
    Add policy/guide RAG only for pricing/other flows.
    Never touch refund decisions (tests require refund => needs_rag False).
    """
    if decision.intent == Intent.refund:
        return decision

    policy = _needs_policy_extra(question)
    guide = _needs_guide_extra(question)

    if not policy and not guide:
        return decision

    doc_types = set(decision.doc_types or [])
    if decision.needs_tools:
        doc_types.add("tour")
    if policy:
        doc_types.add("policy")
    if guide:
        doc_types.add("guide")

    return RouterDecision(
        intent=decision.intent,
        doc_types=_ordered_doc_types(doc_types),
        needs_tools=decision.needs_tools,
        needs_rag=True,
        response_language=decision.response_language,
    )


def route(question: str, *, locale: str | None = None) -> RouterDecision:
    q = (question or "").strip()
    q_l = q.lower()

    tokens = re.findall(r"[A-Za-z][A-Za-z\-]{2,40}", q)
    first_token = tokens[0] if tokens else ""

    is_single_city_like = bool(_CITY_LIKE_RE.fullmatch(q)) and " " not in q

    is_city_prefix = (
        bool(first_token)
        and bool(_CITY_LIKE_RE.fullmatch(first_token))
        and first_token.isalpha()
        and first_token.lower() not in _CITY_PREFIX_STOPWORDS
        and first_token[0].isupper()
    )

    has_price = bool(_PRICE_RE.search(q))
    has_refund = bool(_REFUND_RE.search(q))
    has_policy = bool(_POLICY_RE.search(q))

    wants_guide = bool(_GUIDE_RE.search(q)) or ("service level" in q_l)

    has_tourish = (
        bool(_TOUR_RE.search(q))
        or bool(_DEST_RE.search(q))
        or bool(_TOUR_ID_RE.search(q))
        or bool(_TRIP_STYLE_RE.search(q))
        or is_single_city_like
        or is_city_prefix
    )

    # -----------------------------
    # Guide-only questions (no tour search needed)
    # Works for RU/KA/etc because router sees normalized English question.
    # -----------------------------
    guide_only_signals = (
        wants_guide
        or any(k in q_l for k in ("age", "ages", "age restriction", "minimum age", "kid", "kids", "child", "children"))
    )

    if guide_only_signals and not has_price and not has_refund and not has_policy and not has_tourish:
        return RouterDecision(
            intent=Intent.other,
            doc_types=["guide"],
            needs_tools=False,
            needs_rag=True,
            response_language=_lang_from_locale(locale),
        )

    # cancellation refund special-case
    if "cancellation" in q_l and ("refund" in q_l or "refundable" in q_l or "amount paid" in q_l or "paid" in q_l):
        return RouterDecision(
            intent=Intent.refund,
            doc_types=["policy"],
            needs_tools=True,
            needs_rag=False,
            response_language=_lang_from_locale(locale),
        )

    # refund vs policy priority
    _money_or_slot_signals = bool(re.search(r"\b(paid|amount\s+paid|€|\beur\b|\$|\b\d+\b)\b", q_l))
    _has_days_signal = bool(re.search(r"\b\d{1,3}\s+days?\b", q_l))
    _has_tour_id = bool(_TOUR_ID_RE.search(q))

    if has_refund and has_policy:
        if ("policy" in q_l or "terms" in q_l or "rules" in q_l) and not (_has_tour_id or _money_or_slot_signals or _has_days_signal):
            return RouterDecision(
                intent=Intent.policy,
                doc_types=["policy"],
                needs_tools=False,
                needs_rag=True,
                response_language=_lang_from_locale(locale),
            )

    # refund calculation flow (tests require needs_rag False)
    if has_refund:
        return RouterDecision(
            intent=Intent.refund,
            doc_types=["policy"],
            needs_tools=True,
            needs_rag=False,
            response_language=_lang_from_locale(locale),
        )

    # pricing (normally tools only, but augment if deposit/kids/etc included)
    if has_price:
        base = RouterDecision(
            intent=Intent.pricing,
            doc_types=["tour"],
            needs_tools=True,
            needs_rag=False,
            response_language=_lang_from_locale(locale),
        )
        return _augment_for_composite_pricing_or_other(base, q)

    # Mixed intent: tours + policy in one message => tools + rag
    if has_policy and not has_price and not has_refund and has_tourish:
        return RouterDecision(
            intent=Intent.other,
            doc_types=["tour", "policy", "guide"],
            needs_tools=True,
            needs_rag=True,
            response_language=_lang_from_locale(locale),
        )

    # policy-only
    if has_policy:
        return RouterDecision(
            intent=Intent.policy,
            doc_types=["policy"],
            needs_tools=False,
            needs_rag=True,
            response_language=_lang_from_locale(locale),
        )

    # other
    if has_tourish:
        wants_suggestions = bool(_SUGGEST_RE.search(q))

        if is_single_city_like or wants_suggestions:
            return RouterDecision(
                intent=Intent.other,
                doc_types=["tour", "policy", "guide"],
                needs_tools=True,
                needs_rag=True,
                response_language=_lang_from_locale(locale),
            )

        if not wants_guide:
            base = RouterDecision(
                intent=Intent.other,
                doc_types=["tour"],
                needs_tools=True,
                needs_rag=False,
                response_language=_lang_from_locale(locale),
            )
            return _augment_for_composite_pricing_or_other(base, q)

        return RouterDecision(
            intent=Intent.other,
            doc_types=["tour", "guide"],
            needs_tools=True,
            needs_rag=True,
            response_language=_lang_from_locale(locale),
        )

    return RouterDecision(
        intent=Intent.other,
        doc_types=["tour", "policy", "guide"],
        needs_tools=False,
        needs_rag=False,
        response_language=_lang_from_locale(locale),
    )


def route_with_settings(question: str, *, locale: str | None, settings: Any) -> RouterDecision:
    return route(question, locale=locale)
