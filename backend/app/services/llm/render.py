from __future__ import annotations

import json
from typing import Any, Mapping, Sequence

from langchain_core.prompt_values import PromptValue

from app.services.rag_retrieve import RetrievedChunk
from app.settings import Settings
from .prompts import prompt_template


def content_to_text(content: Any) -> str:
    if content is None:
        return ""
    if isinstance(content, str):
        return content
    if isinstance(content, list):
        parts: list[str] = []
        for item in content:
            if isinstance(item, str):
                parts.append(item)
            elif isinstance(item, dict):
                txt = item.get("text") or item.get("content")
                if txt is not None:
                    parts.append(str(txt))
        return "\n".join(p for p in parts if p.strip())
    return str(content)


def render_context_block(
    chunks: Sequence[RetrievedChunk],
    *,
    max_chunks: int,
    max_chars_per_chunk: int,
) -> str:
    if not chunks:
        return "(no context retrieved)"

    lines: list[str] = []
    for c in chunks[:max_chunks]:
        text = (c.text or "").strip().replace("\n", " ")
        if len(text) > max_chars_per_chunk:
            text = text[: max_chars_per_chunk - 1].rstrip() + "…"

        title = (c.title or "").strip()
        title_part = f" — {title}" if title else ""
        lines.append(f"- [{c.source_id}]{title_part}: {text}")

    return "\n".join(lines)


def render_tool_block(tool_results: Mapping[str, Any] | None) -> str:
    if not tool_results:
        return "(no tools were executed)"

    parts: list[str] = []
    for tool_name in sorted(tool_results.keys()):
        value = tool_results[tool_name]
        try:
            rendered = json.dumps(value, ensure_ascii=False, sort_keys=True)
        except Exception:
            rendered = repr(value)
        parts.append(f"- tool:{tool_name} => {rendered}")
    return "\n".join(parts)


def build_prompt(
    *,
    settings: Settings,
    question: str,
    retrieved_chunks: Sequence[RetrievedChunk],
    tool_results: Mapping[str, Any] | None,
) -> PromptValue:
    max_chunks = getattr(settings, "rag_max_context_chunks", 8)
    max_chars = getattr(settings, "rag_max_chars_per_chunk", 900)

    context_block = render_context_block(
        retrieved_chunks,
        max_chunks=max_chunks,
        max_chars_per_chunk=max_chars,
    )
    tool_block = render_tool_block(tool_results)

    return prompt_template().format_prompt(
        question=question.strip(),
        context_block=context_block,
        tool_block=tool_block,
    )

from decimal import Decimal

def fallback_answer(*, question: str, tool_results: Mapping[str, Any], retrieved_chunks: Sequence[Any]) -> str:
    tool_results = tool_results or {}

    pq = tool_results.get("price_quote")
    if isinstance(pq, dict) and "error" not in pq:
        tour_id = pq.get("tour_id")
        travelers = pq.get("travelers")
        total = pq.get("total", {})
        unit = pq.get("unit_price", {})
        return (
            f"Total price for **{travelers}** travelers on tour **{tour_id}**:\n"
            f"- Unit: {unit.get('amount')} {unit.get('currency')}\n"
            f"- Total: **{total.get('amount')} {total.get('currency')}**\n\n"
            f"[tool:price_quote]"
        )

    rc = tool_results.get("refund_calc")
    if isinstance(rc, dict) and "error" not in rc:
        tour_id = rc.get("tour_id")
        paid = rc.get("paid_amount", {})
        refundable = rc.get("refundable_amount", {})
        non_refundable = rc.get("non_refundable_amount", {})
        days = rc.get("days_before_departure")
        rate = rc.get("refund_rate")

        try:
            rate_pct = f"{(Decimal(str(rate)) * 100):.0f}%"
        except Exception:
            rate_pct = str(rate)

        return (
            f"Refund estimate for tour **{tour_id}**:\n"
            f"- Paid: {paid.get('amount')} {paid.get('currency')}\n"
            f"- Days before departure: **{days}**\n"
            f"- Refund rate: **{rate_pct}**\n"
            f"- Refundable: **{refundable.get('amount')} {refundable.get('currency')}**\n"
            f"- Non-refundable: {non_refundable.get('amount')} {non_refundable.get('currency')}\n\n"
            f"[tool:refund_calc]"
        )

    ts = tool_results.get("tour_search") or {}
    items = ts.get("items") or []
    destination = ts.get("destination")

    if items:
        lines: list[str] = []
        if destination:
            lines.append(f"Here are tours matching **{destination}**:")
        else:
            lines.append("Here are some tours I found:")

        for t in items[:5]:
            title = t.get("title") or t.get("id") or "Tour"
            price = t.get("price_per_person")
            cur = (t.get("currency") or "").strip()
            dur = t.get("duration_days")

            meta: list[str] = []
            if price is not None:
                meta.append(f"{price} {cur}".strip())
            if dur:
                meta.append(f"{dur} days")

            meta_str = f" — ({', '.join(meta)})" if meta else ""
            lines.append(f"- {title}{meta_str}")

        if len(items) > 5:
            lines.append(f"- …and {len(items) - 5} more")

        return "\n".join(lines) + "\n\n[tool:tour_search]"

    if destination:
        return f"I couldn't find any tours for **{destination}** in our current catalog."
    return "I couldn't find matching tours in our current catalog. Try another destination or ask about pricing/refunds."


def answer_from_chunks(*, question: str, retrieved_chunks: Sequence[RetrievedChunk]) -> str:
    blocks: list[str] = []
    for c in retrieved_chunks[:3]:
        text = (c.text or "").strip()
        if not text:
            continue
        sid = getattr(c, "source_id", None) or getattr(c, "doc_id", None) or getattr(c, "chunk_id", None)
        if sid:
            blocks.append(f"{text}\n\n[{sid}]")
        else:
            blocks.append(text)

    if not blocks:
        return "I couldn’t find relevant policy information."

    return "Here is the relevant policy information:\n\n" + "\n\n---\n\n".join(blocks)

