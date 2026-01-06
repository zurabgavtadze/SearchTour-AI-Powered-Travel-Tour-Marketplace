from __future__ import annotations

from functools import lru_cache
from pathlib import Path
from typing import List

from pydantic import Field, SecretStr
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )

    app_name: str = "SearchTour Backend"
    env: str = Field(default="dev", description="dev|test|prod")

    cors_origins: List[str] = Field(default_factory=lambda: ["http://localhost:3000"])

    # --- Data paths
    chroma_dir: Path = Field(default=Path("data/chroma"))
    chroma_collection: str = Field(default="searchtour")
    tours_json_dir: Path = Field(default=Path("../frontend/content/tours"))
    docs_dir: Path = Field(default=Path("../frontend/content/docs"))
    default_language: str = Field(default="en")

    # --- Feature flags
    enable_rag: bool = Field(default=False)
    enable_llm: bool = Field(default=False)

    # --- Rate limiting
    rate_limit_enabled: bool = True
    read_rpm: int = 120
    write_rpm: int = 30

    # --- OpenAI
    openai_api_key: SecretStr | None = Field(default=None)
    openai_model: str = Field(default="gpt-4o-mini")
    embedding_model: str = Field(default="text-embedding-3-small")
    openai_base_url: str | None = Field(default=None)

    # --- Mapbox
    mapbox_access_token: str | None = Field(default=None)

    # --- Geo warmup
    geo_warm_cache_on_startup: bool = Field(default=False)
    geo_warm_concurrency: int = Field(default=6, ge=1, le=20)

    # --- RAG safety
    rag_allow_reset: bool = Field(default=False)


@lru_cache(maxsize=1)
def get_settings() -> Settings:
    return Settings()
