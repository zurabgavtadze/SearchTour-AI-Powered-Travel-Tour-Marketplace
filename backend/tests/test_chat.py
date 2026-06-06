from __future__ import annotations

import os
from typing import Any

import pytest
from fastapi.testclient import TestClient


def _make_client() -> TestClient:
    """
    Create an app instance with flags forced OFF so tests are deterministic:
    - no LLM
    - no RAG (no Chroma/OpenAI key needed)
    """
    os.environ["ENABLE_LLM"] = "false"
    os.environ["ENABLE_RAG"] = "false"
    os.environ["GEO_WARM_CACHE_ON_STARTUP"] = "false"

    # Import AFTER env vars so Settings reads them correctly
    from app.main import create_app

    return TestClient(create_app())


def _assert_is_tool_result(item: dict[str, Any]) -> None:
    assert isinstance(item.get("name"), str)
    assert item.get("status") in ("ok", "error")
    assert "output" in item  # usually dict
    # error is optional


def _assert_is_citation(item: dict[str, Any]) -> None:
    # Keep this strict enough to catch regressions, but not so strict it blocks progress.
    assert isinstance(item.get("source_id"), str) and item["source_id"]
    assert isinstance(item.get("title"), str) and item["title"]
    assert isinstance(item.get("snippet"), str) and item["snippet"]
    # link field may be `uri` (backend canonical) or `url` (frontend legacy)
    if "uri" in item and item["uri"] is not None:
        assert isinstance(item["uri"], str)
    if "url" in item and item["url"] is not None:
        assert isinstance(item["url"], str)


def test_chat_accepts_minimal_request_and_returns_contract_shape() -> None:
    client = _make_client()

    payload = {
        "question": "What is your cancellation policy?",
        "session_id": "debug-session-1",
        "tour_id": None,
        "history": [
            {"role": "user", "content": "Hi"},
            {"role": "assistant", "content": "Hi! How can I help?"},
        ],
    }

    r = client.post("/chat", json=payload)
    assert r.status_code == 200, r.text

    data = r.json()
    assert isinstance(data, dict)

    # Contract: must always have answer, citations, tools
    assert isinstance(data.get("answer"), str) and data["answer"].strip()

    assert "citations" in data
    assert isinstance(data["citations"], list)

    assert "tools" in data
    assert isinstance(data["tools"], list)

    # Validate tool objects (if present)
    for t in data["tools"]:
        assert isinstance(t, dict)
        _assert_is_tool_result(t)

    # Validate citation objects (if present)
    for c in data["citations"]:
        assert isinstance(c, dict)
        _assert_is_citation(c)


def test_chat_rejects_missing_required_fields() -> None:
    client = _make_client()

    # Missing "question"
    payload = {
        "session_id": "debug-session-1",
        "tour_id": None,
        "history": [],
    }

    r = client.post("/chat", json=payload)
    assert r.status_code == 422
