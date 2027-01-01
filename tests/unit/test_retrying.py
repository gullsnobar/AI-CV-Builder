"""Tests for bounded retries around a model client."""

import asyncio
import logging

import pytest

from app.llm.base import LLMError, LLMOutputError, LLMRequestError, LLMTransientError
from app.llm.fake import FakeLLMClient
from app.llm.retrying import RetryingLLMClient, RetryPolicy
from app.schemas import JobProfile

GOOD = '{"role": "Developer", "seniority": "mid", "responsibilities": [], "requirements": []}'
BAD = '{"role": "PRIVATE-TEXT", "seniority": "expert", "responsibilities": [], "requirements": []}'


def run(replies, policy=RetryPolicy()):
    """Run one operation and return its result or error, the fake, and the waits."""
    fake = FakeLLMClient(replies)
    waits = []

    async def record_wait(seconds):
        """Remember the wait instead of sleeping."""
        waits.append(seconds)

    client = RetryingLLMClient(fake, policy, sleep=record_wait)
    try:
        result = asyncio.run(
            client.generate_structured(
                instructions="ORIGINAL", untrusted_text="JOB TEXT", output_type=JobProfile
            )
        )
    except LLMError as error:
        result = error
    return result, fake.requests, waits


def test_good_first_reply_uses_one_request():
    """Nothing is retried when nothing is wrong."""
    result, requests, waits = run([GOOD])

    assert result.role == "Developer"
    assert (len(requests), waits) == (1, [])


def test_bad_reply_is_repaired_with_safe_feedback():
    """The second request names the problem but not the rejected text."""
    result, requests, waits = run([BAD, GOOD])

    assert result.role == "Developer"
    assert waits == []
    assert requests[1].instructions.startswith("ORIGINAL\n\n")
    assert "- seniority: " in requests[1].instructions
    assert "PRIVATE-TEXT" not in requests[1].instructions
    assert requests[1].untrusted_text == requests[0].untrusted_text == "JOB TEXT"


def test_repair_limit_ends_with_an_error():
    """A model that never follows the schema cannot loop for ever."""
    result, requests, _ = run([BAD] * 10)

    assert isinstance(result, LLMOutputError)
    assert len(requests) == 2


def test_repair_feedback_does_not_pile_up():
    """Each repair starts again from the original instructions."""
    _, requests, _ = run([BAD, BAD, GOOD], RetryPolicy(max_repairs=2))

    assert requests[2].instructions == requests[1].instructions


def test_temporary_failures_wait_longer_each_time():
    """The same request is sent again after about 1 second, then about 2."""
    result, requests, waits = run([LLMTransientError("busy"), LLMTransientError("busy"), GOOD])

    assert result.role == "Developer"
    assert {request.instructions for request in requests} == {"ORIGINAL"}
    assert 1 <= waits[0] <= 1.25
    assert 2 <= waits[1] <= 2.5


def test_temporary_failure_limit_ends_with_an_error():
    """A provider that stays down stops the operation after three requests."""
    result, requests, _ = run([LLMTransientError("busy")] * 10)

    assert isinstance(result, LLMTransientError)
    assert len(requests) == 3


def test_requested_wait_is_respected():
    """A provider's Retry-After is the shortest time we wait."""
    _, _, waits = run([LLMTransientError("busy", retry_after=7), GOOD])

    assert waits == [7]


def test_too_long_requested_wait_stops_at_once():
    """Retrying earlier than asked would fail again, so give up instead."""
    result, requests, waits = run([LLMTransientError("busy", retry_after=600), GOOD])

    assert isinstance(result, LLMTransientError)
    assert (len(requests), waits) == (1, [])


def test_permanent_error_is_not_retried():
    """Repeating a request with a rejected key only wastes time."""
    result, requests, _ = run([LLMRequestError("rejected"), GOOD])

    assert isinstance(result, LLMRequestError)
    assert len(requests) == 1


@pytest.mark.parametrize(
    "order", [[BAD, "busy", BAD, GOOD], ["busy", BAD, "busy", "busy", GOOD]], ids=["repair", "wait"]
)
def test_mixed_failures_share_one_total_limit(order):
    """The two budgets are separate, and neither resets the other."""
    replies = [LLMTransientError("busy") if item == "busy" else item for item in order]
    result, requests, _ = run(replies)

    assert isinstance(result, LLMError)
    assert len(requests) <= 4


def test_retry_logs_contain_no_private_text(caplog):
    """Logs say what happened, not what the text was."""
    with caplog.at_level(logging.DEBUG):
        run([BAD, LLMTransientError("busy"), GOOD])

    assert "kind=repair" in caplog.text and "kind=transient" in caplog.text
    assert "PRIVATE-TEXT" not in caplog.text and "JOB TEXT" not in caplog.text
