"""A scripted stand-in for a real model: free, offline and repeatable."""

from collections.abc import Iterable

from pydantic import ValidationError

from app.llm.base import LLMOutputError, OutputT


class FakeLLMClient:
    """Return pre-written JSON replies in order.

    Replies go through the same schema validation a real model's reply needs, so
    tests can also cover malformed output.
    """

    def __init__(self, replies: Iterable[str]) -> None:
        """Store the JSON replies to return, first one first."""
        self._replies = list(replies)

    async def generate_structured(
        self,
        *,
        instructions: str,
        untrusted_text: str,
        output_type: type[OutputT],
    ) -> OutputT:
        """Validate and return the next scripted reply.

        The prompt is ignored, so this client cannot show whether a prompt is good.
        Raises LLMOutputError if the reply does not match `output_type`.
        """
        if not self._replies:
            raise AssertionError("FakeLLMClient has no scripted replies left")
        reply = self._replies.pop(0)
        try:
            return output_type.model_validate_json(reply)
        except ValidationError as error:
            count = error.error_count()
        # Raised outside the except block so the original error is not attached:
        # Pydantic's message quotes the input, which could contain CV text.
        raise LLMOutputError(
            f"Reply did not match {output_type.__name__}: {count} validation error(s)"
        )
