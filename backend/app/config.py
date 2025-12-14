from __future__ import annotations

from functools import lru_cache
from pathlib import Path

from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict

REPO_ROOT = Path(__file__).resolve().parents[2]


class Settings(BaseSettings):
    llm_base_url: str | None = Field(default=None, alias="LLM_BASE_URL")
    llm_model: str | None = Field(default=None, alias="LLM_MODEL")
    llm_api_key: str = Field(default="lm-studio", alias="LLM_API_KEY")
    llm_timeout: float = Field(default=30.0, alias="LLM_TIMEOUT", gt=0)
    llm_max_retries: int = Field(default=2, alias="LLM_MAX_RETRIES", ge=0)
    enable_rag: bool = Field(default=False, alias="ENABLE_RAG")
    enable_tools: bool = Field(default=False, alias="ENABLE_TOOLS")
    data_dir: Path = Field(default=REPO_ROOT / "data", alias="DATA_DIR")

    model_config = SettingsConfigDict(
        env_file=REPO_ROOT / ".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )


@lru_cache(maxsize=1)
def get_settings() -> Settings:
    return Settings()
