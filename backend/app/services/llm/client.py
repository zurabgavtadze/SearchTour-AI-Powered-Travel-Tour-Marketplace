from __future__ import annotations

from dataclasses import dataclass
from functools import lru_cache
from typing import Any, Union

from app.settings import Settings

from langchain_openai import ChatOpenAI
from langchain_core.prompt_values import PromptValue
from langchain_google_genai import ChatGoogleGenerativeAI



class LLMError(RuntimeError):
    """Raised when LLM generation fails."""


class LLMConfigError(RuntimeError):
    pass


@dataclass(frozen=True, slots=True)
class LLMUsage:
    input_tokens: int | None = None
    output_tokens: int | None = None
    total_tokens: int | None = None
    model_name: str | None = None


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

@lru_cache(maxsize=8)
def _cached_gemini_chat_model(
    *, model: str, temperature: float, max_tokens: int | None,
) -> ChatGoogleGenerativeAI:
    # ChatGoogleGenerativeAI reads GOOGLE_API_KEY from env by default.
    # You can also pass google_api_key=... if you want, but env is fine.
    return ChatGoogleGenerativeAI(
        model=model,
        temperature=temperature,
        max_output_tokens=max_tokens,
    )

def get_chat_model(settings: Settings) -> Union[ChatOpenAI, ChatGoogleGenerativeAI]:
    provider = getattr(settings, "llm_provider", "openai").lower()

    if provider == "openai":
        return _cached_openai_chat_model(
            model=settings.chat_model,
            temperature=settings.chat_temperature,
            max_tokens=settings.chat_max_tokens,
            timeout_s=settings.llm_timeout_s,
            max_retries=settings.llm_max_retries,
            base_url=getattr(settings, "openai_base_url", None),
            organization=getattr(settings, "openai_organization", None),
        )

    if provider in {"gemini", "google"}:
        # use GEMINI_MODEL by default, but fall back to chat_model if you want one knob
        model = getattr(settings, "gemini_model", None) or settings.chat_model
        return _cached_gemini_chat_model(
            model=model,
            temperature=settings.chat_temperature,
            max_tokens=settings.chat_max_tokens,
        )

    raise LLMConfigError(f"Unsupported llm_provider={provider!r}. Use 'openai' or 'gemini'.")


def _content_to_text(content: Any) -> str:
    if content is None:
        return ""
    if isinstance(content, str):
        return content
    if isinstance(content, list):
        parts: list[str] = []
        for item in content:
            if isinstance(item, str):
                parts.append(item)
            elif isinstance(item, dict):
                txt = item.get("text") or item.get("content")
                if txt is not None:
                    parts.append(str(txt))
        return "\n".join(p for p in parts if p.strip())
    return str(content)

def generate_answer(*, settings: Settings, prompt: PromptValue) -> str:
    model = get_chat_model(settings)
    msg = model.invoke(prompt.to_messages())
    return _content_to_text(getattr(msg, "content", None)).strip()

async def generate_answer_async(*, settings: Settings, prompt: PromptValue) -> str:
    model = get_chat_model(settings)
    msg = await model.ainvoke(prompt.to_messages())
    return _content_to_text(getattr(msg, "content", None)).strip()

def generate_answer_with_usage(*, settings: Settings, prompt: PromptValue) -> tuple[str, LLMUsage]:
    model = get_chat_model(settings)
    msg = model.invoke(prompt.to_messages())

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

    return _content_to_text(getattr(msg, "content", None)).strip(), usage
