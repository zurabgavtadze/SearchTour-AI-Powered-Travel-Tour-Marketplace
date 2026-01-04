from __future__ import annotations

from datetime import datetime, timezone
from typing import Literal

from fastapi import APIRouter, Depends, Query
from pydantic import BaseModel, Field

from app.settings import AppSettings, get_settings

router = APIRouter(tags=["health"])


HealthStatus = Literal["ok", "degraded"]


class HealthResponse(BaseModel):
    status: HealthStatus = Field(..., description="Overall system health status.")
    service: str = Field(..., description="Service name.")
    env: str = Field(..., description="Runtime environment (dev/test/prod).")
    time_utc: str = Field(..., description="UTC timestamp (ISO-8601).")
    version: str | None = Field(default=None, description="Optional build/version identifier.")
    checks: dict[str, bool] = Field(default_factory=dict, description="Named dependency checks.")
    notes: list[str] = Field(default_factory=list, description="Human-readable issues if degraded.")


def _utc_now_iso() -> str:
    return datetime.now(timezone.utc).isoformat()


def _safe_version() -> str | None:
    """
    Optional: support an env var like SEARCHTOUR__VERSION in the future.
    Keeping it simple: return None now.
    """
    return None


@router.get("/health", response_model=HealthResponse)
def health(
    deep: bool = Query(
        default=False,
        description="If true, run lightweight dependency checks (files/dirs existence).",
    ),
    settings: AppSettings = Depends(get_settings),
) -> HealthResponse:
    """
    Health check endpoint.

    - Fast by default.
    - If `deep=1`, performs lightweight checks that do not require network calls.
    """
    checks: dict[str, bool] = {}
    notes: list[str] = []

    if deep:
        paths = settings.resolved_paths()

        # Lightweight checks only (no network, no LLM calls, no DB calls)
        checks["tours_json_exists"] = paths.tours_json.exists()
        checks["docs_dir_exists"] = paths.docs_dir.exists()
        checks["chroma_dir_exists"] = paths.chroma_dir.exists()

        # Mark degraded if any check failed
        for name, ok in checks.items():
            if not ok:
                notes.append(f"{name} failed")

    status: HealthStatus = "ok"
    if deep and (False in checks.values()):
        status = "degraded"

    return HealthResponse(
        status=status,
        service=settings.app_name,
        env=settings.env,
        time_utc=_utc_now_iso(),
        version=_safe_version(),
        checks=checks,
        notes=notes,
    )
