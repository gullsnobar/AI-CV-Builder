"""Tests for the data contracts, using synthetic data only."""

import asyncio
import json
from copy import deepcopy

import pytest
from pydantic import ValidationError

from app.llm.base import LLMOutputError
from app.llm.fake import FakeLLMClient
from app.schemas import CandidateProfile, CVDraft, JobProfile

JOB = {
    "role": "Junior Backend Developer",
    "seniority": "junior",
    "responsibilities": ["Build REST APIs"],
    "requirements": [
        {
            "requirement_id": "R01",
            "name": "Python",
            "priority": "must_have",
            "evidence": "REST APIs with Python",
        },
        {
            "requirement_id": "R02",
            "name": "JavaScript",
            "priority": "nice_to_have",
            "evidence": "JavaScript is a plus",
        },
    ],
}
PROFILE = {
    "profile_version": 1,
    "facts": [
        {
            "fact_id": "F01",
            "kind": "skill",
            "value": "Python",
            "source": {
                "source_type": "cv_section",
                "section": "Skills",
                "excerpt": "Python, SQL",
            },
            "status": "confirmed",
        },
        {
            "fact_id": "F02",
            "kind": "responsibility",
            "value": "Built REST APIs with FastAPI",
            "source": {
                "source_type": "interview_answer",
                "answer_id": "A01",
                "excerpt": "I built REST APIs with FastAPI",
            },
            "status": "confirmed",
        },
    ],
    "approved": True,
}
DRAFT = {
    "profile_version": 1,
    "claims": [
        {
            "claim_id": "C01",
            "section": "experience",
            "text": "Built REST APIs with FastAPI",
            "fact_ids": ["F02"],
        }
    ],
}
VALID = [(JobProfile, JOB), (CandidateProfile, PROFILE), (CVDraft, DRAFT)]


def changed(data: dict, path: tuple, value: object) -> dict:
    """Return a copy of the data with one nested value replaced or added."""
    copy = deepcopy(data)
    target = copy
    for step in path[:-1]:
        target = target[step]
    target[path[-1]] = value
    return copy


@pytest.mark.parametrize(("model", "data"), VALID)
def test_valid_data_survives_a_round_trip(model, data):
    """Saving to JSON or a dictionary and loading again loses nothing."""
    original = model.model_validate_json(json.dumps(data))

    assert model.model_validate_json(original.model_dump_json()) == original
    assert model.model_validate(original.model_dump()) == original


@pytest.mark.parametrize(
    ("model", "data", "path", "value", "error_type"),
    [
        # Shared rules
        (JobProfile, JOB, ("comment",), "Nice job", "extra_forbidden"),
        (JobProfile, JOB, ("role",), "   ", "string_too_short"),
        (CandidateProfile, PROFILE, ("profile_version",), "1", "int_type"),
        # Job
        (JobProfile, JOB, ("seniority",), "wizard", "literal_error"),
        (JobProfile, JOB, ("requirements", 0, "requirement_id"), "1", "string_pattern_mismatch"),
        (JobProfile, JOB, ("requirements", 1, "requirement_id"), "R01", "value_error"),
        # Candidate
        (CandidateProfile, PROFILE, ("profile_version",), 0, "greater_than_equal"),
        (CandidateProfile, PROFILE, ("facts", 1, "fact_id"), "F01", "value_error"),
        (CandidateProfile, PROFILE, ("facts", 0, "status"), "unconfirmed", "value_error"),
        (CandidateProfile, PROFILE, ("facts", 0, "status"), "contradicted", "value_error"),
        (CandidateProfile, PROFILE, ("facts", 0, "source", "section"), None, "value_error"),
        (CandidateProfile, PROFILE, ("facts", 0, "source", "answer_id"), "A01", "value_error"),
        (CandidateProfile, PROFILE, ("facts", 1, "source", "answer_id"), None, "value_error"),
        (CandidateProfile, PROFILE, ("facts", 1, "source", "section"), "Skills", "value_error"),
        # Draft
        (CVDraft, DRAFT, ("claims",), [], "too_short"),
        (CVDraft, DRAFT, ("claims", 0, "fact_ids"), [], "too_short"),
        (CVDraft, DRAFT, ("claims",), DRAFT["claims"] * 2, "value_error"),
    ],
)
def test_invalid_data_is_rejected_for_the_right_reason(model, data, path, value, error_type):
    """Changing one value in valid data gives exactly the expected error."""
    with pytest.raises(ValidationError) as caught:
        model.model_validate_json(json.dumps(changed(data, path, value)))

    assert [error["type"] for error in caught.value.errors()] == [error_type]


def test_missing_required_field_is_rejected():
    """A forgotten field is an error, not a guess."""
    without_role = {key: value for key, value in JOB.items() if key != "role"}

    with pytest.raises(ValidationError) as caught:
        JobProfile.model_validate(without_role)

    assert (caught.value.errors()[0]["type"], caught.value.errors()[0]["loc"]) == (
        "missing",
        ("role",),
    )


def test_new_facts_start_unconfirmed_and_profiles_start_unapproved():
    """Nothing counts as confirmed just because a value was left out."""
    fact = {key: value for key, value in PROFILE["facts"][0].items() if key != "status"}
    profile = CandidateProfile.model_validate({"profile_version": 1, "facts": [fact]})

    assert (profile.facts[0].status, profile.approved) == ("unconfirmed", False)


def test_denied_fact_is_allowed_in_an_approved_profile():
    """'I do not have this' is a settled answer worth keeping."""
    data = changed(PROFILE, ("facts", 0, "status"), "denied")

    assert CandidateProfile.model_validate(data).facts[0].status == "denied"


def test_fields_cannot_be_reassigned():
    """Changes must go through a new, validated version."""
    profile = CandidateProfile.model_validate(PROFILE)

    with pytest.raises(ValidationError, match="frozen"):
        profile.approved = False


def test_printed_error_hides_the_rejected_text():
    """CV text must not reach logs through an error message."""
    with pytest.raises(ValidationError) as caught:
        JobProfile.model_validate(changed(JOB, ("seniority",), "PRIVATE-TEXT"))

    assert "PRIVATE-TEXT" not in str(caught.value)


def test_contract_cannot_detect_a_false_claim():
    """An invented number passes, which is why a Fact-Checker is still needed."""
    invented = changed(DRAFT, ("claims", 0, "text"), "Cut response time by 40%")

    assert CVDraft.model_validate(invented).claims[0].fact_ids == ["F02"]


def test_contracts_work_with_the_model_client():
    """The client returns a typed contract, or our own error for a bad reply."""

    def ask(reply: dict) -> JobProfile:
        """Send one synthetic request with a scripted reply."""
        return asyncio.run(
            FakeLLMClient([json.dumps(reply)]).generate_structured(
                instructions="Extract the job.",
                untrusted_text="Synthetic job description.",
                output_type=JobProfile,
            )
        )

    assert ask(JOB).requirements[0].name == "Python"
    with pytest.raises(LLMOutputError):
        ask(changed(JOB, ("seniority",), "wizard"))
