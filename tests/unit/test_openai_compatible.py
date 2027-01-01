"""Tests for the real-model client. A fake transport means no network is used."""

import asyncio
import json
import logging
import traceback

import httpx2
import pytest
from pydantic import SecretStr

from app.config import Settings
from app.llm.base import LLMError, LLMOutputError, LLMRequestError, LLMTransientError
from app.llm.factory import create_llm_client
from app.llm.fake import FakeLLMClient
from app.llm.openai_compatible import OpenAICompatibleClient
from app.llm.retrying import RetryingLLMClient
from app.schemas import JobProfile

KEY = "not-a-real-key"
GOOD = '{"role": "Developer", "seniority": "mid", "responsibilities": [], "requirements": []}'


def chat(content=GOOD, finish_reason="stop", **message):
    """Build a provider response around one answer."""
    return httpx2.Response(
        200,
        json={
            "choices": [
                {"message": {"content": content, **message}, "finish_reason": finish_reason}
            ],
            "usage": {"prompt_tokens": 11, "completion_tokens": 7, "total_tokens": 18},
        },
    )


def make_client(handler, **changes):
    """Create a client whose requests go to `handler` instead of the network."""
    options = {
        "base_url": "https://llm.example/v1/",
        "model": "example-model",
        "api_key": SecretStr(KEY),
        "timeout_seconds": 5,
        "max_output_tokens": 100,
        "transport": httpx2.MockTransport(handler),
    }
    return OpenAICompatibleClient(**{**options, **changes})


def ask(handler, **changes):
    """Send one synthetic request."""
    return asyncio.run(
        make_client(handler, **changes).generate_structured(
            instructions="RULES", untrusted_text="PRIVATE-TEXT", output_type=JobProfile
        )
    )


def test_request_keeps_instructions_and_user_text_apart():
    """Check the address, key, messages, schema and limit that are sent."""
    seen = []

    def handler(request):
        """Save the request and reply correctly."""
        seen.append(request)
        return chat()

    job = ask(handler)
    body = json.loads(seen[0].content)

    assert job.role == "Developer"
    assert str(seen[0].url) == "https://llm.example/v1/chat/completions"
    assert seen[0].headers["authorization"] == f"Bearer {KEY}"
    assert body["messages"] == [
        {"role": "system", "content": "RULES"},
        {"role": "user", "content": "PRIVATE-TEXT"},
    ]
    assert body["response_format"]["json_schema"]["schema"] == JobProfile.model_json_schema()
    assert (body["model"], body["max_completion_tokens"]) == ("example-model", 100)


@pytest.mark.parametrize("content", ["not JSON", "", None, '{"role": "Developer"}'])
def test_reply_that_breaks_the_schema_is_an_output_error(content):
    """These errors can be repaired by asking again."""
    with pytest.raises(LLMOutputError):
        ask(lambda request: chat(content))


@pytest.mark.parametrize(
    "response",
    [
        chat(None, refusal="I cannot help with that"),
        chat(finish_reason="content_filter"),
        chat(finish_reason="length"),
        httpx2.Response(200, text="<html>PRIVATE-TEXT</html>"),
        httpx2.Response(200, json={"choices": []}),
    ],
    ids=["refusal", "filtered", "cut-off", "not-json", "no-choices"],
)
def test_unusable_response_is_a_permanent_error(response):
    """A cut-off answer is rejected even when its JSON happens to be valid."""
    with pytest.raises(LLMRequestError):
        ask(lambda request: response)


@pytest.mark.parametrize("status", [408, 429, 500, 502, 503, 504])
def test_temporary_http_errors(status):
    """These statuses may be retried."""
    with pytest.raises(LLMTransientError, match=str(status)):
        ask(lambda request: httpx2.Response(status))


@pytest.mark.parametrize("status", [301, 400, 401, 402, 403, 404])
def test_permanent_http_errors(status):
    """These statuses need a person to change something."""
    with pytest.raises(LLMRequestError, match=str(status)):
        ask(lambda request: httpx2.Response(status))


@pytest.mark.parametrize("field", ["code", "type"])
def test_used_up_quota_is_permanent(field):
    """This is also HTTP 429, but waiting a few seconds does not add credit."""
    with pytest.raises(LLMRequestError, match="quota"):
        ask(lambda request: httpx2.Response(429, json={"error": {field: "insufficient_quota"}}))


@pytest.mark.parametrize(
    "body", [[], [[]], "text", None, [{"error": {}}], {"error": "text"}, {"error": None}]
)
def test_unknown_error_format_is_still_handled(body):
    """A provider may use another error format. Status 429 alone stays temporary."""
    with pytest.raises(LLMTransientError):
        ask(lambda request: httpx2.Response(429, json=body))


# Gemini returned this exact body on 1 January 2027: a list, with a number as the code.
GEMINI_OVERLOADED = [
    {
        "error": {
            "code": 503,
            "message": "This model is currently experiencing high demand. Spikes in demand "
            "are usually temporary. Please try again later.",
            "status": "UNAVAILABLE",
        }
    }
]


def gemini_429(quota_id=None):
    """Build a Gemini-style 429. Handwritten: we have not received a real one.

    Google documents the 429 code and the status. The `details` layout follows
    Google's general error format, and the quota names are an unverified assumption.
    """
    error = {"code": 429, "message": "PRIVATE-TEXT", "status": "RESOURCE_EXHAUSTED"}
    if quota_id:
        failure = {
            "@type": "type.googleapis.com/google.rpc.QuotaFailure",
            "violations": [{"quotaId": quota_id}],
        }
        error["details"] = [failure]
    return [{"error": error}]


def failure_for(status, body) -> LLMError:
    """Return the error that one provider response causes."""
    with pytest.raises(LLMError) as caught:
        ask(lambda request: httpx2.Response(status, json=body))
    assert "PRIVATE-TEXT" not in str(caught.value)
    return caught.value


@pytest.mark.parametrize(
    "body",
    [
        gemini_429(),
        gemini_429("GenerateRequestsPerMinutePerProjectPerModel-FreeTier"),
        {"error": {"code": "rate_limit_exceeded"}},
        [{"error": {"code": "rate_limit_exceeded"}}],
    ],
    ids=["gemini-plain", "gemini-per-minute", "object", "list"],
)
def test_rate_limit_is_temporary(body):
    """Too many requests in a short time: waiting helps."""
    error = failure_for(429, body)

    assert isinstance(error, LLMTransientError)
    assert "rate limit" in str(error)


@pytest.mark.parametrize(
    ("status", "body"),
    [
        (429, gemini_429("GenerateRequestsPerDayPerProjectPerModel-FreeTier")),
        (429, {"error": {"code": "quota_exceeded"}}),
        (429, [{"error": {"code": "quota_exceeded"}}]),
        (429, [{"error": {"type": "insufficient_quota"}}]),
        (402, [{"error": {"code": 402, "status": "RESOURCE_EXHAUSTED"}}]),
    ],
    ids=["gemini-per-day", "object", "list", "list-type", "no-credit"],
)
def test_exhausted_quota_is_permanent(status, body):
    """The daily limit or credit is used up: waiting a few seconds cannot help."""
    error = failure_for(status, body)

    assert isinstance(error, LLMRequestError)
    assert "quota" in str(error)


def test_overloaded_provider_is_temporary_and_not_called_a_quota_problem():
    """The provider is busy. Our account is fine, so the message must not blame it."""
    error = failure_for(503, GEMINI_OVERLOADED)

    assert isinstance(error, LLMTransientError)
    assert "overloaded" in str(error)
    assert "quota" not in str(error) and "rate limit" not in str(error)


def test_extra_fields_in_a_gemini_reply_are_ignored():
    """A real reply contained `extra_content`, which our adapter does not use."""
    job = ask(lambda request: chat(extra_content={"google": {"thought_signature": "abc"}}))

    assert job.role == "Developer"


@pytest.mark.parametrize(
    ("header", "expected"), [("7", 7.0), ("-1", None), ("nan", None), ("soon", None)]
)
def test_retry_after_is_read_only_when_it_is_whole_seconds(header, expected):
    """Anything else falls back to our own waiting time."""
    with pytest.raises(LLMTransientError) as caught:
        ask(lambda request: httpx2.Response(503, headers={"Retry-After": header}))

    assert caught.value.retry_after == expected


def test_connection_failure_is_temporary():
    """A network problem may disappear by itself."""

    def handler(request):
        """Fail to connect."""
        raise httpx2.ConnectError("PRIVATE-TEXT", request=request)

    with pytest.raises(LLMTransientError):
        ask(handler)


def test_slow_provider_is_stopped():
    """The time limit covers the whole request."""

    async def handler(request):
        """Take far too long."""
        await asyncio.sleep(30)

    with pytest.raises(LLMTransientError, match="too long"):
        ask(handler, timeout_seconds=0.05)


def fail_to_connect(request):
    """Raise an error that contains private text."""
    raise httpx2.ConnectError("PRIVATE-TEXT", request=request)


@pytest.mark.parametrize(
    "handler",
    [
        lambda request: chat(),
        lambda request: chat("PRIVATE-TEXT"),
        lambda request: httpx2.Response(400, text=f"PRIVATE-TEXT {KEY}"),
        fail_to_connect,
    ],
    ids=["success", "bad-reply", "http-error", "no-connection"],
)
def test_logs_and_errors_contain_no_private_text_or_key(handler, caplog):
    """Check our messages at the most detailed log level."""
    shown = ""
    with caplog.at_level(logging.DEBUG):
        try:
            ask(handler)
        except LLMError as error:
            assert error.__context__ is None
            shown = "".join(traceback.format_exception(error))

    assert "PRIVATE-TEXT" not in caplog.text + shown
    assert KEY not in caplog.text + shown


def test_token_usage_is_logged(caplog):
    """Cost can be measured only if token counts are recorded."""
    with caplog.at_level(logging.INFO):
        ask(lambda request: chat())

    assert "prompt_tokens=11 completion_tokens=7" in caplog.text


@pytest.mark.parametrize(
    "changes",
    [
        {"base_url": ""},
        {"base_url": "llm.example/v1"},
        {"base_url": "http://llm.example/v1"},
        {"model": ""},
        {"api_key": SecretStr("")},
        {"api_key": SecretStr("PRIVATE\nKEY")},
    ],
    ids=["no-address", "no-scheme", "unencrypted", "no-model", "no-key", "broken-key"],
)
def test_unsafe_or_incomplete_settings_are_rejected(changes):
    """The mistake is found before a request could send the key anywhere."""
    with pytest.raises(ValueError, match="LLM_") as caught:
        make_client(lambda request: chat(), **changes)

    assert "PRIVATE" not in str(caught.value)


def test_local_model_needs_no_key():
    """A model on this computer may use http, and no key header is sent."""
    seen = []

    def handler(request):
        """Save the request and reply correctly."""
        seen.append(request)
        return chat()

    ask(handler, base_url="http://localhost:11434/v1", api_key=SecretStr(""))

    assert "authorization" not in seen[0].headers


def settings(**values) -> Settings:
    """Create settings without reading the developer's .env file."""
    return Settings(_env_file=None, **values)


def test_factory_builds_the_configured_client():
    """The fake is the default; a real provider always gets bounded retries."""
    real = settings(
        llm_provider="openai_compatible",
        llm_base_url="https://llm.example/v1",
        llm_model="example-model",
        llm_api_key=KEY,
    )

    assert isinstance(create_llm_client(settings(llm_provider="fake")), FakeLLMClient)
    assert isinstance(create_llm_client(real), RetryingLLMClient)


def test_factory_rejects_a_real_provider_without_a_key():
    """Choosing a real provider but forgetting the key stops early."""
    with pytest.raises(ValueError, match="LLM_API_KEY"):
        create_llm_client(
            settings(
                llm_provider="openai_compatible",
                llm_base_url="https://llm.example/v1",
                llm_model="example-model",
                llm_api_key="",
            )
        )
