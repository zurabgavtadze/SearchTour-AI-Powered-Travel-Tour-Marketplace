from __future__ import annotations

from functools import lru_cache
from pathlib import Path
from typing import List

from pydantic import Field, SecretStr
from pydantic_settings import BaseSettings, SettingsConfigDict

BASE_DIR = Path(__file__).resolve().parents[1]  # .../backend


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=str(BASE_DIR / ".env"),
        env_file_encoding="utf-8",
        extra="ignore",
        populate_by_name=True,
    )

    app_name: str = "SearchTour Backend"
    env: str = Field(default="dev", description="dev|test|prod")

    cors_origins: List[str] = Field(default_factory=lambda: ["http://localhost:3000"])

    # --- Data paths
    chroma_dir: Path = Field(default=BASE_DIR / "data/chroma", validation_alias="CHROMA_PERSIST_DIR")
    chroma_collection: str = Field(default="searchtour", validation_alias="CHROMA_COLLECTION")
    tours_json_dir: Path = Field(default=BASE_DIR / "../frontend/content/tours")
    docs_dir: Path = Field(default=BASE_DIR / "../frontend/content/docs")
    default_language: str = Field(default="en")

    # --- Feature flags
    enable_rag: bool = Field(default=False, validation_alias="ENABLE_RAG")
    enable_llm: bool = Field(default=False, validation_alias="ENABLE_LLM")
    enable_llm_router: bool = Field(default=False, validation_alias="ENABLE_LLM_ROUTER")
    enable_lcel: bool = Field(default=False, validation_alias="ENABLE_LCEL")
    enable_debug_trace: bool = Field(default=False, validation_alias="ENABLE_DEBUG_TRACE")
    enable_retrieval_planning: bool = Field(default=False, validation_alias="ENABLE_RETRIEVAL_PLANNING")




    # --- Rate limiting
    rate_limit_enabled: bool = True
    read_rpm: int = 120
    write_rpm: int = 30

    # --- OpenAI
    openai_api_key: SecretStr | None = Field(default=None, validation_alias="OPENAI_API_KEY")
    openai_model: str = Field(default="gpt-4o-mini", validation_alias="OPENAI_MODEL")
    embedding_model: str = Field(default="text-embedding-3-small", validation_alias="EMBEDDING_MODEL")
    openai_base_url: str | None = Field(default=None, validation_alias="OPENAI_BASE_URL")

    # --- LLM runtime (LangChain expects these names)
    llm_provider: str = Field(default="openai", validation_alias="LLM_PROVIDER")
    chat_model: str = Field(default="gpt-4o-mini", validation_alias="OPENAI_MODEL")
    chat_temperature: float = Field(default=0.2, validation_alias="CHAT_TEMPERATURE")
    chat_max_tokens: int | None = Field(default=800, validation_alias="CHAT_MAX_TOKENS")
    llm_timeout_s: float | None = Field(default=30.0, validation_alias="LLM_TIMEOUT_S")
    llm_max_retries: int = Field(default=2, validation_alias="LLM_MAX_RETRIES")
    openai_organization: str | None = Field(default=None, validation_alias="OPENAI_ORGANIZATION")
    google_api_key: SecretStr | None = Field(default=None, validation_alias="GOOGLE_API_KEY")
    gemini_model: str = Field(default="gemini-2.5-pro", validation_alias="GEMINI_MODEL")

    # --- Mapbox
    mapbox_access_token: str | None = Field(default=None)

    # --- Geo warmup
    geo_warm_cache_on_startup: bool = Field(default=False)
    geo_warm_concurrency: int = Field(default=6, ge=1, le=20)

    # --- RAG safety
    rag_allow_reset: bool = Field(default=False, validation_alias="RAG_ALLOW_RESET")


@lru_cache(maxsize=1)
def get_settings() -> Settings:
    return Settings()
