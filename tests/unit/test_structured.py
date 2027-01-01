"""Tests for turning raw model replies into checked objects."""

import json
import traceback
from typing import get_args

import pytest

from app.llm.base import LLMOutputError
from app.llm.structured import MAX_PROBLEMS, parse_reply
from app.prompts.loader import load_prompt
from app.schemas import JobProfile, Priority, Seniority

VALID_JOB = {
    "role": "Backend Developer",
    "seniority": "not_stated",
    "responsibilities": ["Build REST APIs"],
    "requirements": [
        {
            "requirement_id": "R01",
            "name": "Python",
            "priority": "must_have",
            "evidence": "Python is required",
        }
    ],
}


def rejected(reply: str) -> LLMOutputError:
    """Return the error that `reply` causes."""
    with pytest.raises(LLMOutputError) as caught:
        parse_reply(reply, JobProfile)
    return caught.value


def test_valid_reply_becomes_a_typed_object():
    """A correct reply is returned as a JobProfile."""
    job = parse_reply(json.dumps(VALID_JOB), JobProfile)

    assert isinstance(job, JobProfile)
    assert job.requirements[0].name == "Python"


@pytest.mark.parametrize(
    ("reply", "expected_place"),
    [
        ("", "(whole reply)"),
        ("Here is the JSON you asked for", "(whole reply)"),
        (json.dumps(VALID_JOB)[:-5], "(whole reply)"),
        (f"```json\n{json.dumps(VALID_JOB)}\n```", "(whole reply)"),
        (json.dumps([VALID_JOB]), "(whole reply)"),
        (json.dumps({**VALID_JOB, "seniority": "expert"}), "seniority"),
        (json.dumps({**VALID_JOB, "role": None}), "role"),
        (json.dumps({**VALID_JOB, "requirements": [{}]}), "requirements.0.requirement_id"),
        (json.dumps({**VALID_JOB, "requirements": VALID_JOB["requirements"] * 2}), "requirements"),
    ],
    ids=["empty", "prose", "cut-off", "fenced", "list", "enum", "null", "nested", "duplicate-id"],
)
def test_invalid_reply_reports_where_the_problem_is(reply, expected_place):
    """Each kind of bad reply is rejected with a usable location."""
    error = rejected(reply)

    assert error.problems[0].startswith(f"{expected_place}: ")


@pytest.mark.parametrize(
    "reply",
    [
        "PRIVATE-TEXT",
        json.dumps({**VALID_JOB, "seniority": "PRIVATE-TEXT"}),
        json.dumps({**VALID_JOB, "PRIVATE-TEXT": "x"}),
    ],
    ids=["not-json", "bad-value", "invented-field-name"],
)
def test_error_does_not_repeat_the_reply(reply):
    """Problems are sent back to the model and may be logged, so they must be safe."""
    error = rejected(reply)

    assert error.problems
    assert "PRIVATE-TEXT" not in "".join(traceback.format_exception(error))
    assert "PRIVATE-TEXT" not in "".join(error.problems)


def test_number_of_reported_problems_is_limited():
    """A very bad reply must not create a very long repair request."""
    error = rejected(json.dumps({**VALID_JOB, "requirements": [{}] * 50}))

    assert len(error.problems) == MAX_PROBLEMS


def rendered_jd_prompt() -> str:
    """Return the JD Analyzer instructions with options taken from the schema."""
    return load_prompt("jd_analyzer", version=3).render(
        seniority_options=", ".join(get_args(Seniority)),
        priority_options=", ".join(get_args(Priority)),
    )


def test_jd_prompt_example_matches_the_contract():
    """The example the model copies must itself be a correct JobProfile."""
    example = rendered_jd_prompt().split("# Example")[1]
    job_text, reply = example.split("Output:")
    job = parse_reply(reply, JobProfile)

    assert {item.priority for item in job.requirements} == set(get_args(Priority))
    assert all(item.evidence in job_text for item in job.requirements)


def test_jd_prompt_describes_every_field_in_the_contract():
    """Renaming or adding a schema field without updating the prompt fails here."""
    prompt = rendered_jd_prompt()
    requirement = JobProfile.model_json_schema()["$defs"]["JobRequirement"]

    for field in [*JobProfile.model_fields, *requirement["properties"]]:
        assert f"- {field}: " in prompt
