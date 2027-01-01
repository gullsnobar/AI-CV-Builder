# Prompt files

Each file holds the trusted instructions for one task. The file name gives the task and version: `jd_analyzer_v2.md`.

## Rules

1. **Never put a CV, job description or interview answer in a prompt file or template value.** Pass it separately as `untrusted_text`.
2. **Do not edit a version after recording results with it.** Copy it to the next version instead, so old results still match the prompt that produced them.
3. **Record the prompt label**, such as `jd_analyzer_v2`, with every result.
4. Write placeholders as `$name`. Write a real dollar sign as `$$`.

## Versions

| Prompt | What changed | Measured result |
|---|---|---|
| `jd_analyzer_v1` | Deliberately basic, for comparison in Lesson 1.2 | NOT RUN |
| `jd_analyzer_v2` | Adds source rules, field definitions, "not_stated", evidence quotes, output limits and one example | NOT RUN |
| `jd_analyzer_v3` | Returns the `JobProfile` shape: one requirements list with IDs and priorities, plus responsibilities | NOT RUN |
| `jd_analyzer_v4` | Adds `is_job_description` and ATS `keywords`, and asks for one continuous quote per requirement | 4 single requests to `gemini-3.5-flash-lite`: all fitted the schema; one joined two skills. See RESEARCH.md |
| `repair_output_v1` | Added to the instructions after a reply that breaks the schema | NOT RUN |
