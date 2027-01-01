"""A scripted stand-in for a real model: free, offline and repeatable."""

from collections.abc import Iterable
from dataclasses import dataclass

from app.llm.base import LLMError, OutputT
from app.llm.structured import parse_reply


@dataclass(frozen=True)
class FakeRequest:
    """What the fake was asked, kept so that tests can inspect it."""

    instructions: str
    untrusted_text: str


class FakeLLMClient:
    """Return pre-written JSON replies, or raise pre-written errors, in order.

    Replies go through the same schema validation a real model's reply needs, so
    tests can also cover malformed output.
    """

    def __init__(self, replies: Iterable[str | LLMError]) -> None:
        """Store the replies and errors to use, first one first."""
        self._replies = list(replies)
        self.requests: list[FakeRequest] = []

    async def generate_structured(
        self,
        *,
        instructions: str,
        untrusted_text: str,
        output_type: type[OutputT],
    ) -> OutputT:
        """Validate and return the next scripted reply, or raise the next error.

        The prompt is recorded but does not affect the reply, so this client cannot
        show whether a prompt is good.
        """
        self.requests.append(FakeRequest(instructions, untrusted_text))
        if not self._replies:
            raise AssertionError("FakeLLMClient has no scripted replies left")
        reply = self._replies.pop(0)
        if isinstance(reply, LLMError):
            raise reply
        return parse_reply(reply, output_type)
