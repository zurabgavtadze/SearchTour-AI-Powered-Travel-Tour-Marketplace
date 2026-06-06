# app/services/response_composer.py
from __future__ import annotations
import re

from dataclasses import dataclass

from app.schemas.plan import Intent
from app.schemas.tour import Tour
from typing import Any, Mapping, Sequence


NO_INFO_MESSAGE = (
    "I couldn’t find enough information to answer that. "
    "Try asking for a specific tour id, destination, or policy topic."
)

_TRAVELERS_RE = re.compile(
    r"\b(?P<n>\d{1,2})\s*(people|persons|person|traveler|travelers|pax)\b",
    re.IGNORECASE,
)

def _collapse_ws(s: str) -> str:
    return " ".join((s or "").split())


def _clip(s: str, max_chars: int) -> str:
    s = (s or "").strip()
    if max_chars <= 0:
        return ""
    if len(s) <= max_chars:
        return s
    if max_chars <= 1:
        return s[:max_chars]
    return s[: max_chars - 1].rstrip() + "…"


def _extract_travelers(question: str) -> int | None:
    q = (question or "").strip()
    if not q:
        return None

    m = _TRAVELERS_RE.search(q)
    if not m:
        return None

    try:
        n = int(m.group("n"))
    except Exception:
        return None

    if 1 <= n <= 50:
        return n
    return None


def _format_money(x: Any) -> str:
    # prints "7200" instead of "7200.0" if it's a whole number
    try:
        v = float(x)
    except Exception:
        return str(x)
    if v.is_integer():
        return str(int(v))
    return f"{v:.2f}".rstrip("0").rstrip(".")


def _looks_like_chunk(obj: Any) -> bool:
    sid = getattr(obj, "source_id", None)
    text = getattr(obj, "text", None)
    return isinstance(sid, str) and isinstance(text, str)


def _chunk_doc_type(obj: Any) -> str | None:
    """
    Prefer explicit doc_type, but fall back to inferring from source_id prefix:
      policy:abc -> policy
      guide:xyz  -> guide
      tour:123   -> tour
    """
    dt = getattr(obj, "doc_type", None)
    if isinstance(dt, str) and dt.strip():
        return dt.strip()

    sid = getattr(obj, "source_id", None)
    if isinstance(sid, str) and ":" in sid:
        prefix = sid.split(":", 1)[0].strip()
        if prefix:
            return prefix

    return None


def _chunk_marker(obj: Any) -> str:
    """
    Marker used inside answer text: [policy:abc]
    Rule: ALWAYS prefer obj.source_id if available.
    Only fall back to doc_type+doc_id when source_id is missing.
    """
    sid = getattr(obj, "source_id", None)
    if isinstance(sid, str) and sid.strip():
        return sid.strip()

    dt = _chunk_doc_type(obj)

    doc_id = getattr(obj, "doc_id", None) or getattr(obj, "chunk_id", None)
    if isinstance(dt, str) and dt and isinstance(doc_id, str) and doc_id:
        return f"{dt}:{doc_id}"

    return ""


def _summarize_chunks(
    chunks: Sequence[Any],
    *,
    doc_type: str | None,
    max_chars: int,
    max_chunks: int = 2,
) -> str | None:
    if doc_type is None:
        picked = [c for c in chunks if _looks_like_chunk(c)]
    else:
        picked = [c for c in chunks if _looks_like_chunk(c) and _chunk_doc_type(c) == doc_type]

    lines: list[str] = []
    for c in picked[:max_chunks]:
        text = _collapse_ws(getattr(c, "text", "") or "")
        if not text:
            continue

        marker = _chunk_marker(c)
        overhead = len("- ") + len(" [") + len(marker) + len("]")
        snippet_max = max(0, max_chars - overhead)
        snippet = _clip(text, max_chars=snippet_max)
        lines.append(f"- {snippet} [{marker}]")

    return "\n".join(lines) if lines else None

def _safe_list(obj: Any) -> list[Any]:
    return obj if isinstance(obj, list) else []


def _kv_title(x: Any) -> str | None:
    if not isinstance(x, dict):
        return None
    t = x.get("title")
    if isinstance(t, str) and t.strip():
        return t.strip()
    return None


def _format_itinerary_brief(itin: Any, *, max_days: int = 2) -> str | None:
    days = _safe_list(itin)
    if not days:
        return None

    out: list[str] = []
    for d in days[:max_days]:
        if not isinstance(d, dict):
            continue
        day_no = d.get("day")
        title = d.get("title") if isinstance(d.get("title"), str) else ""
        frm = d.get("from_city") if isinstance(d.get("from_city"), str) else ""
        to = d.get("to_city") if isinstance(d.get("to_city"), str) else ""

        bits: list[str] = []
        if frm.strip() or to.strip():
            route = f"{frm.strip()} → {to.strip()}".strip(" →")
            if route:
                bits.append(route)
        if title.strip():
            bits.append(title.strip())

        if bits:
            prefix = f"Day {day_no}" if isinstance(day_no, int) else "Day"
            out.append(f"{prefix}: " + " — ".join(bits))

    return "; ".join(out) if out else None



def _format_tours(tool_results: Mapping[str, Any], *, question: str, max_chars: int) -> str | None:
    """
    Presentation-only.
    - If tool_results has tours -> render them.
    - If zero tours AND constraints_used exists -> show constraint mismatch message.
    - If zero tours AND no constraints_used -> return None (lets chat_core fall back; keeps integration test).
    """
    ts = tool_results.get("tour_search")
    if not isinstance(ts, dict):
        return None

    raw_items = ts.get("items")
    if not isinstance(raw_items, list):
        return None

    constraints_used_any = ts.get("constraints_used")
    constraints_used: Mapping[str, Any] = (
        constraints_used_any if isinstance(constraints_used_any, Mapping) else {}
    )
    has_constraints = bool(constraints_used)

    # ✅ Important for integration test:
    # If nothing found and no constraints were applied, don't render Tours section at all.
    if len(raw_items) == 0 and not has_constraints:
        return None

    destination = ts.get("destination")
    header = "Tours:\n"
    if isinstance(destination, str) and destination.strip():
        header += f"Here are some tours matching {destination.strip()}:\n"
    else:
        header += "Here are some tours you might like:\n"

    # If constraints were used and results are empty -> explain why
    if len(raw_items) == 0 and has_constraints:
        parts: list[str] = []
        age = constraints_used.get("age")
        travelers = constraints_used.get("travelers")
        group_type = constraints_used.get("group_type")


        if age is not None:
            parts.append(f"age={age}")
        if travelers is not None:
            parts.append(f"group size={travelers}")
        if group_type:
            parts.append(f"trip type={group_type}")

        msg = "I couldn’t find tours that match your constraints."
        if parts:
            msg += " (" + ", ".join(parts) + ")"
        msg += "\nTry relaxing one of these constraints."
        return _clip(msg + "\n\n[tool:tour_search]", max_chars=max_chars)

    # Render tours (dict-based, no pydantic validation here)

    travelers = _extract_travelers(question)

    lines: list[str] = []
    for t in raw_items[:5]:
        if not isinstance(t, dict):
            continue

        title = t.get("title") or t.get("id") or "Tour"
        title = title.strip() if isinstance(title, str) else "Tour"

        dur = t.get("duration_days")
        price = t.get("price_per_person")
        cur = (t.get("currency") or "").strip() if isinstance(t.get("currency"), str) else ""

        trip_type = t.get("trip_type")
        styles = t.get("travel_style") or []
        if isinstance(styles, str):
            styles = [styles]
        if not isinstance(styles, list):
            styles = []

        operator = t.get("operator")
        overview = t.get("overview") or ""
        highlights = t.get("highlights") or []
        if isinstance(highlights, str):
            highlights = [highlights]
        if not isinstance(highlights, list):
            highlights = []

        meta: list[str] = []
        if dur:
            meta.append(f"{dur} days")
        if price is not None:
            meta.append(f"{price} {cur}".strip())
        if isinstance(trip_type, str) and trip_type.strip():
            meta.append(trip_type.strip())
        if styles:
            meta.append(", ".join([str(x).strip() for x in styles if str(x).strip()][:2]))

        meta_str = f" — ({', '.join(meta)})" if meta else ""
        lines.append(f"- {title}{meta_str}")

        # ✅ NEW: total price when user asked "for N people"
        if travelers is not None and price is not None:
            try:
                total = float(price) * travelers
                lines.append(
                    f"  - Price for {travelers}: {_format_money(total)} {cur}".strip()
                )
            except Exception:
                pass


        if isinstance(operator, str) and operator.strip():
            lines.append(f"  - Operator: {operator.strip()}")

        if isinstance(overview, str) and overview.strip():
            lines.append(f"  - {_clip(_collapse_ws(overview), 160)}")

        top_h = [str(x).strip() for x in highlights if str(x).strip()][:2]
        if top_h:
            lines.append(f"  - Highlights: {', '.join(top_h)}")
        
        # ✅ NEW: itinerary + included/excluded (brief + clipped)
        itin_brief = _format_itinerary_brief(t.get("itinerary"))
        if isinstance(itin_brief, str) and itin_brief.strip():
            lines.append(f"  - Itinerary: {_clip(_collapse_ws(itin_brief), 140)}")

        included_any = t.get("included")
        inc_titles = [_kv_title(x) for x in _safe_list(included_any)]
        inc_titles = [x for x in inc_titles if x][:2]
        if inc_titles:
            lines.append(f"  - Included: {_clip(', '.join(inc_titles), 120)}")

        excluded_any = t.get("excluded")
        exc_titles = [_kv_title(x) for x in _safe_list(excluded_any)]
        exc_titles = [x for x in exc_titles if x][:2]
        if exc_titles:
            lines.append(f"  - Excluded: {_clip(', '.join(exc_titles), 120)}")


    if not lines:
        # nothing valid to render; behave like "no constraints, no output"
        return None

    body = header + "\n".join(lines)

    # Optional exclusions coming from executor/tools
    excluded = ts.get("excluded")
    if isinstance(excluded, list) and excluded:
        ex_lines: list[str] = []
        for ex in excluded[:2]:
            if not isinstance(ex, dict):
                continue
            tid = ex.get("tour_id")
            reason = ex.get("reason")
            if isinstance(tid, str) and isinstance(reason, str) and tid and reason:
                ex_lines.append(f"- {tid}: {reason}")
        if ex_lines:
            body += "\n\nExcluded due to constraints:\n" + "\n".join(ex_lines)

    body += "\n\n[tool:tour_search]"
    return _clip(body, max_chars=max_chars)

def _format_pricing(tool_results: Mapping[str, Any], *, max_chars: int) -> str | None:
    pq_any = tool_results.get("price_quote")
    if not isinstance(pq_any, Mapping) or "error" in pq_any:
        return None
    pq: Mapping[str, Any] = pq_any

    tour_id = pq.get("tour_id")
    travelers = pq.get("travelers")

    unit_any = pq.get("unit_price")
    unit: Mapping[str, Any] = unit_any if isinstance(unit_any, Mapping) else {}

    total_any = pq.get("total")
    total: Mapping[str, Any] = total_any if isinstance(total_any, Mapping) else {}

    text = (
        "Pricing:\n"
        f"Tour {tour_id} for {travelers} traveler(s):\n"
        f"- Unit: {unit.get('amount')} {unit.get('currency')}\n"
        f"- Total: {total.get('amount')} {total.get('currency')}\n\n"
        "[tool:price_quote]"
    )
    return _clip(text, max_chars=max_chars)


def _format_refund(tool_results: Mapping[str, Any], *, max_chars: int) -> str | None:
    rc_any = tool_results.get("refund_calc")
    if not isinstance(rc_any, Mapping) or "error" in rc_any:
        return None
    rc: Mapping[str, Any] = rc_any

    tour_id = rc.get("tour_id")
    days = rc.get("days_before_departure")
    rate = rc.get("refund_rate")

    paid_any = rc.get("paid_amount")
    paid: Mapping[str, Any] = paid_any if isinstance(paid_any, Mapping) else {}

    refundable_any = rc.get("refundable_amount")
    refundable: Mapping[str, Any] = refundable_any if isinstance(refundable_any, Mapping) else {}

    text = (
        "Refund:\n"
        f"Tour {tour_id} refund estimate:\n"
        f"- Days before departure: **{days}**\n"
        f"- Refund rate: **{rate}**\n"
        f"- Paid: {paid.get('amount')} {paid.get('currency')}\n"
        f"- Refundable: **{refundable.get('amount')} {refundable.get('currency')}**\n\n"
        "[tool:refund_calc]"
    )
    return _clip(text, max_chars=max_chars)



@dataclass(frozen=True, slots=True)
class ComposeBudgets:
    policy_max: int = 200
    tour_max: int = 450
    guide_max: int = 200
    total_max: int = 1000


def compose_answer(
    *,
    intent: Intent,
    question: str = "",
    tool_results: Mapping[str, Any],
    retrieved_chunks: Sequence[Any],
    budgets: ComposeBudgets | None = None,
) -> str:
    b = budgets or ComposeBudgets()
    chunks = list(retrieved_chunks or [])
    tools = dict(tool_results or {})

    sections: list[str] = []

    tours = _format_tours(tools, question=question, max_chars=b.tour_max)
    if tours:
        sections.append(tours)

    pricing = _format_pricing(tools, max_chars=280)
    if pricing:
        sections.append(pricing)

    refund = _format_refund(tools, max_chars=280)
    if refund:
        sections.append(refund)

    policy = _summarize_chunks(chunks, doc_type="policy", max_chars=b.policy_max)
    if not policy and intent == Intent.policy and chunks:
        policy = _summarize_chunks(chunks, doc_type=None, max_chars=b.policy_max)

    if policy:
        sections.append("Policy:\n" + policy)

    guide = _summarize_chunks(chunks, doc_type="guide", max_chars=b.guide_max)
    if guide:
        sections.append("Travel tips\n" + guide)

    if not sections:
        return NO_INFO_MESSAGE

    if intent in (Intent.other, Intent.pricing, Intent.refund) and (tours or policy or guide):
        sections.append(
            "Next step:\n"
            "- Tell me your dates and group size, and whether you prefer small-group or private tours."
        )

    final = "\n\n".join(sections)

    max_out = b.total_max
    policy_only = len(sections) == 1 and sections[0].startswith("Policy:")

    if policy_only:
        max_out = min(max_out, b.policy_max)

    # --- marker-safe clamp (do NOT allow clipping inside "[policy:...]" ) ---
    if policy_only and max_out > 0 and len(final) > max_out:
        # Find the last bracket token like "[policy:abc]"
        lb = final.rfind("[")
        rb = final.find("]", lb + 1) if lb != -1 else -1

        if lb != -1 and rb != -1:
            marker_token = final[lb : rb + 1]  # includes brackets
            if marker_token.startswith("[policy:") and len(marker_token) <= max_out:
                # Keep full marker; spend remaining budget on prefix
                prefix_budget = max_out - len(marker_token) - 1  # space before marker
                prefix = _clip(final[:lb].rstrip(), max_chars=max(0, prefix_budget))
                return f"{prefix} {marker_token}".strip()

    return _clip(final, max_chars=max_out)
