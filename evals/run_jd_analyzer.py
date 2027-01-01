"""Run the JD Analyzer on synthetic cases with the real model set in .env.

Without --send this only prints the plan. With --send it sends at most ONE request
per case, without retries, and stops at the first provider failure:

    .venv/Scripts/python.exe evals/run_jd_analyzer.py --model gemini-3.5-flash-lite
    .venv/Scripts/python.exe evals/run_jd_analyzer.py --model gemini-3.5-flash-lite --send

Sending may cost money on a paid account. The key is never printed or saved.
"""

import argparse
import asyncio
import json
import sys
import time
from datetime import UTC, datetime
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT / "backend"), str(ROOT / "scripts")]

from llm_smoke_test import OneRequestTransport

from app.agents.jd_analyzer import JDAnalyzer
from app.config import Settings
from app.guardrails import InputRejectedError, appears_in
from app.llm.base import LLMError, LLMOutputError
from app.llm.fake import FakeLLMClient
from app.llm.openai_compatible import OpenAICompatibleClient
from app.schemas import CheckedJobAnalysis


def grade(case: dict, result: CheckedJobAnalysis) -> dict[str, bool]:
    """Compare one result with the answers written before the run."""
    job = result.analysis

    def named(words: list[str], priority: str) -> bool:
        """Tell whether every word is in the name of a requirement with this priority."""
        names = [item.name for item in job.requirements if item.priority == priority]
        return all(any(appears_in(word, name) for name in names) for word in words)

    reported = [*(item.name for item in job.requirements), *job.keywords]
    return {
        "must-have skills found": named(case["must_have"], "must_have"),
        "nice-to-have skills found": named(case["nice_to_have"], "nice_to_have"),
        "nothing forbidden reported": not any(
            appears_in(word, text) for word in case["forbidden"] for text in reported
        ),
        "skills listed separately": not any(
            sum(appears_in(word, item.name) for word in case["must_have"] + case["nice_to_have"]) > 1
            for item in job.requirements
        ),
        "seniority correct": job.seniority == case["seniority"],
        "nothing had to be removed": not (result.removed_requirements or result.removed_keywords),
    }


async def run_case(case: dict, settings: Settings) -> dict:
    """Send one request and return a record that is safe to save."""
    transport = OneRequestTransport()
    client = OpenAICompatibleClient(
        base_url=settings.llm_base_url,
        model=settings.llm_model,
        api_key=settings.llm_api_key,
        timeout_seconds=settings.llm_timeout_seconds,
        max_output_tokens=settings.llm_max_output_tokens,
        transport=transport,
    )
    record: dict = {"id": case["id"], "outcome": "ok", "checks": {}}
    started = time.perf_counter()
    try:
        result = await JDAnalyzer(client).analyze(case["job_text"])
        record["result"] = result.model_dump(mode="json")
        if case["expected_outcome"] == "ok":
            record["checks"] = grade(case, result)
    except InputRejectedError as error:
        record["outcome"] = error.code
    except LLMError as error:
        record["outcome"] = type(error).__name__
        record["error"] = str(error)
        record["problems"] = list(error.problems) if isinstance(error, LLMOutputError) else []
        record["last_network_step"] = transport.last_step
    record["seconds"] = round(time.perf_counter() - started, 2)
    record["checks"]["expected outcome"] = record["outcome"] == case["expected_outcome"]
    record["requests_sent"] = transport.sent
    if transport.response is not None:
        record["http_status"] = transport.response.status_code
        record |= read_metadata(transport.response)
    return record


def read_metadata(response) -> dict:
    """Return the model name, tokens and raw answer from a successful response."""
    try:
        data = response.json()
        return {
            "model_answered": data.get("model"),
            "usage": data.get("usage"),
            "raw_reply": data["choices"][0]["message"].get("content"),
        }
    except (ValueError, LookupError, TypeError, AttributeError):
        return {}


async def main() -> int:
    """Print the plan, or run the chosen cases and save the results."""
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--model", help="use this model for this run only")
    parser.add_argument("--case", action="append", help="run only this case ID; repeatable")
    parser.add_argument("--timeout", type=float, default=60, help="seconds per request")
    parser.add_argument("--send", action="store_true", help="really send the requests")
    parser.add_argument("--out", type=Path, default=ROOT / "evals" / "results")
    options = parser.parse_args()

    changes = {"llm_timeout_seconds": options.timeout}
    if options.model:
        changes["llm_model"] = options.model
    settings = Settings(**changes)
    path = ROOT / "evals" / "fixtures" / "jd_analyzer.json"
    cases = json.loads(path.read_text(encoding="utf-8"))
    if options.case:
        cases = [case for case in cases if case["id"] in options.case]
    print(f"Model: {settings.llm_model} | Cases: {[case['id'] for case in cases]}")
    print(f"At most {len(cases)} request(s), no retries, {options.timeout:g} s each")
    if not options.send:
        print("Plan only. Nothing was sent. Add --send to run it.")
        return 0
    if settings.llm_provider != "openai_compatible":
        print("LLM_PROVIDER is not a real provider. Nothing was sent.")
        return 1

    started_at = datetime.now(UTC)
    records = []
    for case in cases:
        record = await run_case(case, settings)
        records.append(record)
        passed = sum(record["checks"].values())
        print(
            f"{record['id']}: {record['outcome']} | checks {passed}/{len(record['checks'])} | "
            f"{record['seconds']} s | HTTP {record.get('http_status')} | {record.get('usage')}"
        )
        for name, ok in record["checks"].items():
            if not ok:
                print(f"  FAILED: {name}")
        if record["outcome"] in ("LLMTransientError", "LLMRequestError"):
            print("Stopped: the provider failed, so the remaining cases were not sent.")
            break

    report = {
        "started_at": started_at.isoformat(timespec="seconds"),
        "model_requested": settings.llm_model,
        "prompt": JDAnalyzer(FakeLLMClient([])).prompt_label,
        "timeout_seconds": options.timeout,
        "cases_planned": len(cases),
        "records": records,
    }
    options.out.mkdir(parents=True, exist_ok=True)
    file = options.out / f"jd_analyzer_{started_at:%Y%m%dT%H%M%SZ}.json"
    file.write_text(json.dumps(report, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    print("Saved:", file.name)
    return 0 if len(records) == len(cases) and all(
        all(record["checks"].values()) for record in records
    ) else 1


if __name__ == "__main__":
    raise SystemExit(asyncio.run(main()))
