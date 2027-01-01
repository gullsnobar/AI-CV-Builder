"""Choose the model client from settings."""

from app.config import Settings
from app.llm.base import LLMClient
from app.llm.fake import FakeLLMClient
from app.llm.openai_compatible import OpenAICompatibleClient
from app.llm.retrying import RetryingLLMClient, RetryPolicy


def create_llm_client(settings: Settings) -> LLMClient:
    """Return the configured client with bounded retries. This sends no request.

    Raises ValueError if a real provider's settings are incomplete. The fake has no
    scripted replies here, so using it by accident fails loudly.
    """
    if settings.llm_provider == "fake":
        return FakeLLMClient([])
    client = OpenAICompatibleClient(
        base_url=settings.llm_base_url,
        model=settings.llm_model,
        api_key=settings.llm_api_key,
        timeout_seconds=settings.llm_timeout_seconds,
        max_output_tokens=settings.llm_max_output_tokens,
    )
    policy = RetryPolicy(
        max_transient_retries=settings.llm_max_transient_retries,
        max_repairs=settings.llm_max_repairs,
    )
    return RetryingLLMClient(client, policy)
