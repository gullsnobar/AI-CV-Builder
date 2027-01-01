"""Data contracts: the agreed shape of the data that parts of the app exchange.

A contract checks the shape of data. It cannot tell whether the data is true.

This is the first set. AGENTS.md section 3 also plans contracts for interview
decisions, verification, ATS scores, change logs and sessions. Each is added with
the feature that first needs it.
"""

from collections.abc import Iterable
from typing import Annotated, Literal, Self

from pydantic import BaseModel, ConfigDict, Field, field_validator, model_validator

# Reusable field types. Surrounding spaces are removed before the length check,
# so text made only of spaces is rejected.
NonEmptyText = Annotated[str, Field(min_length=1)]
RequirementId = Annotated[str, Field(pattern=r"^R[0-9]{2,}$")]
FactId = Annotated[str, Field(pattern=r"^F[0-9]{2,}$")]
AnswerId = Annotated[str, Field(pattern=r"^A[0-9]{2,}$")]
ClaimId = Annotated[str, Field(pattern=r"^C[0-9]{2,}$")]

Seniority = Literal["junior", "mid", "senior", "not_stated"]
Priority = Literal["must_have", "nice_to_have"]
FactKind = Literal[
    "employer",
    "job_title",
    "date",
    "degree",
    "certification",
    "skill",
    "responsibility",
    "achievement",
]
FactStatus = Literal["unconfirmed", "confirmed", "denied", "contradicted"]
CVSection = Literal["summary", "experience", "education", "skills", "certifications"]


def _require_unique(ids: Iterable[str], label: str) -> None:
    """Raise ValueError if an ID is used more than once."""
    ids = list(ids)
    if len(ids) != len(set(ids)):
        raise ValueError(f"{label} must be unique")


class Contract(BaseModel):
    """Rules shared by every contract in this file."""

    model_config = ConfigDict(
        extra="forbid",  # Reject fields we did not define.
        strict=True,  # Do not convert types, such as "2" to 2.
        frozen=True,  # Fields cannot be reassigned; make a new version instead.
        str_strip_whitespace=True,
        hide_input_in_errors=True,  # Keep CV text out of printed error messages.
    )


# --- The job ---


class JobRequirement(Contract):
    """One thing the job asks for."""

    requirement_id: RequirementId
    name: NonEmptyText
    priority: Priority
    evidence: NonEmptyText = Field(description="Exact quote from the job description")


class JobProfile(Contract):
    """A job description in structured form. It says nothing about a candidate."""

    role: NonEmptyText
    seniority: Seniority
    responsibilities: list[NonEmptyText]
    requirements: list[JobRequirement]

    @field_validator("requirements")
    @classmethod
    def requirement_ids_are_unique(cls, value: list[JobRequirement]) -> list[JobRequirement]:
        """An ID must point to exactly one requirement."""
        _require_unique((item.requirement_id for item in value), "requirement_id values")
        return value


class JobAnalysis(JobProfile):
    """What the JD Analyzer asks the model for: a JobProfile plus two extra answers."""

    is_job_description: bool
    keywords: list[NonEmptyText]


class CheckedJobAnalysis(Contract):
    """The JD Analyzer's result after its quotes and keywords were checked in code.

    `analysis` keeps only items found in the job text. Removed items are listed, so
    nothing disappears without a trace.
    """

    prompt_label: NonEmptyText
    analysis: JobAnalysis
    removed_requirements: list[JobRequirement]
    removed_keywords: list[NonEmptyText]


# --- The candidate ---


class FactSource(Contract):
    """Where the candidate gave us a fact: a CV section or an interview answer."""

    source_type: Literal["cv_section", "interview_answer"]
    section: NonEmptyText | None = None
    answer_id: AnswerId | None = None
    excerpt: NonEmptyText = Field(description="The candidate's exact words")

    @model_validator(mode="after")
    def location_matches_source_type(self) -> Self:
        """A CV fact needs only a section; an interview fact needs only an answer ID."""
        has_section = self.section is not None
        has_answer = self.answer_id is not None
        needs_section = self.source_type == "cv_section"
        if has_section != needs_section or has_answer == needs_section:
            raise ValueError(
                "cv_section needs only section; interview_answer needs only answer_id"
            )
        return self


class CandidateFact(Contract):
    """One fact the candidate supplied, with its source.

    A model may propose a fact, but only the candidate's review may confirm it.
    The code that receives model output must enforce that; this contract cannot.
    """

    fact_id: FactId
    kind: FactKind
    value: NonEmptyText
    source: FactSource
    status: FactStatus = "unconfirmed"


class CandidateProfile(Contract):
    """All known facts about a candidate, in one numbered version."""

    profile_version: int = Field(ge=1)
    facts: list[CandidateFact]
    approved: bool = False

    @field_validator("facts")
    @classmethod
    def fact_ids_are_unique(cls, value: list[CandidateFact]) -> list[CandidateFact]:
        """An ID must point to exactly one fact."""
        _require_unique((fact.fact_id for fact in value), "fact_id values")
        return value

    @model_validator(mode="after")
    def approved_profile_is_settled(self) -> Self:
        """An approved profile cannot contain facts that still need a decision."""
        if self.approved and any(
            fact.status in ("unconfirmed", "contradicted") for fact in self.facts
        ):
            raise ValueError("an approved profile can contain only confirmed or denied facts")
        return self


# --- The CV draft ---


class CVClaim(Contract):
    """One statement in a CV and the IDs of the facts said to support it."""

    claim_id: ClaimId
    section: CVSection
    text: NonEmptyText
    fact_ids: list[FactId] = Field(min_length=1)


class CVDraft(Contract):
    """An unverified draft. Passing this contract does not make a claim true."""

    profile_version: int = Field(ge=1)
    claims: list[CVClaim] = Field(min_length=1)

    @field_validator("claims")
    @classmethod
    def claim_ids_are_unique(cls, value: list[CVClaim]) -> list[CVClaim]:
        """An ID must point to exactly one claim."""
        _require_unique((claim.claim_id for claim in value), "claim_id values")
        return value
