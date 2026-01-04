from __future__ import annotations

import shutil
from pathlib import Path
from typing import Any, NoReturn

from app.settings import Settings


class VectorStoreImportError(RuntimeError):
    """Raised when optional RAG dependencies are missing."""


def _require(dep: str, exc: Exception) -> NoReturn:
    msg = (
        f"Missing optional dependency '{dep}'. Install it to enable RAG.\n"
        "Example:\n"
        "  python -m pip install chromadb langchain langchain-openai langchain-chroma\n"
    )
    raise VectorStoreImportError(msg) from exc


def get_vectorstore(settings: Settings) -> Any:
    """
    Returns a persistent Chroma vector store wrapped by LangChain.

    (Server can still start without these deps; only RAG features need them.)
    """
    try:
        from langchain_chroma import Chroma  # type: ignore
    except Exception as exc:  # pragma: no cover
        try:
            from langchain.vectorstores import Chroma  # type: ignore
        except Exception as exc2:  # pragma: no cover
            _require("langchain-chroma", exc2)

    try:
        from langchain_openai import OpenAIEmbeddings  # type: ignore
    except Exception as exc:  # pragma: no cover
        _require("langchain-openai", exc)

    persist_dir = Path(settings.chroma_dir).expanduser()
    persist_dir.mkdir(parents=True, exist_ok=True)

    embeddings = OpenAIEmbeddings(
        model=settings.embedding_model,
        api_key=settings.openai_api_key,
        base_url=settings.openai_base_url,
        timeout=float(getattr(settings.llm, "timeout_s", 30.0)),
    )

    return Chroma(
        collection_name=settings.chroma_collection,
        persist_directory=str(persist_dir),
        embedding_function=embeddings,
    )


def reset_store(settings: Settings) -> None:
    """
    Deletes persisted Chroma directory (dev only).
    Guarded by RAG__ALLOW_RESET=true.
    """
    if not getattr(settings.rag, "allow_reset", False):
        raise RuntimeError("Refusing to reset Chroma. Set RAG__ALLOW_RESET=true to allow.")

    persist_dir = Path(settings.chroma_dir).expanduser()
    if persist_dir.exists():
        shutil.rmtree(persist_dir)
