"""Environment-driven application configuration using Pydantic BaseSettings."""

from decimal import Decimal
from functools import lru_cache

from pydantic import AliasChoices, Field
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Application settings loaded from environment variables or .env file."""

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )

    app_name: str = "doc-extract-pipeline"
    environment: str = "development"
    database_url: str = "sqlite:///./local.db"
    model_name: str = Field(
        default="openai:gpt-4o-mini",
        validation_alias=AliasChoices("MODEL_NAME", "LLM_MODEL"),
    )
    confidence_threshold: float = 0.85
    math_tolerance: Decimal = Decimal("0.01")
    api_key: str = ""


@lru_cache
def get_settings() -> Settings:
    """Return cached Settings instance."""
    return Settings()
