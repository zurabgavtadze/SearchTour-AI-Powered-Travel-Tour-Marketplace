from __future__ import annotations

from dataclasses import dataclass
from functools import lru_cache
from typing import Any, Mapping, Sequence
from typing import Sequence

# Expected fields used here are documented in the SettingsContract below.
from app.settings import Settings

# RetrievedChunk is your RAG output type.
# Assumption: you defined this in schemas/chat.py (recommended).
from app.services.rag_retrieve import RetrievedChunk


try:
    # LangChain core (prompt + message primitives)
    from langchain_core.prompt_values import PromptValue
    from langchain_core.prompts import ChatPromptTemplate
except Exception as e:  # pragma: no cover
    raise RuntimeError(
        "LangChain is not installed. Add deps: langchain-core and langchain-openai."
    ) from e

try:
    # OpenAI adapter for LangChain
    from langchain_openai import ChatOpenAI
except Exception as e:  # pragma: no cover
    raise RuntimeError(
        "langchain-openai is not installed. Add dep: langchain-openai."
    ) from e


class LLMConfigError(RuntimeError):
    """Raised when Settings are inconsistent with LLM initialization."""


@dataclass(frozen=True, slots=True)
class LLMUsage:
    """Best-effort token usage (available on many LangChain integrations)."""

    input_tokens: int | None = None
    output_tokens: int | None = None
    total_tokens: int | None = None
    model_name: str | None = None


# ---- Prompting (LLM is not allowed to invent truth) ----

_SYSTEM_RULES = """\
You are SearchTour's assistant.

Hard rules:
- Use ONLY the provided Context and Tool Outputs. If something is missing, say you don't know.
- Do NOT do arithmetic or apply policy rules yourself. If a number/rule is needed, it must come from Tool Outputs.
- Do NOT invent tours, prices, refund outcomes, dates, or policy details.
- When you use a fact from Context, add an inline citation using the chunk's source_id in square brackets, e.g. [policy_cancel_2].
- If you use a tool result, cite it as [tool:<tool_name>] (the tool name is provided in Tool Outputs).

Style:
- Be concise and helpful.
- Prefer bullet lists for multiple items.
- If the user asks for recommendations, explain your reasoning briefly and cite sources.
"""

_USER_TEMPLATE = """\
Question:
{question}

Context (authoritative narrative truth; cite with [source_id]):
{context_block}

Tool Outputs (authoritative structured truth; cite with [tool:<tool_name>]):
{tool_block}

Answer in Markdown:
"""


@lru_cache(maxsize=1)
def _prompt_template() -> ChatPromptTemplate:
    # Cached because it’s constant and reused per request.
    return ChatPromptTemplate.from_messages(
        [
            ("system", _SYSTEM_RULES),
            ("human", _USER_TEMPLATE),
        ]
    )


# ---- Model creation (cache by stable scalar config) ----

@lru_cache(maxsize=8)
def _cached_openai_chat_model(
    *,
    model: str,
    temperature: float,
    max_tokens: int | None,
    timeout_s: float | None,
    max_retries: int,
    base_url: str | None,
    organization: str | None,
) -> ChatOpenAI:
    # ChatOpenAI reads OPENAI_API_KEY from env by default.
    # We keep init args explicit and stable to make caching safe.
    kwargs: dict[str, Any] = {
        "model": model,
        "temperature": temperature,
        "max_tokens": max_tokens,
        "timeout": timeout_s,
        "max_retries": max_retries,
    }
    if base_url:
        kwargs["base_url"] = base_url
    if organization:
        kwargs["organization"] = organization

    return ChatOpenAI(**kwargs)


def get_chat_model(settings: Settings) -> ChatOpenAI:
    """
    Create (or reuse) the LangChain chat model.

    Settings contract (minimum expected fields):
      - llm_provider: str  (only "openai" supported here)
      - chat_model: str
      - chat_temperature: float
      - chat_max_tokens: int | None
      - llm_timeout_s: float | None
      - llm_max_retries: int
      - openai_base_url: str | None   (optional)
      - openai_organization: str | None (optional)
    """
    provider = getattr(settings, "llm_provider", "openai")
    if provider != "openai":
        raise LLMConfigError(
            f"Unsupported llm_provider={provider!r}. This project currently supports only 'openai'."
        )

    return _cached_openai_chat_model(
        model=settings.chat_model,
        temperature=settings.chat_temperature,
        max_tokens=settings.chat_max_tokens,
        timeout_s=settings.llm_timeout_s,
        max_retries=settings.llm_max_retries,
        base_url=getattr(settings, "openai_base_url", None),
        organization=getattr(settings, "openai_organization", None),
    )


# ---- Prompt building ----

def _render_context_block(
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


def _render_tool_block(tool_results: Mapping[str, Any] | None) -> str:
    """
    Tool outputs should already be deterministic and structured.
    We keep formatting simple + predictable for prompting.
    """
    if not tool_results:
        return "(no tools were executed)"

    # Stable ordering makes prompts more reproducible.
    parts: list[str] = []
    for tool_name in sorted(tool_results.keys()):
        value = tool_results[tool_name]
        parts.append(f"- tool:{tool_name} => {value!r}")
    return "\n".join(parts)


def build_prompt(
    *,
    settings: Settings,
    question: str,
    retrieved_chunks: Sequence[RetrievedChunk],
    tool_results: Mapping[str, Any] | None,
) -> PromptValue:
    """
    Returns a LangChain PromptValue (messages) ready to be sent to the model.
    """
    max_chunks = getattr(settings, "rag_max_context_chunks", 8)
    max_chars = getattr(settings, "rag_max_chars_per_chunk", 900)

    context_block = _render_context_block(
        retrieved_chunks,
        max_chunks=max_chunks,
        max_chars_per_chunk=max_chars,
    )
    tool_block = _render_tool_block(tool_results)

    prompt = _prompt_template()
    return prompt.format_prompt(
        question=question.strip(),
        context_block=context_block,
        tool_block=tool_block,
    )


# ---- Generation (sync + async) ----

def generate_answer(
    *,
    settings: Settings,
    prompt: PromptValue,
) -> str:
    """
    Calls the model and returns only the answer text.
    (Usage/citations are handled elsewhere in your pipeline.)
    """
    model = get_chat_model(settings)
    msg = model.invoke(prompt.to_messages())
    return (msg.content or "").strip()


async def generate_answer_async(
    *,
    settings: Settings,
    prompt: PromptValue,
) -> str:
    model = get_chat_model(settings)
    msg = await model.ainvoke(prompt.to_messages())
    return (msg.content or "").strip()


def generate_answer_with_usage(
    *,
    settings: Settings,
    prompt: PromptValue,
) -> tuple[str, LLMUsage]:
    """
    Same as generate_answer, but also returns best-effort token usage if available.
    Safe for logging/observability.
    """
    model = get_chat_model(settings)
    msg = model.invoke(prompt.to_messages())

    usage = None
    # Many LangChain integrations provide usage_metadata like:
    # {"input_tokens": ..., "output_tokens": ..., "total_tokens": ...}
    meta = getattr(msg, "usage_metadata", None) or {}
    if isinstance(meta, dict):
        usage = LLMUsage(
            input_tokens=meta.get("input_tokens"),
            output_tokens=meta.get("output_tokens"),
            total_tokens=meta.get("total_tokens"),
            model_name=(getattr(msg, "response_metadata", {}) or {}).get("model_name"),
        )
    else:
        usage = LLMUsage()

    return (msg.content or "").strip(), usage


class LLMError(RuntimeError):
    """Raised when LLM generation fails."""


def fallback_answer(
    *,
    question: str,
    tool_results: Mapping[str, Any] | None = None,
    retrieved_chunks: Sequence[RetrievedChunk] | None = None,
) -> str:
    """
    Deterministic fallback when LLM is disabled or errors.
    Uses tool_results only (structured truth). No hallucination.
    """
    tool_results = tool_results or {}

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

        return "\n".join(lines)

    if destination:
        return f"I couldn't find any tours for **{destination}** in our current catalog."
    return "I couldn't find matching tours in our current catalog. Try another destination or ask about pricing/refunds."


def answer_from_chunks(*, question: str, retrieved_chunks: Sequence[RetrievedChunk]) -> str:
    """
    Non-LLM policy answer.
    We include citation markers so `citations.py` can build the citations list.
    """
    blocks: list[str] = []

    for c in retrieved_chunks[:3]:
        text = (c.text or "").strip()
        if not text:
            continue

        # Prefer a stable id for citations:
        sid = getattr(c, "source_id", None) or getattr(c, "doc_id", None) or getattr(c, "chunk_id", None)

        if sid:
            blocks.append(f"{text}\n\n[{sid}]")
        else:
            blocks.append(text)

    if not blocks:
        return "I couldn’t find relevant policy information."

    return "Here is the relevant policy information:\n\n" + "\n\n---\n\n".join(blocks)
