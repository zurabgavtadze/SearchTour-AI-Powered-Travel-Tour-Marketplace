from __future__ import annotations

from functools import lru_cache
from pathlib import Path
from typing import Literal

from pydantic import BaseModel, Field, SecretStr, field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


class PathsSettings(BaseModel):
    """Filesystem locations (Single Source of Truth)."""

    tours_json_path: Path = Field(default=Path("data/tours.json"))
    docs_dir: Path = Field(default=Path("data/docs"))
    chroma_dir: Path = Field(default=Path("data/chroma"))

    @field_validator("tours_json_path", "docs_dir", "chroma_dir")
    @classmethod
    def _expand(cls, v: Path) -> Path:
        return v.expanduser()


class LLMSettings(BaseModel):
    """
    LLM + embeddings configuration.

    Centralizes secrets + model IDs (services should not own secrets).
    """

    enabled: bool = False
    provider: Literal["openai"] = "openai"

    openai_api_key: SecretStr | None = None
    openai_base_url: str | None = None

    chat_model: str = "gpt-4o-mini"
    embedding_model: str = "text-embedding-3-small"
    timeout_s: float = 30.0


class RAGSettings(BaseModel):
    """Retrieval configuration and Chroma settings."""

    enabled: bool = False
    collection: str = "searchtour"
    top_k: int = 6
    max_context_chunks: int = 8
    allow_reset: bool = False  # dev-only destructive flag


class SecuritySettings(BaseModel):
    cors_origins: list[str] = Field(default_factory=lambda: ["http://localhost:3000"])
    max_question_chars: int = 4000


class ObservabilitySettings(BaseModel):
    log_level: str = "INFO"
    rate_limit_enabled: bool = False
    chat_rpm: int = 60
    read_rpm: int = 120


class AppSettings(BaseSettings):
    """
    Central settings object.

    Supports nested env vars via `__`, e.g:
      LLM__OPENAI_API_KEY=...
      RAG__ENABLED=true
      PATHS__TOURS_JSON_PATH=...
    """

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        env_nested_delimiter="__",
        extra="ignore",
    )

    env: Literal["dev", "test", "prod"] = "dev"
    debug: bool = False

    paths: PathsSettings = Field(default_factory=PathsSettings)
    llm: LLMSettings = Field(default_factory=LLMSettings)
    rag: RAGSettings = Field(default_factory=RAGSettings)
    security: SecuritySettings = Field(default_factory=SecuritySettings)
    observability: ObservabilitySettings = Field(default_factory=ObservabilitySettings)

    # ---- Flat aliases (backward compatible with older code) ----
    @property
    def tours_json_path(self) -> Path:
        return self.paths.tours_json_path

    @property
    def docs_dir(self) -> Path:
        return self.paths.docs_dir

    @property
    def chroma_dir(self) -> Path:
        return self.paths.chroma_dir

    @property
    def chroma_collection(self) -> str:
        return self.rag.collection

    @property
    def top_k(self) -> int:
        return self.rag.top_k

    @property
    def max_context_chunks(self) -> int:
        return self.rag.max_context_chunks

    @property
    def enable_rag(self) -> bool:
        return self.rag.enabled

    @property
    def enable_llm(self) -> bool:
        return self.llm.enabled

    @property
    def max_question_chars(self) -> int:
        return self.security.max_question_chars

    @property
    def openai_api_key(self) -> str | None:
        return self.llm.openai_api_key.get_secret_value() if self.llm.openai_api_key else None

    @property
    def openai_base_url(self) -> str | None:
        return self.llm.openai_base_url

    @property
    def chat_model(self) -> str:
        return self.llm.chat_model

    @property
    def embedding_model(self) -> str:
        return self.llm.embedding_model


# ✅ the name your other modules import
Settings = AppSettings


@lru_cache(maxsize=1)
def get_settings() -> Settings:
    return Settings()
