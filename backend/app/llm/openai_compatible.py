"""Client for providers that accept OpenAI-style chat completion requests.

Gemini, OpenAI and Ollama document this format, so the provider is chosen with
settings. Each call sends one request. Retries live in `retrying.py`.
"""

import asyncio
import json
import logging
import time
from urllib.parse import urlsplit

import httpx2
from pydantic import BaseModel, Field, SecretStr, ValidationError

from app.llm.base import LLMRequestError, LLMTransientError, OutputT
from app.llm.structured import parse_reply

logger = logging.getLogger(__name__)

LOCAL_HOSTS = {"localhost", "127.0.0.1", "::1"}
# These arrive as HTTP 429, but waiting a few seconds will not help.
QUOTA_CODES = {
    "insufficient_quota",
    "quota_exceeded",
    "credit_balance_exhausted",
    "organization_spend_limit_exceeded",
    "project_spend_limit_exceeded",
    "api_key_spend_limit_exceeded",
    "organization_usage_limit_exceeded",
}


class _Message(BaseModel):
    """The model's answer inside a provider response."""

    content: str | None = None
    refusal: str | None = None


class _Choice(BaseModel):
    """One generated answer and the reason it ended."""

    message: _Message
    finish_reason: str | None = None


class _Usage(BaseModel):
    """Token counts reported by the provider."""

    prompt_tokens: int | None = None
    completion_tokens: int | None = None


class _ChatResponse(BaseModel):
    """The parts of a provider response that we use. Other fields are ignored."""

    choices: list[_Choice] = Field(min_length=1)
    usage: _Usage | None = None


class OpenAICompatibleClient:
    """Send one structured request to a real model."""

    def __init__(
        self,
        *,
        base_url: str,
        model: str,
        api_key: SecretStr,
        timeout_seconds: float,
        max_output_tokens: int,
        transport: httpx2.AsyncBaseTransport | None = None,
    ) -> None:
        """Check the settings. Tests pass a `transport` that never uses the network."""
        address = urlsplit(base_url)
        is_local = address.hostname in LOCAL_HOSTS
        if not address.hostname or address.scheme not in ("http", "https"):
            raise ValueError("LLM_BASE_URL must be a full web address")
        if address.scheme == "http" and not is_local:
            raise ValueError("LLM_BASE_URL must use https, except on this computer")
        if not model:
            raise ValueError("LLM_MODEL is required")
        key = api_key.get_secret_value()
        if not key and not is_local:
            raise ValueError("LLM_API_KEY is required for this provider")
        if not (key.isascii() and key.isprintable()):
            raise ValueError("LLM_API_KEY contains characters that are not allowed")
        self._url = base_url.rstrip("/") + "/chat/completions"
        self._model = model
        self._api_key = api_key
        self._timeout = timeout_seconds
        self._max_output_tokens = max_output_tokens
        self._transport = transport

    async def generate_structured(
        self,
        *,
        instructions: str,
        untrusted_text: str,
        output_type: type[OutputT],
    ) -> OutputT:
        """Send one request and return the validated reply, or raise an LLMError."""
        body = {
            "model": self._model,
            "messages": [
                {"role": "system", "content": instructions},
                {"role": "user", "content": untrusted_text},
            ],
            # Providers may ignore parts of the schema, so the reply is still checked.
            "response_format": {
                "type": "json_schema",
                "json_schema": {
                    "name": output_type.__name__,
                    "schema": output_type.model_json_schema(),
                },
            },
            "max_completion_tokens": self._max_output_tokens,
        }
        started = time.perf_counter()
        response = await self._post(body)
        self._raise_for_status(response)
        chat = self._read_response(response)
        usage = chat.usage or _Usage()
        # Only metadata is logged: never the prompt, the reply or the key.
        logger.info(
            "llm_call model=%s output=%s seconds=%.2f prompt_tokens=%s completion_tokens=%s",
            self._model,
            output_type.__name__,
            time.perf_counter() - started,
            usage.prompt_tokens,
            usage.completion_tokens,
        )
        return parse_reply(self._read_text(chat.choices[0]), output_type)

    async def _post(self, body: dict) -> httpx2.Response:
        """Send the request with one time limit for the whole exchange."""
        key = self._api_key.get_secret_value()
        headers = {"Authorization": f"Bearer {key}"} if key else {}
        try:
            async with (
                asyncio.timeout(self._timeout),
                httpx2.AsyncClient(transport=self._transport, timeout=self._timeout) as http,
            ):
                return await http.post(self._url, json=body, headers=headers)
        except (TimeoutError, httpx2.TimeoutException):
            message = "The model provider took too long to reply"
        except httpx2.RequestError:
            message = "Could not reach the model provider"
        # Raised outside the except block so the original error, which holds the
        # full request, is not attached.
        raise LLMTransientError(message)

    @staticmethod
    def _raise_for_status(response: httpx2.Response) -> None:
        """Turn an HTTP error into a temporary or permanent LLMError."""
        status = response.status_code
        if response.is_success:
            return
        # The provider's own message is left out because it could repeat our input.
        message = f"The model provider returned HTTP {status}"
        if _quota_is_used_up(response):
            raise LLMRequestError(f"{message} (quota used up)")
        if status in (408, 429) or status >= 500:
            reason = {429: " (rate limit)", 503: " (overloaded or unavailable)"}.get(status, "")
            wait = response.headers.get("retry-after", "")
            raise LLMTransientError(message + reason, float(wait) if wait.isdecimal() else None)
        raise LLMRequestError(message)

    @staticmethod
    def _read_response(response: httpx2.Response) -> _ChatResponse:
        """Check the provider's outer response before reading the answer inside it."""
        try:
            return _ChatResponse.model_validate_json(response.content)
        except ValidationError:
            pass
        raise LLMRequestError("The model provider's response had an unexpected format")

    @staticmethod
    def _read_text(choice: _Choice) -> str:
        """Return the answer, or raise if the model refused or was cut off."""
        if choice.message.refusal or choice.finish_reason == "content_filter":
            raise LLMRequestError("The model declined to answer")
        if choice.finish_reason == "length":
            raise LLMRequestError("The reply was cut off; consider LLM_MAX_OUTPUT_TOKENS")
        return choice.message.content or ""


def _read_error(response: httpx2.Response) -> dict:
    """Return the provider's error object, or an empty one for an unknown format.

    OpenAI documents {"error": {...}}. Gemini has sent the same object in a list.
    """
    try:
        data = response.json()
    except ValueError:
        return {}
    if isinstance(data, list) and data:
        data = data[0]
    error = data.get("error") if isinstance(data, dict) else None
    return error if isinstance(error, dict) else {}


def _quota_is_used_up(response: httpx2.Response) -> bool:
    """Tell a used-up quota or credit from a short rate limit."""
    if response.status_code == 402:
        return True
    if response.status_code != 429:
        return False
    error = _read_error(response)
    if {str(error.get("code")), str(error.get("type"))} & QUOTA_CODES:
        return True
    # Gemini uses one status for per-minute and daily limits. Quota names containing
    # "PerDay" are an assumption: Google's pages do not list them, and we have not
    # seen a real one. Without the name, the error counts as a short rate limit.
    return "PerDay" in json.dumps(error.get("details"))
