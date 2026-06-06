from __future__ import annotations
from datetime import datetime, timezone

from enum import Enum
from typing import Any

from pydantic import BaseModel, ConfigDict, Field, field_validator, model_validator


# ----------------------------- Context -----------------------------

class PageKind(str, Enum):
    home = "home"
    tours = "tours"
    tour_detail = "tour_detail"
    policy = "policy"
    why = "why"
    other = "other"


class ChatContext(BaseModel):
    """
    Minimal context sent by frontend to help retrieval + routing.
    Keep it small and stable. It should NOT duplicate tour data.
    """

    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)

    page: PageKind = Field(default=PageKind.other)
    # If user is on a specific tour page, provide one of these
    tour_id: str | None = Field(default=None, min_length=1, max_length=128)
    tour_slug: str | None = Field(default=None, min_length=1, max_length=160)

    # Optional hints
    locale: str | None = Field(
        default=None,
        description="BCP-47 language tag like 'en' or 'en-US'.",
        max_length=16,
    )
    # --- LLM Connection V1 (Phase 1) ---
    user_language: str | None = Field(
        default=None,
        description="Detected ISO language code (e.g., en, es, ka).",
        max_length=16,
    )
    original_text: str | None = Field(
        default=None,
        description="Original user input (pre-translation).",
        max_length=4000,
    )
    question_en: str | None = Field(
        default=None,
        description="Normalized English question used for routing/RAG/tools.",
        max_length=4000,
    )

    @model_validator(mode="after")
    def _tour_id_or_slug(self) -> "ChatContext":
        # It's valid to have neither (global chat), but if provided, ensure non-empty already.
        return self


# ----------------------------- Request -----------------------------
class Role(str, Enum):
    user = "user"
    assistant = "assistant"


class ChatHistoryItem(BaseModel):
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)

    role: Role
    content: str = Field(min_length=1, max_length=8000)


class ChatRequest(BaseModel):
    """
    Input contract for POST /chat.

    Frontend sends:
    - question
    - session_id
    - tour_id
    - history
    We keep your existing context + conversation/message ids.
    """

    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)

    question: str = Field(min_length=1, max_length=2000)

    # Frontend fields (MUST exist to avoid 422)
    session_id: str | None = Field(default=None, min_length=1, max_length=128)
    tour_id: str | None = Field(default=None, min_length=1, max_length=128)
    history: list[ChatHistoryItem] = Field(default_factory=list)

    # Existing fields you already had
    context: ChatContext | None = None
    conversation_id: str | None = Field(default=None, min_length=1, max_length=64)
    message_id: str | None = Field(default=None, min_length=1, max_length=64)

    @field_validator("question")
    @classmethod
    def _no_empty_question(cls, v: str) -> str:
        v2 = v.strip()
        if not v2:
            raise ValueError("question cannot be empty")
        return v2


# ----------------------------- Citations -----------------------------

class CitationKind(str, Enum):
    tour = "tour"
    policy = "policy"
    guide = "guide"
    other = "other"


class Citation(BaseModel):
    """
    A citation points to narrative truth (RAG source) OR a structured source file.
    Keep it stable: frontend can render these as links / expandable snippets.
    """

    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)

    source_id: str = Field(min_length=1, max_length=128, description="Unique id for the source chunk/document.")
    kind: CitationKind = Field(default=CitationKind.other)

    title: str = Field(min_length=1, max_length=200)
    uri: str | None = Field(
        default=None,
        max_length=500,
        description="File path or URL-like string (no guarantee it's public).",
    )
    url: str | None = Field(
    default=None,
    max_length=500,
    description="Alias for uri (kept for frontend compatibility).",
    )


    snippet: str = Field(min_length=1, max_length=1200)

    # Optional detail for UX or audit
    chunk_index: int | None = Field(default=None, ge=0)
    start_char: int | None = Field(default=None, ge=0)
    end_char: int | None = Field(default=None, ge=0)

    @model_validator(mode="after")
    def _offset_sanity(self) -> "Citation":
        if (self.start_char is None) ^ (self.end_char is None):
            raise ValueError("start_char and end_char must be provided together")
        if self.start_char is not None and self.end_char is not None:
            if self.end_char < self.start_char:
                raise ValueError("end_char cannot be less than start_char")
        return self


# ----------------------------- Tools (structured truth) -----------------------------

class ToolName(str, Enum):
    price_quote = "price_quote"
    refund_calc = "refund_calc"
    tour_search = "tour_search"
    rag_retrieve = "rag_retrieve"  # optional to expose; useful for debugging


class ToolCall(BaseModel):
    """
    Record of a deterministic tool call (inputs are explicit).
    """

    model_config = ConfigDict(extra="forbid")

    name: ToolName
    args: dict[str, Any] = Field(default_factory=dict)


class ToolResultStatus(str, Enum):
    ok = "ok"
    error = "error"


class ToolResult(BaseModel):
    """
    Result of a deterministic tool call.
    - output: tool output (structured)
    - error: short message if status=error
    """

    model_config = ConfigDict(extra="forbid")

    name: ToolName
    status: ToolResultStatus = ToolResultStatus.ok
    output: dict[str, Any] = Field(default_factory=dict)
    error: str | None = Field(default=None, max_length=500)

    @model_validator(mode="after")
    def _error_rules(self) -> "ToolResult":
        if self.status == ToolResultStatus.error and not self.error:
            raise ValueError("error must be set when status=error")
        if self.status == ToolResultStatus.ok and self.error is not None:
            raise ValueError("error must be null when status=ok")
        return self


# ----------------------------- Response -----------------------------

class ChatMeta(BaseModel):
    """
    Optional metadata for debugging / observability.
    Keep small. Safe to return to frontend.
    """
    model_config = ConfigDict(extra="forbid")

    request_id: str | None = Field(default=None, min_length=1, max_length=64)
    created_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))

    # Retrieval diagnostics (safe, no secrets)
    retrieved_chunks: int | None = Field(default=None, ge=0)
    model: str | None = Field(default=None, max_length=120)

    # --- LLM Connection V1 (Phase 1) ---
    user_language: str | None = Field(default=None, description="Detected ISO language code (e.g., en, es, ka).")
    original_text: str | None = Field(default=None, description="Original user input (pre-translation).")
    question_en: str | None = Field(default=None, description="Normalized English question used for routing/RAG/tools.")

    debug_trace: dict[str, Any] | None = None


class ChatResponse(BaseModel):
    """
    Output contract for POST /chat.

    answer: final user-facing text
    citations: explainability links/snippets (narrative truth)
    tools: deterministic tool traces (structured truth outputs)
    meta: optional debug data (safe for client)
    """

    model_config = ConfigDict(extra="forbid")

    answer: str = Field(min_length=1, max_length=8000)
    citations: list[Citation] = Field(default_factory=list)
    tools: list[ToolResult] = Field(default_factory=list)
    meta: ChatMeta | None = None

    @field_validator("answer")
    @classmethod
    def _answer_not_blank(cls, v: str) -> str:
        v2 = v.strip()
        if not v2:
            raise ValueError("answer cannot be blank")
        return v2
