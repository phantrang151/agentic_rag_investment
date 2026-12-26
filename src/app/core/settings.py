from typing import Literal

from pydantic import Field, SecretStr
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


class ObservabilitySettings(BaseSettings):
    model_config = SettingsConfigDict(
        env_prefix="OBS_", env_file=".env", extra="ignore", frozen=True, hide_input_in_errors=True
    )
    log_level: Literal["DEBUG", "INFO", "WARNING", "ERROR"] = "INFO"


class AppSettings(BaseSettings):
    model_config = SettingsConfigDict(
        env_prefix="APP_", env_file=".env", extra="ignore", frozen=True, hide_input_in_errors=True
    )

    env: Literal["local", "ci", "prod"] = "local"
    name: str = "agentic-rag-investment"
    database: DatabaseSettings = Field(default_factory=DatabaseSettings)
    observability: ObservabilitySettings = Field(default_factory=ObservabilitySettings)


def load_settings() -> AppSettings:
    return AppSettings()
