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
