"""Tests for typed settings."""

import pytest
from pydantic import ValidationError

from app.config import REPO_ROOT, Settings


@pytest.fixture(autouse=True)
def clean_environment(monkeypatch):
    """Keep the developer's own environment variables out of these tests."""
    for name in Settings.model_fields:
        monkeypatch.delenv(name.upper(), raising=False)


def test_defaults_need_no_env_file_or_api_key():
    """A new developer can start without any configuration."""
    settings = Settings(_env_file=None)

    assert settings.llm_provider == "fake"
    assert settings.llm_api_key.get_secret_value() == ""
    assert (settings.max_questions, settings.max_rewrites) == (12, 2)


def test_example_env_file_loads_and_has_no_api_key():
    """The committed example is valid and contains no key."""
    settings = Settings(_env_file=REPO_ROOT / ".env.example")

    assert settings.llm_provider == "fake"
    assert settings.llm_api_key.get_secret_value() == ""


def test_api_key_is_hidden_when_settings_are_printed(monkeypatch):
    """Printing settings must not reveal the key."""
    monkeypatch.setenv("LLM_API_KEY", "not-a-real-key")
    settings = Settings(_env_file=None)

    assert settings.llm_api_key.get_secret_value() == "not-a-real-key"
    assert "not-a-real-key" not in repr(settings)


def test_negative_rewrite_limit_is_rejected(monkeypatch):
    """An impossible limit stops the app at startup."""
    monkeypatch.setenv("MAX_REWRITES", "-1")

    with pytest.raises(ValidationError):
        Settings(_env_file=None)


def test_unknown_provider_is_rejected(monkeypatch):
    """A misspelled provider stops the app instead of choosing another one."""
    monkeypatch.setenv("LLM_PROVIDER", "opneai")

    with pytest.raises(ValidationError):
        Settings(_env_file=None)
