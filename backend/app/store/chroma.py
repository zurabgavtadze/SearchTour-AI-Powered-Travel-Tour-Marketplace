# app/store/chroma.py
from __future__ import annotations

import shutil
import os
from pathlib import Path
from typing import Any, NoReturn

from pydantic import SecretStr

from app.settings import Settings


class VectorStoreImportError(RuntimeError):
    """Raised when optional RAG dependencies are missing."""


def _require(dep: str, exc: Exception) -> NoReturn:
    msg = (
        f"Missing optional dependency '{dep}'. Install it to enable RAG.\n"
        "Example:\n"
        '  python -m pip install "chromadb" "langchain-chroma" "langchain-openai" "langchain-core"\n'
    )
    raise VectorStoreImportError(msg) from exc


def _secret_value(v: SecretStr | str | None) -> str | None:
    if v is None:
        return None
    if isinstance(v, SecretStr):
        return v.get_secret_value()
    return str(v)


def get_vectorstore(settings: Settings) -> Any:
    """
    Returns a persistent Chroma vector store wrapped by LangChain.

    Server can still start without these deps; only RAG features need them.
    """
    try:
        from langchain_chroma import Chroma  
    except Exception as exc:  # pragma: no cover
        try:
            from langchain.vectorstores import Chroma  
        except Exception as exc2:  # pragma: no cover
            _require("langchain-chroma", exc2)

    try:
        from langchain_openai import OpenAIEmbeddings  
    except Exception as exc:  # pragma: no cover
        _require("langchain-openai", exc)

    persist_dir = Path(settings.chroma_dir).expanduser()
    persist_dir.mkdir(parents=True, exist_ok=True)

    api_key = _secret_value(settings.openai_api_key)
    if not api_key:
        raise RuntimeError("OPENAI_API_KEY is not set (required for embeddings).")

    # This avoids mypy stub mismatch on OpenAIEmbeddings(...) kwargs.
    os.environ["OPENAI_API_KEY"] = api_key

    if settings.openai_base_url:
        os.environ["OPENAI_BASE_URL"] = str(settings.openai_base_url)

    embeddings = OpenAIEmbeddings(model=settings.embedding_model)


    return Chroma(
        collection_name=settings.chroma_collection,
        persist_directory=str(persist_dir),
        embedding_function=embeddings,
    )


def reset_store(settings: Settings) -> None:
    """
    Deletes persisted Chroma directory (dev only).
    Guarded by RAG_ALLOW_RESET=true.
    """
    if not bool(settings.rag_allow_reset):
        raise RuntimeError("Refusing to reset Chroma. Set RAG_ALLOW_RESET=true to allow.")

    persist_dir = Path(settings.chroma_dir).expanduser()
    if persist_dir.exists():
        shutil.rmtree(persist_dir)
