"""JD Analyzer: turn a pasted job description into checked, typed requirements."""

import logging
from typing import get_args

from app.guardrails import InputRejectedError, appears_in, check_job_text
from app.llm.base import LLMClient, LLMOutputError
from app.prompts.loader import load_prompt
from app.schemas import CheckedJobAnalysis, JobAnalysis, Priority, Seniority

logger = logging.getLogger(__name__)


class JDAnalyzer:
    """Ask the model what a job needs, then check its evidence in code.

    Stops after one model operation. Retries and their limits belong to the client.
    """

    def __init__(self, client: LLMClient) -> None:
        """Use `client` for the model request. Tests pass a fake one."""
        self._client = client
        prompt = load_prompt("jd_analyzer", version=4)
        self.prompt_label = prompt.label
        self._instructions = prompt.render(
            seniority_options=", ".join(get_args(Seniority)),
            priority_options=", ".join(get_args(Priority)),
        )

    async def analyze(self, job_text: str) -> CheckedJobAnalysis:
        """Return the requirements whose evidence is really in the job text.

        Raises InputRejectedError if the text cannot be used, or LLMError if the
        model failed. No partial result is returned in either case.
        """
        source = check_job_text(job_text)
        reply = await self._client.generate_structured(
            instructions=self._instructions,
            untrusted_text=source,
            output_type=JobAnalysis,
        )
        if not reply.is_job_description:
            raise InputRejectedError(
                "NOT_A_JOB_DESCRIPTION", "This text does not look like a job description."
            )
        result = self._keep_supported(reply, source)
        logger.info(
            "jd_analyzed prompt=%s requirements=%d removed_requirements=%d removed_keywords=%d",
            result.prompt_label,
            len(result.analysis.requirements),
            len(result.removed_requirements),
            len(result.removed_keywords),
        )
        if result.removed_requirements and not result.analysis.requirements:
            raise LLMOutputError("No requirement had evidence in the job description")
        if not result.analysis.requirements:
            raise InputRejectedError(
                "NO_REQUIREMENTS_FOUND",
                "No clear requirements were found in this job description.",
            )
        return result

    def _keep_supported(self, reply: JobAnalysis, source: str) -> CheckedJobAnalysis:
        """Separate items found in the job text from items the model may have invented."""
        kept, removed = [], []
        for item in reply.requirements:
            (kept if appears_in(item.evidence, source) else removed).append(item)
        kept_words, removed_words = [], []
        for word in reply.keywords:
            (kept_words if appears_in(word, source) else removed_words).append(word)
        # Built from scratch, because model_copy(update=...) would skip validation.
        analysis = JobAnalysis(
            **{**dict(reply), "requirements": kept, "keywords": kept_words}
        )
        return CheckedJobAnalysis(
            prompt_label=self.prompt_label,
            analysis=analysis,
            removed_requirements=removed,
            removed_keywords=removed_words,
        )
