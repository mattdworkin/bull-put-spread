from functools import lru_cache
from typing import Literal

from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8", extra="ignore")

    database_url: str = Field(
        # Zero-setup default for the CLI tool; set DATABASE_URL to a
        # postgresql+psycopg:// URL (see docker-compose.yml) for Postgres.
        default="sqlite:///./bps.db",
        alias="DATABASE_URL",
    )
    live_trading_enabled: bool = Field(default=False, alias="LIVE_TRADING_ENABLED")
    broker_mode: Literal["paper", "dry_run_live", "live"] = Field(default="paper", alias="BROKER_MODE")
    market_data_mode: Literal["mock"] = Field(default="mock", alias="MARKET_DATA_MODE")
    require_manual_approval: bool = Field(default=True, alias="REQUIRE_MANUAL_APPROVAL")
    api_cors_origins: str = Field(default="http://localhost:3000", alias="API_CORS_ORIGINS")
    enable_scheduler: bool = Field(default=False, alias="ENABLE_SCHEDULER")

    @property
    def cors_origins(self) -> list[str]:
        return [origin.strip() for origin in self.api_cors_origins.split(",") if origin.strip()]


@lru_cache
def get_settings() -> Settings:
    return Settings()

