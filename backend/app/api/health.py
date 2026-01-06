from __future__ import annotations

from datetime import datetime, timezone
from typing import Dict, Literal

from fastapi import APIRouter, Depends, Query
from pydantic import BaseModel, Field

from app.settings import Settings, get_settings

router = APIRouter(tags=["health"])


HealthStatus = Literal["ok", "degraded"]


class HealthResponse(BaseModel):
    status: HealthStatus = "ok"
    service: str
    env: str
    time_utc: str
    checks: Dict[str, bool] = Field(default_factory=dict)
    notes: Dict[str, str] = Field(default_factory=dict)


def _utc_now_iso() -> str:
    return datetime.now(timezone.utc).isoformat()


@router.get("/health", response_model=HealthResponse)
async def health(
    deep: bool = Query(default=False, description="Run extra checks"),
    settings: Settings = Depends(get_settings),
) -> HealthResponse:
    checks: Dict[str, bool] = {"alive": True}
    notes: Dict[str, str] = {}

    if deep:
        # Keep deep checks SAFE (no imports that can crash startup)
        checks["chroma_dir_exists"] = settings.chroma_dir.exists()
        checks["tours_dir_exists"] = settings.tours_json_dir.exists()

        if not checks["chroma_dir_exists"]:
            notes["chroma"] = f"Missing: {settings.chroma_dir}"
        if not checks["tours_dir_exists"]:
            notes["tours"] = f"Missing: {settings.tours_json_dir}"

    status: HealthStatus = "ok"
    if deep and (False in checks.values()):
        status = "degraded"

    return HealthResponse(
        status=status,
        service=settings.app_name,
        env=settings.env,
        time_utc=_utc_now_iso(),
        checks=checks,
        notes=notes,
    )


