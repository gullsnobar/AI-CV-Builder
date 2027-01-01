"""Bounded retries that work with any model client."""

import asyncio
import logging
import random
from collections.abc import Awaitable, Callable
from dataclasses import dataclass

from app.llm.base import LLMClient, LLMOutputError, LLMTransientError, OutputT
from app.prompts.loader import load_prompt

logger = logging.getLogger(__name__)


@dataclass(frozen=True)
class RetryPolicy:
    """How many extra requests are allowed, and how long to wait between them.

    One operation sends at most 1 + max_transient_retries + max_repairs requests.
    """

    max_transient_retries: int = 2
    max_repairs: int = 1
    base_delay_seconds: float = 1.0
    max_delay_seconds: float = 20.0


class RetryingLLMClient:
    """Add retries to another client while keeping the same LLMClient contract.

    - Temporary failure: wait, then send the same request again.
    - Reply that breaks the schema: ask again and list the problems.
    - Any other error: stop at once.

    When a budget runs out, the last error is raised. No partial result is returned.
    """

    def __init__(
        self,
        client: LLMClient,
        policy: RetryPolicy = RetryPolicy(),
        sleep: Callable[[float], Awaitable[None]] = asyncio.sleep,
    ) -> None:
        """Wrap `client`. Tests pass their own `sleep` so they do not really wait."""
        self._client = client
        self._policy = policy
        self._sleep = sleep
        self._repair_prompt = load_prompt("repair_output", version=1)

    async def generate_structured(
        self,
        *,
        instructions: str,
        untrusted_text: str,
        output_type: type[OutputT],
    ) -> OutputT:
        """Return a validated `output_type`, or raise the last LLMError."""
        transient_retries = 0
        repairs = 0
        current_instructions = instructions
        while True:
            try:
                return await self._client.generate_structured(
                    instructions=current_instructions,
                    untrusted_text=untrusted_text,
                    output_type=output_type,
                )
            except LLMTransientError as error:
                if transient_retries >= self._policy.max_transient_retries:
                    raise
                delay = self._delay(transient_retries, error.retry_after)
                if delay is None:
                    raise
                transient_retries += 1
                logger.warning(
                    "llm_retry kind=transient number=%d delay=%.1fs", transient_retries, delay
                )
                await self._sleep(delay)
            except LLMOutputError as error:
                if repairs >= self._policy.max_repairs:
                    raise
                repairs += 1
                logger.warning(
                    "llm_retry kind=repair number=%d problems=%d", repairs, len(error.problems)
                )
                # Start from the original instructions so feedback does not pile up.
                problems = "\n".join(f"- {problem}" for problem in error.problems)
                feedback = self._repair_prompt.render(problems=problems)
                current_instructions = f"{instructions}\n\n{feedback}"

    def _delay(self, retries_so_far: int, retry_after: float | None) -> float | None:
        """Return the seconds to wait, or None if the provider asks for too long."""
        policy = self._policy
        if retry_after is not None and retry_after > policy.max_delay_seconds:
            return None
        # 1s, 2s, 4s... plus up to 25% extra, so many clients do not retry together.
        backoff = policy.base_delay_seconds * 2**retries_so_far * random.uniform(1, 1.25)
        return max(min(backoff, policy.max_delay_seconds), retry_after or 0)
