import asyncio
import traceback

import pytest
from pydantic import BaseModel

from app.llm.base import LLMClient, LLMOutputError
from app.llm.fake import FakeLLMClient


class ExampleOutput(BaseModel):
    role: str
    years: int


def ask(client: LLMClient) -> ExampleOutput:
    return asyncio.run(
        client.generate_structured(
            instructions="Extract the role.",
            untrusted_text="Synthetic job description.",
            output_type=ExampleOutput,
        )
    )


def test_replies_are_typed_and_returned_in_order():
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
    with pytest.raises(LLMOutputError) as caught:
        ask(FakeLLMClient([reply]))

    assert "PRIVATE-TEXT" not in "".join(traceback.format_exception(caught.value))


def test_running_out_of_replies_fails_loudly():
    with pytest.raises(AssertionError, match="no scripted replies"):
        ask(FakeLLMClient([]))
