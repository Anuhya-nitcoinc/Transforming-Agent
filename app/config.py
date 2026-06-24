from __future__ import annotations

from functools import lru_cache

from pydantic import Field, field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict
from sqlalchemy.engine import make_url


class Settings(BaseSettings):
    database_url: str = Field(alias="DATABASE_URL")
    redis_url: str = Field("redis://localhost:6379/0", alias="REDIS_URL")
    celery_broker_url: str | None = Field(None, alias="CELERY_BROKER_URL")
    celery_result_backend: str | None = Field(None, alias="CELERY_RESULT_BACKEND")
    app_env: str = Field("development", alias="APP_ENV")
    log_level: str = Field("INFO", alias="LOG_LEVEL")
    confidence_threshold: float = Field(0.85, alias="CONFIDENCE_THRESHOLD")
    max_retries: int = Field(3, alias="MAX_RETRIES")
    cors_origins: str = Field("", alias="CORS_ORIGINS")
    intake_folder: str = Field("./intake_files", alias="INTAKE_FOLDER")
    max_file_size_mb: int = Field(100, alias="MAX_FILE_SIZE_MB")
    supported_formats: str = Field("csv,json,xml,xlsx,edi,fixed_width,sqlite,ptc_db", alias="SUPPORTED_FORMATS")
    anthropic_api_key: str | None = Field(None, alias="ANTHROPIC_API_KEY")
    cohere_api_key: str | None = Field(None, alias="COHERE_API_KEY")
    output_folder: str = Field("./output_files", alias="OUTPUT_FOLDER")
    compress_threshold_mb: float = Field(10.0, alias="COMPRESS_THRESHOLD_MB")
    file_retention_days: int = Field(7, alias="FILE_RETENTION_DAYS")
    claude_model: str = Field("claude-sonnet-4-6", alias="CLAUDE_MODEL")
    claude_max_tokens: int = Field(4096, alias="CLAUDE_MAX_TOKENS")
    cohere_model: str = Field("command-a-03-2025", alias="COHERE_MODEL")
    mapping_cache_ttl_hours: int = Field(24, alias="MAPPING_CACHE_TTL_HOURS")

    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8", extra="ignore")

    @field_validator("database_url")
    @classmethod
    def ensure_async_database_url(cls, value: str) -> str:
        if value.startswith("postgresql+asyncpg://"):
            normalized = value
        elif value.startswith("postgresql://"):
            normalized = value.replace("postgresql://", "postgresql+asyncpg://", 1)
        elif value.startswith("postgres://"):
            normalized = value.replace("postgres://", "postgresql+asyncpg://", 1)
        else:
            normalized = value

        url = make_url(normalized)
        query = dict(url.query)
        query.pop("pgbouncer", None)
        if "sslmode" in query and "ssl" not in query:
            query["ssl"] = query.pop("sslmode")
        return url.set(query=query).render_as_string(hide_password=False)

    @property
    def broker_url(self) -> str:
        return self.celery_broker_url or self.redis_url

    @property
    def result_backend_url(self) -> str:
        return self.celery_result_backend or self.redis_url

    @property
    def cors_origin_list(self) -> list[str]:
        origins = [item.strip() for item in self.cors_origins.split(",") if item.strip()]
        if "http://localhost:5173" not in origins:
            origins.append("http://localhost:5173")
        return origins

    @property
    def supported_format_list(self) -> list[str]:
        return [item.strip() for item in self.supported_formats.split(",") if item.strip()]


@lru_cache
def get_settings() -> Settings:
    return Settings()


settings = get_settings()
