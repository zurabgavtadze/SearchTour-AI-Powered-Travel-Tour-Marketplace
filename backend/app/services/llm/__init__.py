from __future__ import annotations
from .translator import (  # type: ignore[F401]
    TranslationError,
    TranslationResult,
    translate_text,
    translate_text_async,
)


# Re-export public API expected by the rest of the app + tests.

from .client import (  # type: ignore[F401]
    LLMError,
    generate_answer,
    generate_answer_async,
    generate_answer_with_usage,
    get_chat_model,
)

from .render import (  # type: ignore[F401]
    build_prompt,
    fallback_answer,
    answer_from_chunks,
)

__all__ = [
    "LLMError",
    "build_prompt",
    "generate_answer",
    "generate_answer_async",
    "generate_answer_with_usage",
    "get_chat_model",
    "fallback_answer",
    "answer_from_chunks",
]
