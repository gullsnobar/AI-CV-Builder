"""The contract every model client must follow, real or fake."""

from typing import Protocol, TypeVar

from pydantic import BaseModel

OutputT = TypeVar("OutputT", bound=BaseModel)


class LLMOutputError(Exception):
    """The model replied, but the reply did not match the requested schema."""


class LLMClient(Protocol):
    """What the rest of the app may ask a model client to do."""

    async def generate_structured(
        self,
        *,
        instructions: str,
        untrusted_text: str,
        output_type: type[OutputT],
    ) -> OutputT:
        """Return a validated `output_type`, or raise LLMOutputError.

        `instructions` are written by us. `untrusted_text` is CV, job description or
        interview text. They are separate so that user text is never mistaken for
        our own instructions.
        """
        ...
