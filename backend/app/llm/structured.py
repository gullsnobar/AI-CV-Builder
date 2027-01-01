"""Turn a model's raw reply into a checked object."""

from pydantic import ValidationError

from app.llm.base import LLMOutputError, OutputT

MAX_PROBLEMS = 10


def _safe_problems(error: ValidationError) -> tuple[str, ...]:
    """Describe each problem without repeating text from the reply."""
    problems = []
    for item in error.errors(include_input=False, include_url=False, include_context=False):
        place = list(item["loc"])
        if item["type"] == "extra_forbidden":
            # The model invented this name, so it is untrusted text too.
            place[-1] = "(unknown field)"
        where = ".".join(str(step) for step in place) or "(whole reply)"
        problems.append(f"{where}: {item['msg']}")
    return tuple(problems[:MAX_PROBLEMS])


def parse_reply(reply: str, output_type: type[OutputT]) -> OutputT:
    """Return the reply as a validated `output_type`, or raise LLMOutputError.

    Nothing is repaired or guessed here. Text around the JSON is also an error.
    """
    try:
        return output_type.model_validate_json(reply)
    except ValidationError as error:
        count = error.error_count()
        problems = _safe_problems(error)
    # Raised outside the except block so the original error is not attached:
    # Pydantic's message can quote the input, which could contain CV text.
    raise LLMOutputError(
        f"Reply did not match {output_type.__name__}: {count} validation error(s)", problems
    )
