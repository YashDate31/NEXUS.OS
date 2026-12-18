"""Centralized application settings loaded from environment variables."""

from functools import lru_cache
from typing import Literal

from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Runtime configuration for NEXUS.OS API and Worker."""

    model_config = SettingsConfigDict(
        env_file=("../../.env", ".env"),
        env_file_encoding="utf-8",
        extra="ignore",
    )

    app_name: str = "NEXUS.OS"
    app_env: Literal["development", "test", "production"] = "development"
    app_debug: bool = True
    api_v1_prefix: str = "/api/v1"
    cors_origins: list[str] = Field(
        default_factory=lambda: ["http://localhost:5173", "http://localhost:3000"]
    )

    # Security
    jwt_secret_key: str = "dev-only-change-me-in-production-use-long-random-secret"
    jwt_algorithm: str = "HS256"
    access_token_expire_minutes: int = 15
    refresh_token_expire_days: int = 7
    nexus_encryption_key: str = "dev-only-fernet-key-change-in-production-000000="

    # Database & Redis
    database_url: str = "postgresql+asyncpg://nexus:nexus_dev_password@localhost:5432/nexus_os"
    redis_url: str = "redis://localhost:6379/0"

    # Storage
    storage_backend: str = "local"
    storage_local_path: str = "./storage/vault"
    max_upload_mb: int = 25

    # AI Engine
    ai_default_provider: str = "mock"
    ai_default_model: str = "nexus-mock-v1"
    ai_embedding_provider: str = "mock"
    ai_embedding_model: str = "mock-embed-1536"
    ai_embedding_dim: int = 1536
    openai_api_key: str = ""
    openai_base_url: str = "https://api.openai.com/v1"
    anthropic_api_key: str = ""
    gemini_api_key: str = ""
    ollama_base_url: str = "http://localhost:11434"


@lru_cache(maxsize=1)
def get_settings() -> Settings:
    """Return cached application settings instance."""
    return Settings()
