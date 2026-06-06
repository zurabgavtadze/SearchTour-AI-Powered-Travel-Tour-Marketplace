# app/services/llm/translator.py
from __future__ import annotations

import json
import logging
import re
from dataclasses import dataclass

from app.settings import Settings

from .client import get_chat_model

logger = logging.getLogger("searchtour.translator")

# Matches [policy:abc], [tool:tour_search], [guide:xyz], etc.
_MARKER_RE = re.compile(r"\[[^\[\]\n]+\]")

_LANG_RE = re.compile(r"^[a-z]{2,3}(-[a-z0-9]{2,8})?$", re.IGNORECASE)


class TranslationError(RuntimeError):
    """Raised when translation is unsafe or fails."""


@dataclass(frozen=True, slots=True)
class TranslationResult:
    text: str
    target_language: str
    source_language: str | None = None


@dataclass(frozen=True, slots=True)
class NormalizedInput:
    question_en: str
    user_language: str
    original_text: str
    confidence: float | None = None


def _normalize_lang(lang: str) -> str:
    lang = (lang or "").strip().lower()
    if not lang:
        raise ValueError("target_language is required")
    if len(lang) > 16:
        raise ValueError("target_language too long")
    return lang


def _extract_markers(text: str) -> list[str]:
    return _MARKER_RE.findall(text or "")


def _validate_markers_preserved(*, before: str, after: str) -> None:
    """
    Safety contract:
    - All markers present in before MUST appear in after (same strings).
    - After MUST NOT introduce new markers.
    """
    before_markers = _extract_markers(before)
    after_markers = _extract_markers(after)

    before_set = set(before_markers)
    after_set = set(after_markers)

    missing = sorted(before_set - after_set)
    added = sorted(after_set - before_set)

    if missing or added:
        raise TranslationError(
            "Translation changed citation markers. "
            f"missing={missing!r} added={added!r}"
        )


def _validate_lang_code(lang: str) -> str:
    lang = (lang or "").strip().lower()
    if not _LANG_RE.match(lang):
        return "unknown"
    return lang


def _build_detect_prompt(text: str) -> str:
    return f"""\
You are a language detector.

Return ONLY a JSON object with:
- language: ISO code like "en", "es", "ka", "fr"
- confidence: number from 0 to 1

Text:
{text}
"""


def _build_translation_prompt(*, text: str, target_language: str, source_language: str | None) -> str:
    src = f"Source language: {source_language}\n" if source_language else ""
    return f"""\
You are a professional translator.

Task:
- Translate the text into: {target_language}
{src}
Hard rules (NON-NEGOTIABLE):
- Preserve ALL bracket markers exactly, character-for-character, e.g. [policy:abc], [tool:tour_search].
- Do NOT add new bracket markers and do NOT remove any.
- Do NOT translate text inside bracket markers.
- Preserve numbers, currency symbols, dates, URLs, and code-like tokens exactly.
- Preserve Markdown structure (headings, bullet lists, spacing) as much as possible.
- Do not add commentary. Output ONLY the translated text.

Text to translate:
{text}
"""


def _parse_lang_json(out: str) -> dict:
    """
    LLMs sometimes wrap JSON in ```json fences or add extra text.
    This extracts the first {...} blob and parses it.
    """
    cleaned = (out or "").strip()
    cleaned = cleaned.replace("```json", "").replace("```", "").strip()

    m = re.search(r"\{.*\}", cleaned, flags=re.DOTALL)
    if m:
        cleaned = m.group(0)

    return json.loads(cleaned)


def translate_text(
    *,
    settings: Settings,
    text: str,
    target_language: str,
    source_language: str | None = None,
    timeout_s: float | None = None,
) -> TranslationResult:
    target_language = _normalize_lang(target_language)

    raw = (text or "").strip()
    if not raw:
        return TranslationResult(text="", target_language=target_language, source_language=source_language)

    prompt = _build_translation_prompt(
        text=raw,
        target_language=target_language,
        source_language=source_language,
    )

    model = get_chat_model(settings)
    if timeout_s is not None:
        # optional per-call timeout wiring can be added later
        pass

    msg = model.invoke(prompt)
    out = getattr(msg, "content", "")
    if not isinstance(out, str):
        out = str(out)

    out = out.strip()
    _validate_markers_preserved(before=raw, after=out)

    return TranslationResult(text=out, target_language=target_language, source_language=source_language)


async def translate_text_async(
    *,
    settings: Settings,
    text: str,
    target_language: str,
    source_language: str | None = None,
) -> TranslationResult:
    target_language = _normalize_lang(target_language)

    raw = (text or "").strip()
    if not raw:
        return TranslationResult(text="", target_language=target_language, source_language=source_language)

    prompt = _build_translation_prompt(
        text=raw,
        target_language=target_language,
        source_language=source_language,
    )

    model = get_chat_model(settings)
    msg = await model.ainvoke(prompt)

    out = getattr(msg, "content", "") or ""
    if not isinstance(out, str):
        out = str(out)
    out = out.strip()

    _validate_markers_preserved(before=raw, after=out)

    return TranslationResult(text=out, target_language=target_language, source_language=source_language)


async def detect_language_async(*, settings: Settings, text: str) -> tuple[str, float | None]:
    raw = (text or "").strip()
    if not raw:
        return ("en", 1.0)

    prompt = _build_detect_prompt(raw)

    model = get_chat_model(settings)
    msg = await model.ainvoke(prompt)

    out = getattr(msg, "content", "") or ""
    if not isinstance(out, str):
        out = str(out)
    out = out.strip()

    # ✅ this is the log you wanted (RIGHT place)
    logger.info("detect_language raw=%r", out[:500])

    lang = "unknown"
    conf: float | None = None
    try:
        data = _parse_lang_json(out)
        lang = _validate_lang_code(str(data.get("language", "")))
        c = data.get("confidence", None)
        conf = float(c) if c is not None else None
    except Exception:
        # fallback heuristic: assume English if mostly ASCII
        lang = "en" if raw.isascii() else "unknown"

    return (lang, conf)


async def normalize_input_async(*, settings: Settings, question: str) -> NormalizedInput:
    original = (question or "").strip()
    if not original:
        return NormalizedInput(question_en="", user_language="en", original_text="")

    lang, conf = await detect_language_async(settings=settings, text=original)

    # If unknown: do NOT translate blindly. Keep original as question_en to avoid damage.
    if lang in ("en", "en-us", "en-gb"):
        return NormalizedInput(question_en=original, user_language="en", original_text=original, confidence=conf)

    if lang == "unknown":
        return NormalizedInput(question_en=original, user_language="unknown", original_text=original, confidence=conf)

    # Translate → English
    tr = await translate_text_async(
        settings=settings,
        text=original,
        target_language="en",
        source_language=lang,
    )
    return NormalizedInput(question_en=tr.text, user_language=lang, original_text=original, confidence=conf)
