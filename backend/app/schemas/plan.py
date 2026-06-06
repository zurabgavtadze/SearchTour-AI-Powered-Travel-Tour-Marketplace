# app/schemas/plan.py
from __future__ import annotations

from enum import Enum
from typing import Any, Literal, Annotated

from pydantic import BaseModel, ConfigDict, Field, model_validator

class Intent(str, Enum):
    refund = "refund"
    pricing = "pricing"
    policy = "policy"
    other = "other"


DocType = Literal["policy", "guide", "tour"]


class RouterDecision(BaseModel):
    """Internal contract (NOT API contract). Produced by router, consumed by planner/pipeline."""
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)

    intent: Intent
    doc_types: list[DocType] = Field(default_factory=list)
    needs_tools: bool = False
    needs_rag: bool = False
    response_language: str = Field(default="en", min_length=2, max_length=8)


# ---- Action args (strongly typed) ----

class ToolRunArgs(BaseModel):
    model_config = ConfigDict(extra="forbid")

    # keep explicit even if executor doesn’t use it yet; it makes Plan inspectable
    question: str | None = None

class RagSubQuery(BaseModel):
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)

    query: str = Field(min_length=1, max_length=400)
    doc_types: list[DocType] = Field(default_factory=list)
    paths_prefixes: list[str] | None = None

class RagRetrieveArgs(BaseModel):
    model_config = ConfigDict(extra="forbid")

    # Backwards compatible: existing single-query path
    query: str | None = None
    doc_types: list[DocType] = Field(default_factory=list)
    paths_prefixes: list[str] | None = None

    # New: retrieval planning output (multi-query)
    queries: list[RagSubQuery] | None = None


# ---- Actions (discriminated union) ----

class ToolRunToolsAction(BaseModel):
    model_config = ConfigDict(extra="forbid")

    kind: Literal["tool"] = "tool"
    name: Literal["run_tools"] = "run_tools"
    args: ToolRunArgs = Field(default_factory=ToolRunArgs)


class RagRetrieveAction(BaseModel):
    model_config = ConfigDict(extra="forbid")

    kind: Literal["rag"] = "rag"
    name: Literal["retrieve"] = "retrieve"
    args: RagRetrieveArgs = Field(default_factory=RagRetrieveArgs)


PlanAction = Annotated[
    ToolRunToolsAction | RagRetrieveAction,
    Field(discriminator="name"),
]


class Plan(BaseModel):
    """Internal execution plan (NOT API contract)."""
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)

    plan_version: int = Field(default=1, ge=1)
    intent: Intent
    actions: list[PlanAction] = Field(default_factory=list)
    response_language: str = Field(default="en", min_length=2, max_length=8)

    @model_validator(mode="after")
    def _validate_actions(self) -> "Plan":
        # enforce boundedness + prevent duplicate execution
        tool_count = sum(1 for a in self.actions if a.name == "run_tools")
        rag_count = sum(1 for a in self.actions if a.name == "retrieve")

        if tool_count > 1:
            raise ValueError("Plan may contain at most one run_tools action.")
        if rag_count > 1:
            raise ValueError("Plan may contain at most one retrieve action.")

        # Optional: ensure policy/pricing/refund intents don’t produce nonsense
        # (keep this minimal—planner is the main place for intent→actions mapping)
        return self
