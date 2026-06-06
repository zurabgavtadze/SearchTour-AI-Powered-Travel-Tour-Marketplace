# app/schemas/executor.py
from __future__ import annotations

from typing import Any

from pydantic import BaseModel, ConfigDict, Field


class ExecResultModel(BaseModel):
    """Evidence packet returned by executor (backend-internal)."""

    model_config = ConfigDict(extra="forbid")

    tool_results: dict[str, Any] = Field(default_factory=dict)
    retrieved_chunks: list[Any] = Field(default_factory=list)

    tools_ms: int = 0
    rag_ms: int = 0
    missing_inputs: list[str] = Field(default_factory=list)

    # dev-only, optional
    debug_trace: dict[str, Any] | None = None
