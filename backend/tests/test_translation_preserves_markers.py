from __future__ import annotations

from dataclasses import dataclass
import pytest

from app.services.llm import translator as tr


@dataclass
class FakeMsg:
    content: str


class FakeModel:
    def __init__(self, out: str):
        self._out = out

    def invoke(self, prompt: str) -> FakeMsg:
        return FakeMsg(content=self._out)

    async def ainvoke(self, prompt: str) -> FakeMsg:
        return FakeMsg(content=self._out)


class FakeSettings:
    # only here because translate_* expects settings, but our fake model ignores it
    pass


@pytest.mark.asyncio
async def test_translate_async_preserves_markers(monkeypatch):
    before = "Hello [policy:abc] and [tool:refund_calc]. Price 100€."
    after = "Hei [policy:abc] ja [tool:refund_calc]. Hinta 100€."

    monkeypatch.setattr("app.services.llm.translator.get_chat_model", lambda settings: FakeModel(after), raising=True)

    res = await tr.translate_text_async(
        settings=FakeSettings(),
        text=before,
        target_language="fi",
        source_language="en",
    )
    assert res.text == after  # exact output returned
    # markers preserved => no exception
    assert "[policy:abc]" in res.text
    assert "[tool:refund_calc]" in res.text


@pytest.mark.asyncio
async def test_translate_async_raises_if_marker_removed(monkeypatch):
    before = "Hello [policy:abc] and [tool:refund_calc]."
    # removed one marker
    after = "Hei [policy:abc] ja refund_calc."

    monkeypatch.setattr("app.services.llm.translator.get_chat_model", lambda settings: FakeModel(after), raising=True)

    with pytest.raises(tr.TranslationError):
        await tr.translate_text_async(
            settings=FakeSettings(),
            text=before,
            target_language="fi",
            source_language="en",
        )


@pytest.mark.asyncio
async def test_translate_async_raises_if_new_marker_added(monkeypatch):
    before = "Hello [policy:abc]."
    # introduces new marker that didn't exist before
    after = "Hei [policy:abc]. Katso myös [guide:xyz]."

    monkeypatch.setattr("app.services.llm.translator.get_chat_model", lambda settings: FakeModel(after), raising=True)

    with pytest.raises(tr.TranslationError):
        await tr.translate_text_async(
            settings=FakeSettings(),
            text=before,
            target_language="fi",
            source_language="en",
        )


def test_translate_sync_preserves_markers(monkeypatch):
    before = "Hello [guide:ages-info] and [tour:5DCAT]."
    after = "Hola [guide:ages-info] y [tour:5DCAT]."

    monkeypatch.setattr("app.services.llm.translator.get_chat_model", lambda settings: FakeModel(after), raising=True)

    res = tr.translate_text(
        settings=FakeSettings(),
        text=before,
        target_language="es",
        source_language="en",
    )
    assert res.text == after
    assert "[guide:ages-info]" in res.text
    assert "[tour:5DCAT]" in res.text


def test_translate_sync_raises_if_markers_changed(monkeypatch):
    before = "Hello [tour:5DCAT]."
    # changed marker content => treated as missing+added
    after = "Hola [tour:OTHER]."

    monkeypatch.setattr("app.services.llm.translator.get_chat_model", lambda settings: FakeModel(after), raising=True)

    with pytest.raises(tr.TranslationError):
        tr.translate_text(
            settings=FakeSettings(),
            text=before,
            target_language="es",
            source_language="en",
        )
