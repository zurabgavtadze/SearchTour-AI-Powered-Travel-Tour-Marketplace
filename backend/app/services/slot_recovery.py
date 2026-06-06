# backend/app/services/slot_recovery.py
from __future__ import annotations

import re
from dataclasses import dataclass
from typing import Any, Iterable, Literal

from app.store.session_state import PendingKind, PendingState

Role = Literal["user", "assistant", "system"]


@dataclass(frozen=True, slots=True)
class RecoveryResult:
    kind: PendingKind
    slots: dict[str, Any]
    missing: list[str]

    def has_all(self) -> bool:
        return not self.missing


_TOUR_ID_RE = re.compile(r"\btour\s+([A-Z0-9]{4,10})\b", re.I)
_TRAVELERS_RE1 = re.compile(r"\bfor\s+(\d{1,3})\s+(people|persons|travelers|travellers)\b", re.I)
_TRAVELERS_RE2 = re.compile(r"\b(\d{1,3})\s+(people|persons|travelers|travellers)\b", re.I)

_PAID_RE1 = re.compile(r"\bpaid\s+(\d+(?:[.,]\d+)?)\b", re.I)
_PAID_RE2 = re.compile(r"\bamount\s+paid\s+(?:is\s+)?(\d+(?:[.,]\d+)?)\b", re.I)

_DAYS_BEFORE_RE = re.compile(r"\b(\d{1,3})\s+days?\s+before\s+departure\b", re.I)


def _extract_tour_id(text: str) -> str | None:
    m = _TOUR_ID_RE.search(text or "")
    return m.group(1).upper() if m else None


def _extract_travelers(text: str) -> int | None:
    for rx in (_TRAVELERS_RE1, _TRAVELERS_RE2):
        m = rx.search(text or "")
        if m:
            try:
                return int(m.group(1))
            except ValueError:
                return None
    return None


def _extract_paid_amount(text: str) -> str | None:
    for rx in (_PAID_RE1, _PAID_RE2):
        m = rx.search(text or "")
        if m:
            return m.group(1).replace(",", ".")
    return None


def _extract_days_before(text: str) -> int | None:
    m = _DAYS_BEFORE_RE.search(text or "")
    return int(m.group(1)) if m else None


def _iter_user_texts(history: Iterable[Any] | None) -> list[str]:
    out: list[str] = []
    for it in history or []:
        role = getattr(it, "role", None)
        content = getattr(it, "content", None)
        if role == "user" and isinstance(content, str) and content.strip():
            out.append(content.strip())
    return out


def resolve_slots(
    *,
    kind: PendingKind,
    question: str,
    history: Iterable[Any] | None,
    pending: PendingState | None,
) -> RecoveryResult:
    # Priority: current question > pending slots > history (most recent first)
    slots: dict[str, Any] = {}
    if pending and pending.kind == kind:
        slots.update(pending.slots)

    # history, newest first
    for txt in reversed(_iter_user_texts(history)):
        _merge_extract(kind=kind, slots=slots, text=txt)

    # current question last (highest priority)
    _merge_extract(kind=kind, slots=slots, text=question or "")

    missing = _missing_for(kind, slots)
    return RecoveryResult(kind=kind, slots=slots, missing=missing)


def _merge_extract(*, kind: PendingKind, slots: dict[str, Any], text: str) -> None:
    tid = _extract_tour_id(text)
    if tid:
        slots["tour_id"] = tid

    if kind == "pricing":
        trav = _extract_travelers(text)
        if trav is not None:
            slots["travelers"] = trav

    if kind == "refund":
        paid = _extract_paid_amount(text)
        if paid:
            slots["paid_amount"] = paid
        days = _extract_days_before(text)
        if days is not None:
            slots["days_before_departure"] = days


def _missing_for(kind: PendingKind, slots: dict[str, Any]) -> list[str]:
    if kind == "pricing":
        req = ["tour_id", "travelers"]
    else:
        req = ["tour_id", "paid_amount", "days_before_departure"]

    return [k for k in req if slots.get(k) in (None, "", [])]


def synthesize_question(kind: PendingKind, slots: dict[str, Any]) -> str:
    """
    Build a deterministic “tool-friendly” text so app/services/tools.py extraction works.
    """
    if kind == "pricing":
        return f"Price for {slots.get('travelers')} travelers on tour {slots.get('tour_id')}"
    return (
        f"I paid {slots.get('paid_amount')} and cancel "
        f"{slots.get('days_before_departure')} days before departure for tour {slots.get('tour_id')}"
    )
