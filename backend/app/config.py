"""Typed application settings.

Values come from environment variables first, then a local .env file, then the
defaults below. Database and session settings will be added by the phase that
first uses them.
"""

from pathlib import Path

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

    llm_provider: str = "fake"
    llm_model: str = "fake-model"
    # SecretStr prints as ********** so the key is not leaked by an accidental log.
    llm_api_key: SecretStr = SecretStr("")

    # Proposed limits from AGENTS.md section 2; to be calibrated on test data.
    max_questions: int = Field(default=12, ge=1)
    max_rewrites: int = Field(default=2, ge=0)
