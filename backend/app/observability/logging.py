from __future__ import annotations

import json
import logging
import sys
import time
import uuid
from contextvars import ContextVar
from dataclasses import dataclass
from datetime import datetime, timezone
from typing import Any, Iterable, Optional

from starlette.middleware.base import BaseHTTPMiddleware
from starlette.requests import Request
from starlette.types import ASGIApp

# ---- request context (correlation) ----

_request_id: ContextVar[str] = ContextVar("request_id", default="-")


def get_request_id() -> str:
    return _request_id.get()


def set_request_id(value: str) -> None:
    _request_id.set(value)


# ---- formatting ----

class _ContextFilter(logging.Filter):
    """Inject request_id + service metadata into every log record."""

    def __init__(self, service: str, env: str) -> None:
        super().__init__()
        self._service = service
        self._env = env

    def filter(self, record: logging.LogRecord) -> bool:  # noqa: A003
        record.request_id = get_request_id()
        record.service = self._service
        record.environment = self._env
        return True


class JsonFormatter(logging.Formatter):
    """Minimal JSON logs (works great in Docker/CI)."""

    def format(self, record: logging.LogRecord) -> str:
        payload: dict[str, Any] = {
            "ts": datetime.now(timezone.utc).isoformat(),
            "level": record.levelname,
            "logger": record.name,
            "msg": record.getMessage(),
            "request_id": getattr(record, "request_id", "-"),
            "service": getattr(record, "service", "backend"),
            "environment": getattr(record, "environment", "dev"),
        }

        # Common extras if present
        for k in ("method", "path", "status_code", "duration_ms", "event", "model", "tool_name"):
            if hasattr(record, k):
                payload[k] = getattr(record, k)

        if record.exc_info:
            payload["exc_info"] = self.formatException(record.exc_info)

        return json.dumps(payload, ensure_ascii=False)


def setup_logging(settings: Any) -> None:
    """
    Configure root logging once.

    Expected (optional) settings fields:
      - service_name: str
      - environment: str
      - log_level: str (INFO/DEBUG/...)
      - log_format: str ("json" or "text")
    """
    service = str(getattr(settings, "service_name", "searchtour-backend"))
    env = str(getattr(settings, "environment", "dev"))
    level_name = str(getattr(settings, "log_level", "INFO")).upper()
    log_format = str(getattr(settings, "log_format", "text")).lower()

    level = getattr(logging, level_name, logging.INFO)

    root = logging.getLogger()
    root.setLevel(level)

    # Clear default handlers (important in reload/dev)
    for h in list(root.handlers):
        root.removeHandler(h)

    handler = logging.StreamHandler(sys.stdout)
    handler.setLevel(level)

    handler.addFilter(_ContextFilter(service=service, env=env))

    if log_format == "json":
        handler.setFormatter(JsonFormatter())
    else:
        handler.setFormatter(
            logging.Formatter(
                fmt="%(asctime)s %(levelname)s %(name)s "
                    "[rid=%(request_id)s] %(message)s",
                datefmt="%Y-%m-%d %H:%M:%S",
            )
        )

    root.addHandler(handler)

    # Make uvicorn loggers play nicely with our root handler
    for name in ("uvicorn", "uvicorn.error", "uvicorn.access"):
        lg = logging.getLogger(name)
        lg.handlers.clear()
        lg.propagate = True
        lg.setLevel(level)


# ---- middleware ----

class RequestLoggingMiddleware(BaseHTTPMiddleware):
    """
    - sets request id (from X-Request-Id or generated)
    - logs request completion with duration
    """

    def __init__(
        self,
        app: ASGIApp,
        *,
        header_name: str = "X-Request-Id",
        log_requests: bool = True,
    ) -> None:
        super().__init__(app)
        self.header_name = header_name
        self.log_requests = log_requests
        self.logger = logging.getLogger("app.request")

    async def dispatch(self, request: Request, call_next):
        rid = request.headers.get(self.header_name) or str(uuid.uuid4())
        token = _request_id.set(rid)

        start = time.perf_counter()
        status_code: int = 500
        try:
            response = await call_next(request)
            status_code = response.status_code
            response.headers[self.header_name] = rid
            return response
        finally:
            duration_ms = int((time.perf_counter() - start) * 1000)
            if self.log_requests:
                self.logger.info(
                    "%s %s -> %s (%sms)",
                    request.method,
                    request.url.path,
                    status_code,
                    duration_ms,
                    extra={
                        "method": request.method,
                        "path": request.url.path,
                        "status_code": status_code,
                        "duration_ms": duration_ms,
                        "event": "http_request",
                    },
                )
            _request_id.reset(token)


def install_request_logging(app: Any, settings: Any) -> None:
    """Convenience hook for app/main.py."""
    header = str(getattr(settings, "request_id_header", "X-Request-Id"))
    log_requests = bool(getattr(settings, "log_requests", True))
    app.add_middleware(RequestLoggingMiddleware, header_name=header, log_requests=log_requests)


# ---- LangChain callback (observability without leaking prompts) ----

@dataclass(frozen=True)
class LangChainLogPolicy:
    """
    Controls what we log from LangChain events.
    Defaults are safe: never log prompts, only sizes + metadata.
    """
    log_prompts: bool = False
    log_outputs: bool = False
    max_preview_chars: int = 240


def _safe_preview(text: str, max_chars: int) -> str:
    if len(text) <= max_chars:
        return text
    return text[:max_chars] + "…"


def get_langchain_callbacks(settings: Any) -> list[Any]:
    """
    Return callback handlers to attach to LangChain runnables/models.
    Keeps your main code clean: settings decides what runs.
    """
    enabled = bool(getattr(settings, "langchain_logging", True))
    if not enabled:
        return []
    policy = LangChainLogPolicy(
        log_prompts=bool(getattr(settings, "log_llm_prompts", False)),
        log_outputs=bool(getattr(settings, "log_llm_outputs", False)),
        max_preview_chars=int(getattr(settings, "log_llm_preview_chars", 240)),
    )
    return [LangChainLoggingCallback(policy=policy)]


class LangChainLoggingCallback:
    """
    Lightweight LangChain callback.

    Works across many LangChain versions by not relying on internals.
    We intentionally avoid logging full prompts/outputs by default.
    """

    def __init__(self, policy: LangChainLogPolicy) -> None:
        self.policy = policy
        self.logger = logging.getLogger("app.langchain")

    # LLM events
    def on_llm_start(self, serialized: dict[str, Any], prompts: list[str], **kwargs: Any) -> None:
        model = _extract_model(serialized)
        extra: dict[str, Any] = {
            "event": "llm_start",
            "model": model,
            "prompt_count": len(prompts),
            "prompt_chars": sum(len(p) for p in prompts),
        }
        if self.policy.log_prompts and prompts:
            extra["prompt_preview"] = _safe_preview(prompts[0], self.policy.max_preview_chars)
        self.logger.info("LLM start", extra=extra)

    def on_llm_end(self, response: Any, **kwargs: Any) -> None:
        usage = _extract_usage(response)
        extra: dict[str, Any] = {"event": "llm_end"}
        if usage:
            extra.update(usage)
        if self.policy.log_outputs:
            text = _extract_text(response)
            if text:
                extra["output_preview"] = _safe_preview(text, self.policy.max_preview_chars)
        self.logger.info("LLM end", extra=extra)

    def on_llm_error(self, error: BaseException, **kwargs: Any) -> None:
        self.logger.exception("LLM error", extra={"event": "llm_error"})

    # Tool events (LangChain tools, not your deterministic tools module)
    def on_tool_start(self, serialized: dict[str, Any], input_str: str, **kwargs: Any) -> None:
        name = (serialized or {}).get("name") or (serialized or {}).get("id") or "tool"
        extra: dict[str, Any] = {"event": "tool_start", "tool_name": str(name)}
        self.logger.info("Tool start", extra=extra)

    def on_tool_end(self, output: str, **kwargs: Any) -> None:
        extra: dict[str, Any] = {"event": "tool_end"}
        if self.policy.log_outputs:
            extra["tool_output_preview"] = _safe_preview(str(output), self.policy.max_preview_chars)
        self.logger.info("Tool end", extra=extra)

    def on_tool_error(self, error: BaseException, **kwargs: Any) -> None:
        self.logger.exception("Tool error", extra={"event": "tool_error"})


def _extract_model(serialized: dict[str, Any]) -> str:
    # Different providers store it differently; best-effort only.
    return (
        str(serialized.get("kwargs", {}).get("model"))
        or str(serialized.get("kwargs", {}).get("model_name"))
        or str(serialized.get("name", "unknown"))
    )


def _extract_usage(response: Any) -> dict[str, Any]:
    """
    Best-effort token usage extraction across providers.
    We keep it defensive to avoid version breakage.
    """
    try:
        # Many responses have `llm_output` with token usage
        llm_output = getattr(response, "llm_output", None) or getattr(response, "response_metadata", None)
        if isinstance(llm_output, dict):
            usage = llm_output.get("token_usage") or llm_output.get("usage")
            if isinstance(usage, dict):
                return {k: usage[k] for k in usage.keys()}
    except Exception:
        return {}
    return {}


def _extract_text(response: Any) -> str:
    try:
        # Common shape: response.generations[0][0].text
        gens = getattr(response, "generations", None)
        if gens and gens[0] and gens[0][0]:
            return str(getattr(gens[0][0], "text", "") or "")
    except Exception:
        return ""
    return ""
