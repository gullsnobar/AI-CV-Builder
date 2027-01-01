"""Typed application settings.

Values come from environment variables first, then a local .env file, then the
defaults below. Database and session settings will be added by the phase that
first uses them.
"""

from pathlib import Path
from typing import Literal

from pydantic import Field, SecretStr
from pydantic_settings import BaseSettings, SettingsConfigDict

REPO_ROOT = Path(__file__).resolve().parents[2]


class Settings(BaseSettings):
    """All settings the app reads, with safe defaults for local work."""

    model_config = SettingsConfigDict(
        env_file=REPO_ROOT / ".env",
        env_file_encoding="utf-8",
        extra="ignore",  # .env also lists settings reserved for later phases.
    )

    llm_provider: Literal["fake", "openai_compatible"] = "fake"
    llm_model: str = "fake-model"
    # SecretStr prints as ********** so the key is not leaked by an accidental log.
    llm_api_key: SecretStr = SecretStr("")
    # The address before "/chat/completions". Only a real provider needs it.
    llm_base_url: str = ""

    # Proposed limits for one model request; to be calibrated with a real model.
    llm_timeout_seconds: float = Field(default=60, gt=0, le=600)
    llm_max_output_tokens: int = Field(default=4096, ge=1)
    llm_max_transient_retries: int = Field(default=2, ge=0, le=5)
    llm_max_repairs: int = Field(default=1, ge=0, le=3)

    # Proposed limits from AGENTS.md section 2; to be calibrated on test data.
    max_questions: int = Field(default=12, ge=1)
    max_rewrites: int = Field(default=2, ge=0)
