"""Tests for the scripted model client."""

import asyncio
import traceback

import pytest
from pydantic import BaseModel

from app.llm.base import LLMClient, LLMOutputError
from app.llm.fake import FakeLLMClient


class ExampleOutput(BaseModel):
    """A small schema used only by these tests."""
    role: str
    years: int


def ask(client: LLMClient) -> ExampleOutput:
    """Send one synthetic request and return the typed reply."""
    return asyncio.run(
        client.generate_structured(
            instructions="Extract the role.",
            untrusted_text="Synthetic job description.",
            output_type=ExampleOutput,
        )
    )


def test_replies_are_typed_and_returned_in_order():
    """Valid replies become typed objects, first one first."""
    client = FakeLLMClient(
        ['{"role": "Developer", "years": 2}', '{"role": "Analyst", "years": 3}']
    )

    assert ask(client) == ExampleOutput(role="Developer", years=2)
    assert ask(client) == ExampleOutput(role="Analyst", years=3)


@pytest.mark.parametrize(
    "reply",
    ["PRIVATE-TEXT is not JSON", '{"role": "Developer", "years": "PRIVATE-TEXT"}'],
)
def test_bad_reply_raises_without_leaking_its_content(reply):
    """The error must not repeat text that could come from a CV."""
    with pytest.raises(LLMOutputError) as caught:
        ask(FakeLLMClient([reply]))

    assert "PRIVATE-TEXT" not in "".join(traceback.format_exception(caught.value))


def test_running_out_of_replies_fails_loudly():
    """An unexpected extra call is a test bug and must not pass quietly."""
    with pytest.raises(AssertionError, match="no scripted replies"):
        ask(FakeLLMClient([]))
