"""Send ONE real request with the model configured in .env, and report what happened.

Run from the project folder:
    .venv/Scripts/python.exe scripts/llm_smoke_test.py

Warning: each run sends a request and may cost money on a paid account. Only the
synthetic job description below is sent. The key is never printed. Retries are off
because the adapter is used directly, without RetryingLLMClient.
"""

import asyncio
import json
import sys
import time
from datetime import UTC, datetime
from pathlib import Path
from typing import get_args

import httpx2

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "backend"))

from app.config import Settings
from app.llm.base import LLMError, LLMOutputError
from app.llm.openai_compatible import OpenAICompatibleClient
from app.prompts.loader import load_prompt
from app.schemas import JobProfile, Priority, Seniority

JOB_TEXT = "Data Assistant at Example Library. You must know SQL. Excel is a plus."
EXPECTED = {"sql": "must_have", "excel": "nice_to_have"}


class OneRequestTransport(httpx2.AsyncHTTPTransport):
    """Allow a single request and keep the response so we can report on it."""

    response: httpx2.Response | None = None
    sent = 0
    last_step = "nothing started"

    async def _trace(self, event: str, info: dict) -> None:
        """Remember the latest network step. `info` is ignored: it holds the key."""
        # Skip clean-up after a failure, which would hide where the wait happened.
        if "close" not in event and not event.endswith(".failed"):
            self.last_step = event

    async def handle_async_request(self, request: httpx2.Request) -> httpx2.Response:
        """Send the first request and block any other."""
        if self.sent:
            raise RuntimeError("The smoke test may send only one request")
        self.sent += 1
        request.extensions = {**request.extensions, "trace": self._trace}
        response = await super().handle_async_request(request)
        await response.aread()
        self.response = response
        return response


async def main() -> int:
    """Run the test, print the report, and return 0 only if every check passes."""
    settings = Settings()
    if settings.llm_provider != "openai_compatible":
        print("LLM_PROVIDER is not a real provider. Nothing was sent.")
        return 1
    transport = OneRequestTransport()
    client = OpenAICompatibleClient(
        base_url=settings.llm_base_url,
        model=settings.llm_model,
        api_key=settings.llm_api_key,
        timeout_seconds=settings.llm_timeout_seconds,
        max_output_tokens=settings.llm_max_output_tokens,
        transport=transport,
    )
    prompt = load_prompt("jd_analyzer", version=3)
    instructions = prompt.render(
        seniority_options=", ".join(get_args(Seniority)),
        priority_options=", ".join(get_args(Priority)),
    )

    job, failure = None, None
    started_at = datetime.now(UTC).isoformat(timespec="seconds")
    started = time.perf_counter()
    try:
        job = await client.generate_structured(
            instructions=instructions, untrusted_text=JOB_TEXT, output_type=JobProfile
        )
    except LLMError as error:
        failure = error
    seconds = time.perf_counter() - started

    print("Started (UTC):", started_at)
    print("Endpoint:", settings.llm_base_url.rstrip("/") + "/chat/completions")
    print("Model requested:", settings.llm_model)
    print("Prompt:", prompt.label, "| Schema: JobProfile")
    print(f"Requests sent: {transport.sent} | Latency: {seconds:.2f} s")
    if transport.response is not None:
        print("HTTP status:", transport.response.status_code)
        print_response_details(transport.response, settings.llm_api_key.get_secret_value())

    else:
        # "receive_response_headers.started" means the request was sent and the
        # provider had not begun to answer.
        print("No response. Last network step:", transport.last_step)

    if job is None:
        print(f"Result: FAILED - {type(failure).__name__}: {failure}")
        if isinstance(failure, LLMOutputError):
            print("Problems:", *failure.problems, sep="\n  ")
        return 1

    print("Pydantic validation: passed")
    print(job.model_dump_json(indent=2))
    found = {item.name.lower(): item.priority for item in job.requirements}
    checks = {
        "exactly the two expected skills and priorities": found == EXPECTED,
        "every quote is in the job description": all(
            item.evidence in JOB_TEXT for item in job.requirements
        ),
    }
    for name, passed in checks.items():
        print(f"{'passed' if passed else 'FAILED'}: {name}")
    return 0 if all(checks.values()) else 1


def print_response_details(response: httpx2.Response, key: str) -> None:
    """Print metadata from a success, or the provider's message from an error."""
    if not response.is_success:
        # Safe to show here only because the input is synthetic.
        text = response.text[:600]
        print("Provider message:", text.replace(key, "[KEY]") if key else text)
        return
    try:
        data = response.json()
        print("Model that answered:", data.get("model"))
        print("Finish reason:", data["choices"][0].get("finish_reason"))
        print("Usage:", json.dumps(data.get("usage")))
    except (ValueError, LookupError, TypeError, AttributeError):
        print("The response had an unexpected format")


if __name__ == "__main__":
    raise SystemExit(asyncio.run(main()))
