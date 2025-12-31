from __future__ import annotations

from functools import lru_cache
from pathlib import Path
import os

from pydantic import Field, field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict

REPO_ROOT = Path(__file__).resolve().parents[3]


def load_env_file(filename: str = ".env") -> None:
    """Load repo-level .env without overriding existing environment variables."""
    current = Path(__file__).resolve()
    env_path: Path | None = None
    for parent in [current.parent, *current.parents]:
        candidate = parent / filename
        if candidate.exists():
            env_path = candidate
            break
    if env_path is None:
        return

    for line in env_path.read_text(encoding="utf-8").splitlines():
        stripped = line.strip()
        if not stripped or stripped.startswith("#") or "=" not in stripped:
            continue
        key, value = stripped.split("=", 1)
        os.environ.setdefault(key, value)


class Settings(BaseSettings):
    # Provider selection: openai, lmstudio, gemini, deepseek
    llm_provider: str = Field(default="lmstudio", alias="LLM_PROVIDER")

    # Common settings
    llm_timeout: float = Field(default=30.0, alias="LLM_TIMEOUT", gt=0)
    llm_max_retries: int = Field(default=2, alias="LLM_MAX_RETRIES", ge=0)

    # OpenAI configuration
    openai_api_key: str | None = Field(default=None, alias="OPENAI_API_KEY")
    openai_model: str = Field(default="gpt-4o-mini", alias="OPENAI_MODEL")

    # LM Studio / Local OpenAI-compatible configuration
    llm_base_url: str | None = Field(default=None, alias="LLM_BASE_URL")
    llm_model: str | None = Field(default=None, alias="LLM_MODEL")
    llm_api_key: str = Field(default="lm-studio", alias="LLM_API_KEY")

    # DeepSeek configuration (OpenAI-compatible)
    deepseek_api_key: str | None = Field(default=None, alias="DEEPSEEK_API_KEY")
    deepseek_model: str = Field(default="deepseek-chat", alias="DEEPSEEK_MODEL")
    deepseek_base_url: str = Field(default="https://api.deepseek.com", alias="DEEPSEEK_BASE_URL")

    # Google Gemini configuration
    gemini_api_key: str | None = Field(default=None, alias="GEMINI_API_KEY")
    gemini_model: str = Field(default="models/gemini-3-flash-preview", alias="GEMINI_MODEL")

    # Model capability configuration
    model_capabilities_path: Path = Field(
        default=REPO_ROOT / "backend" / "config" / "model_capabilities.json",
        alias="MODEL_CAPABILITIES_PATH",
    )

    # Feature flags
    enable_rag: bool = Field(default=False, alias="ENABLE_RAG")
    enable_tools: bool = Field(default=False, alias="ENABLE_TOOLS")
    data_dir: Path = Field(default=REPO_ROOT / "data", alias="DATA_DIR")
    database_url: str = Field(
        default="postgresql+psycopg://postgres:postgres@localhost:5432/kidney_care",
        alias="DATABASE_URL",
    )

    # Auth token settings
    auth_token_secret: str = Field(default="dev-secret", alias="AUTH_TOKEN_SECRET")
    auth_token_ttl_seconds: int = Field(default=86400, alias="AUTH_TOKEN_TTL_SECONDS", ge=60)

    # OpenTelemetry tracing
    otel_enabled: bool = Field(default=False, alias="OTEL_ENABLED")
    otel_service_name: str = Field(default="kidney-care-assistant", alias="OTEL_SERVICE_NAME")
    otel_exporter_otlp_endpoint: str | None = Field(default=None, alias="OTEL_EXPORTER_OTLP_ENDPOINT")
    otel_exporter_otlp_protocol: str = Field(default="grpc", alias="OTEL_EXPORTER_OTLP_PROTOCOL")
    otel_sample_rate: float = Field(default=1.0, alias="OTEL_SAMPLE_RATE", ge=0.0, le=1.0)


    # ========== RAG 配置（新增）==========
    # OpenAI
    OPENAI_API_KEY: str = ""
    EMBEDDING_MODEL: str = "BAAI/bge-m3"
    LLM_MODEL: str = "gpt-4-turbo"
    
    # FAISS
    FAISS_BASE_DIR: Path = Path("data/faiss")
    UPLOAD_BASE_DIR: Path = Path("data/uploads")
    
    # Chunking
    CHUNK_SIZE: int = 600
    CHUNK_OVERLAP: int = 80
    
    # 检索
    TOP_K: int = 10
    TOP_K_MAX: int = 20
    CONTEXT_MAX_TOKENS: int = 4000
    MIN_SCORE: float = 0.2
    
    # Prompt
    PROMPT_VERSION: str = "v1.0"

    model_config = SettingsConfigDict(
        env_file=REPO_ROOT / ".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )

    @field_validator("model_capabilities_path", mode="after")
    def _ensure_capabilities_path(cls, value: Path) -> Path:
        """Ensure the capabilities path is absolute and anchored at repo root when given relatively."""
        if value.is_absolute():
            return value
        return REPO_ROOT / value


@lru_cache(maxsize=1)
def get_settings() -> Settings:
    return Settings()
