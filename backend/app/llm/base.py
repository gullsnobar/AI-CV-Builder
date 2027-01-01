"""The contract every model client must follow, real or fake."""

from typing import Protocol, TypeVar

from pydantic import BaseModel

OutputT = TypeVar("OutputT", bound=BaseModel)


class LLMError(Exception):
    """Any failed model request. Callers catch this and must not publish anything."""


class LLMOutputError(LLMError):
    """The model replied, but the reply did not match the requested schema.

    `problems` describes each mistake without repeating the model's text.
    """

    def __init__(self, message: str, problems: tuple[str, ...] = ()) -> None:
        """Store the message and the safe list of problems."""
        super().__init__(message)
        self.problems = problems


class LLMTransientError(LLMError):
    """A temporary failure, such as a timeout. The same request may work later."""

    def __init__(self, message: str, retry_after: float | None = None) -> None:
        """Store the message and the wait in seconds, if the provider gave one."""
        super().__init__(message)
        self.retry_after = retry_after


class LLMRequestError(LLMError):
    """A failure that repeating the request will not fix, such as a rejected key."""


class LLMClient(Protocol):
    """What the rest of the app may ask a model client to do."""

    async def generate_structured(
        self,
        *,
        instructions: str,
        untrusted_text: str,
        output_type: type[OutputT],
    ) -> OutputT:
        """Return a validated `output_type`, or raise an LLMError.

        `instructions` are written by us. `untrusted_text` is CV, job description or
        interview text. They are separate so that user text is never mistaken for
        our own instructions.
        """
        ...
