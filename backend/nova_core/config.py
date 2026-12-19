"""Centralized configuration for Nova backend."""

from __future__ import annotations

from pathlib import Path
from typing import Literal

from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Application settings loaded from environment variables or .env file."""

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )

    # Server
    nova_env: Literal["development", "production"] = "development"
    nova_host: str = "127.0.0.1"
    nova_port: int = 8765
    cors_origins: list[str] = Field(
        default_factory=lambda: [
            "http://localhost:1420",
            "http://localhost:5173",
            "tauri://localhost",
        ]
    )

    # LLM
    nova_llm_provider: Literal["openai", "gemini", "ollama"] = "openai"
    nova_llm_model: str = "gpt-4o-mini"
    openai_api_key: str = ""
    gemini_api_key: str = ""
    ollama_base_url: str = "http://localhost:11434/v1"

    # Security & Remote Access
    nova_remote_token: str = "dev-local-token"
    nova_require_confirmation: bool = False

    # Storage
    data_dir: Path = Field(default_factory=lambda: Path.home() / ".nova")

    @property
    def db_path(self) -> Path:
        self.data_dir.mkdir(parents=True, exist_ok=True)
        return self.data_dir / "nova.db"


settings = Settings()
