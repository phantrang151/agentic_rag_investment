from typing import Literal

from pydantic import Field, SecretStr, field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


# read from .env file and environment variables,
# only reads from DB_, ignore other prefixes,
# and freeze the settings to prevent modification
class DatabaseSettings(BaseSettings):
    model_config = SettingsConfigDict(
        env_prefix="DB_", env_file=".env", extra="ignore", frozen=True, hide_input_in_errors=True
    )

    url: SecretStr
    pool_min: int = Field(default=1, ge=1)
    pool_max: int = Field(default=5, ge=1)
    connect_timeout_s: int = Field(default=5, ge=1)
    acquire_timeout_s: int = Field(default=5, ge=1)
    statement_timeout_ms: int = Field(default=3000, ge=1)
    lock_timeout_ms: int = Field(default=2000, ge=1)
    stale_after_s: int = Field(default=300, ge=60)

    @field_validator("url")
    @classmethod
    def check_url(cls, url: SecretStr) -> SecretStr:
        if not url.get_secret_value().startswith("postgresql://"):
            raise ValueError("DB_URL must start with postgresql://")
        return url


class IngestionSettings(BaseSettings):
    model_config = SettingsConfigDict(
        env_prefix="INGEST_",
        env_file=".env",
        extra="ignore",
        frozen=True,
        hide_input_in_errors=True,
    )
    splitter: Literal["recursive", "line"] = "recursive"
    chunk_size: int = Field(default=1000, ge=100)
    chunk_overlap: int = Field(default=150, ge=0)
    embedding_model: str = Field(default="ibm-granite/granite-embedding-small-english-r2")
    pdf_folder: str = Field(default="data/pdfs")


class ObservabilitySettings(BaseSettings):
    model_config = SettingsConfigDict(
        env_prefix="OBS_", env_file=".env", extra="ignore", frozen=True, hide_input_in_errors=True
    )
    log_level: Literal["DEBUG", "INFO", "WARNING", "ERROR"] = "INFO"


class AdminSettings(BaseSettings):
    model_config = SettingsConfigDict(
        env_prefix="ADMIN_", env_file=".env", extra="ignore", frozen=True, hide_input_in_errors=True
    )

    key: SecretStr | None = Field(default=None, min_length=16)  # None: switched off


class AppSettings(BaseSettings):
    model_config = SettingsConfigDict(
        env_prefix="APP_", env_file=".env", extra="ignore", frozen=True, hide_input_in_errors=True
    )

    env: Literal["local", "ci", "prod"] = "local"
    name: str = "agentic-rag-investment"
    database: DatabaseSettings = Field(default_factory=DatabaseSettings)
    observability: ObservabilitySettings = Field(default_factory=ObservabilitySettings)
    ingestion: IngestionSettings = Field(default_factory=IngestionSettings)
    admin: AdminSettings = Field(default_factory=AdminSettings)


def load_settings() -> AppSettings:
    return AppSettings()
