# tests/test_llm_router.py
from __future__ import annotations

from typing import Any

import pytest

from app.schemas.plan import RouterDecision, Intent
from app.settings import Settings
from app.services import llm_router


class _FakeMsg:
    def __init__(self, content: str) -> None:
        self.content = content


class _FakeModel:
    def __init__(self, content: str) -> None:
        self._content = content

    def invoke(self, *_args: Any, **_kwargs: Any) -> _FakeMsg:
        return _FakeMsg(self._content)


def test_llm_router_parses_valid_json(monkeypatch: pytest.MonkeyPatch) -> None:
    settings = Settings(enable_llm=True)

    fake_json = """
    {
      "intent": "policy",
      "doc_types": ["policy"],
      "needs_tools": false,
      "needs_rag": true,
      "response_language": "en"
    }
    """.strip()

    monkeypatch.setattr(llm_router, "_get_router_model", lambda _s: _FakeModel(fake_json))

    dec = llm_router.route_llm(question="What is cancellation policy?", locale="en-US", settings=settings)

    assert isinstance(dec, RouterDecision)
    assert dec.intent == Intent.policy
    assert dec.doc_types == ["policy"]
    assert dec.needs_tools is False
    assert dec.needs_rag is True
    assert dec.response_language == "en"


def test_llm_router_raises_on_non_json(monkeypatch: pytest.MonkeyPatch) -> None:
    settings = Settings(enable_llm=True)

    monkeypatch.setattr(llm_router, "_get_router_model", lambda _s: _FakeModel("not json"))

    with pytest.raises(llm_router.LLMRouterError):
        llm_router.route_llm(question="x", locale="en", settings=settings)
