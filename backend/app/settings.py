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

    chroma_dir: Path = Field(default=Path("data/chroma"))
    tours_json_dir: Path = Field(default=Path("../frontend/content/tours"))

    rate_limit_enabled: bool = True
    read_rpm: int = 120
    write_rpm: int = 30

    # ---- OpenAI (env: OPENAI_API_KEY, OPENAI_MODEL, OPENAI_EMBED_MODEL)
    openai_api_key: SecretStr | None = Field(default=None)
    openai_model: str = Field(default="gpt-4o-mini")
    openai_embed_model: str = Field(default="text-embedding-3-small")

    #---- Mapbox (env: MAPBOX_ACCESS_TOKEN)
    mapbox_access_token: str | None = Field(default=None)

    #---- Geo warmup settings
    geo_warm_cache_on_startup: bool = Field(default=False)
    geo_warm_concurrency: int = Field(default=6, ge=1, le=20)



@lru_cache(maxsize=1)
def get_settings() -> Settings:
    return Settings()

from pydantic import Field
