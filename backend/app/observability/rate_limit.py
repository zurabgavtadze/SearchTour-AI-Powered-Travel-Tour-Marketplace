from __future__ import annotations

import time
from collections import deque
from dataclasses import dataclass
from typing import Deque, Optional

from fastapi import HTTPException, Request, Response, status


@dataclass(frozen=True)
class RateLimit:
    """
    Simple sliding-window rate limit.

    Example:
      RateLimit(limit=30, window_seconds=60)  # 30 req/min
    """
    limit: int
    window_seconds: int

    def __post_init__(self) -> None:
        if self.limit <= 0:
            raise ValueError("RateLimit.limit must be > 0")
        if self.window_seconds <= 0:
            raise ValueError("RateLimit.window_seconds must be > 0")


class SlidingWindowLimiter:
    """
    In-memory sliding window limiter.

    - O(k) cleanup where k is number of timestamps in the window (bounded by limit)
    - Works well for small projects.
    - Not shared across processes/machines (fine for local/dev).
    """

    def __init__(self) -> None:
        self._buckets: dict[str, Deque[float]] = {}

    def check(self, key: str, rule: RateLimit, now: Optional[float] = None) -> tuple[bool, int, int, float]:
        """
        Returns:
          allowed: bool
          remaining: int
          limit: int
          retry_after_seconds: float (0 if allowed)
        """
        t = time.time() if now is None else now
        window_start = t - rule.window_seconds

        q = self._buckets.get(key)
        if q is None:
            q = deque()
            self._buckets[key] = q

        # drop old timestamps
        while q and q[0] <= window_start:
            q.popleft()

        if len(q) < rule.limit:
            q.append(t)
            remaining = rule.limit - len(q)
            return True, remaining, rule.limit, 0.0

        # not allowed -> compute retry-after based on oldest request in window
        oldest = q[0]
        retry_after = (oldest + rule.window_seconds) - t
        remaining = 0
        return False, remaining, rule.limit, max(0.0, retry_after)


# single instance for the process
_LIMITER = SlidingWindowLimiter()


def _client_key(request: Request) -> str:
    """
    Best-effort client identifier.

    - For now: IP-based (behind proxies this can be imperfect).
    - Later: replace with user id / api key / session id.
    """
    # If you deploy behind a proxy, you may want to trust X-Forwarded-For.
    # For local/study project: use request.client.host.
    host = request.client.host if request.client else "unknown"
    return f"ip:{host}"


def _apply_headers(
    response: Response,
    *,
    limit: int,
    remaining: int,
    window_seconds: int,
    retry_after_seconds: float,
) -> None:
    response.headers["X-RateLimit-Limit"] = str(limit)
    response.headers["X-RateLimit-Remaining"] = str(remaining)
    response.headers["X-RateLimit-Window"] = str(window_seconds)
    if retry_after_seconds > 0:
        # spec wants integer seconds
        response.headers["Retry-After"] = str(int(retry_after_seconds) + 1)


def rate_limit_dependency(rule: RateLimit):
    """
    Factory that returns a FastAPI dependency.

    Usage in endpoints:
      limiter = rate_limit_dependency(RateLimit(20, 60))
      @router.post("/chat", dependencies=[Depends(limiter)])
      async def chat(...): ...

    We return a function so each endpoint can have different limits.
    """

    async def _dep(request: Request, response: Response) -> None:
        key = _client_key(request)
        allowed, remaining, limit, retry_after = _LIMITER.check(key, rule)

        _apply_headers(
            response,
            limit=limit,
            remaining=remaining,
            window_seconds=rule.window_seconds,
            retry_after_seconds=retry_after,
        )

        if not allowed:
            raise HTTPException(
                status_code=status.HTTP_429_TOO_MANY_REQUESTS,
                detail="Rate limit exceeded. Please retry later.",
                headers={"Retry-After": str(int(retry_after) + 1)},
            )

    return _dep


# ---- opinionated defaults for this project ----

def get_chat_rate_limit(settings: object) -> RateLimit:
    """
    Chat is expensive (LLM + retrieval). Default conservative.
    Settings fields (optional):
      - chat_rate_limit: int
      - chat_rate_window_seconds: int
    """
    limit = int(getattr(settings, "chat_rate_limit", 20))
    window = int(getattr(settings, "chat_rate_window_seconds", 60))
    return RateLimit(limit=limit, window_seconds=window)


def get_read_rate_limit(settings: object) -> RateLimit:
    """
    Read endpoints like /tours can be higher.
    Settings fields (optional):
      - read_rate_limit: int
      - read_rate_window_seconds: int
    """
    limit = int(getattr(settings, "read_rate_limit", 120))
    window = int(getattr(settings, "read_rate_window_seconds", 60))
    return RateLimit(limit=limit, window_seconds=window)
