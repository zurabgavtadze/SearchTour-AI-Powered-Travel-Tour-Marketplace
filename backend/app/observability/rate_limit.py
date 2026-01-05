from __future__ import annotations

import time
from dataclasses import dataclass
from typing import Callable, TypeAlias

from fastapi import Depends, HTTPException, Request

from app.settings import Settings, get_settings


@dataclass
class _Bucket:
    capacity: int
    refill_per_sec: float
    tokens: float
    last_ts: float


class InMemoryRateLimiter:
    def __init__(self) -> None:
        self._buckets: dict[str, _Bucket] = {}

    def allow(self, key: str, rpm: int) -> bool:
        now = time.time()
        refill_per_sec = rpm / 60.0
        b = self._buckets.get(key)

        if b is None:
            b = _Bucket(capacity=rpm, refill_per_sec=refill_per_sec, tokens=float(rpm), last_ts=now)
            self._buckets[key] = b

        elapsed = now - b.last_ts
        b.tokens = min(b.capacity, b.tokens + elapsed * b.refill_per_sec)
        b.last_ts = now

        if b.tokens < 1.0:
            return False

        b.tokens -= 1.0
        return True


_limiter = InMemoryRateLimiter()

Dependency: TypeAlias = Callable[..., object]


def get_read_rate_limit(settings: Settings) -> int:
    return settings.read_rpm


def get_write_rate_limit(settings: Settings) -> int:
    return settings.write_rpm


def rate_limit_dependency(rpm_getter: Callable[[Settings], int], scope: str) -> Dependency:
    async def _dep(request: Request, settings: Settings = Depends(get_settings)) -> None:
        if not settings.rate_limit_enabled:
            return

        rpm = rpm_getter(settings)
        client = request.client.host if request.client else "unknown"
        key = f"{scope}:{client}"

        if not _limiter.allow(key, rpm=rpm):
            raise HTTPException(status_code=429, detail="Rate limit exceeded")

    return _dep


# Convenience deps used by routers
rate_limit_read = rate_limit_dependency(get_read_rate_limit, scope="read")
rate_limit_write = rate_limit_dependency(get_write_rate_limit, scope="write")
