# backend/app/store/session_state.py
from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime, timedelta, timezone
from enum import Enum
from threading import RLock
from typing import Any

def _now() -> datetime:
    """Test helper: current UTC time."""
    return datetime.now(timezone.utc)

class PendingKind(str, Enum):
    pricing = "pricing"
    refund = "refund"


@dataclass(frozen=True, slots=True)
class PendingState:
    kind: PendingKind
    slots: dict[str, Any]
    updated_at: datetime

    def is_expired(self, *, ttl_minutes: int) -> bool:
        now = _now()
        return self.updated_at + timedelta(minutes=ttl_minutes) < now


# In-memory store (per-process). Good enough for Phase 5 Step 3.
_LOCK = RLock()
_STATE: dict[str, PendingState] = {}


def get_pending(session_id: str, *, ttl_minutes: int = 30) -> PendingState | None:
    if not session_id:
        return None
    with _LOCK:
        st = _STATE.get(session_id)
        if not st:
            return None
        if st.is_expired(ttl_minutes=ttl_minutes):
            _STATE.pop(session_id, None)
            return None
        return st


def set_pending(
    session_id: str,
    state: PendingState | None = None,
    *,
    kind: PendingKind | None = None,
    slots: dict[str, Any] | None = None,
) -> PendingState:
    """
    Supports BOTH calling styles:
      1) tests style: set_pending(session_id, PendingState(...))
      2) legacy style: set_pending(session_id, kind=..., slots=...)
    """
    if not session_id:
        raise ValueError("session_id is required to store pending state")

    # Style (1): explicit PendingState passed
    if state is not None:
        st = state
    else:
        # Style (2): build from kind/slots
        if kind is None:
            raise ValueError("kind is required when state is not provided")
        st = PendingState(kind=kind, slots=dict(slots or {}), updated_at=_now())

    with _LOCK:
        _STATE[session_id] = st
    return st

def clear_pending(session_id: str) -> None:
    if not session_id:
        return
    with _LOCK:
        _STATE.pop(session_id, None)
