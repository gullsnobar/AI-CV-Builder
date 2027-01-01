# AI usage

This file records how AI tools were used. The student must also export the real chat history for submission; this summary does not replace it.

## Log

### 30 December 2026: Phase 0

- **Tool:** Claude Code in VS Code
- **Model:** Claude Opus 5.6 (`claude-opus-5-6`)
- **AI-generated:** the application code, tests, configuration files and first drafts of README, DESIGN, EVAL, RESEARCH and this file
- **AI-run checks:** package installation, automated tests, a local health check and `.gitignore` checks
- **Student review:** not recorded yet

Prompt:

```text
Act as my senior AI engineer and mentor. I am a beginner building Portfolio Project 02: AI CV Builder and Optimizer.

Read AGENTS.md and the original Portfolio 02 PDF completely. Follow all requirements and acceptance criteria.

Implement Phase 0 ONLY. Inspect my environment, explain the project structure, scaffold the backend, create a health endpoint, write a smoke test and prepare the required configuration and documentation files.

Explain every important technical decision in beginner-friendly language. Run available tests and report their actual results. Tell me which tasks I must complete manually. Do not create accounts, expose secrets, incur costs, invent results or proceed to Phase 1 without my approval.
```

### 31 December 2026: Phase 1, Lesson 1.1

- **Tool:** Claude Code in VS Code
- **Model:** Claude Opus 5.6 (`claude-opus-5-6`)
- **AI-generated:** the Lesson 1.1 notebook, `requirements-notebooks.txt`, `docs/requirements-cross-check.md` and updates to README, DESIGN and this file
- **AI-run checks:** the 9 existing tests, a local health check, and three temporary copies of the notebook (exercises blank, solved and deliberately wrong)
- **Model API calls made by the project:** none
- **Student review:** not recorded yet

Prompt:

```text
Read the implementation instructions and the original instructor Portfolio 02 PDF. Cross-check every mandatory requirement and document any differences.

Verify Phase 0 and its tests before proceeding.

Implement Phase 1 only, one lesson at a time.

Start with a Jupyter notebook explaining LLM fundamentals, model requests and responses, tokens, prompts and structured outputs.

Use synthetic data and the existing fake LLM initially. Teach me each concept, explain the code line by line, give me exercises and ask concept-check questions.

Do not make paid API calls without approval. Do not fabricate results. Do not implement the full LangGraph workflow, database or frontend yet.

Stop after Lesson 1.1 for my review.
```

### 31 December 2026: Phase 1, Lesson 1.2

- **Tool:** Claude Code in VS Code
- **Model:** Claude Opus 5.6 (`claude-opus-5-6`), plus one AI helper agent that read two public documentation pages
- **AI-generated:** the Lesson 1.2 notebook, two prompt files, their loader and 8 test cases, missing docstrings, and documentation updates
- **AI-run checks:** all 17 test cases, a docstring scan, and temporary copies of the notebook (exercises blank, solved and deliberately wrong). Expected outputs in the notebook were copied from a real run
- **Model API calls made by the project:** none
- **Student review:** not recorded yet

Prompt:

```text
Read AGENTS.md, the original instructor brief, and the existing project files. Verify the Git branch and previous tests. Implement Lesson 1.2 only: Prompt Engineering and Prompt Design.

Create notebooks/01_2_prompt_engineering.ipynb. Teach system and user prompts, zero-shot, one-shot and few-shot prompting, context grounding, prompt templates, prompt versioning, output constraints, prompt injection and prompt evaluation.

Use synthetic job descriptions and CV information. Compare a basic prompt against a carefully engineered prompt on the same inputs. Start with FakeLLMClient for application-level exercises, but clearly explain that fake responses cannot measure prompt quality. Do not call a paid API without approval or invent evaluation results.

Introduce reusable versioned prompt files, keeping business logic and prompts separate. Include practical exercises, expected outputs, explanations of every code cell, and at least five concept-check questions.

Run available tests, address missing docstrings from Phase 0, update RESEARCH.md and AI_USAGE.md, and report actual results. Do not implement Lesson 1.3 or the complete LangGraph system yet. Stop for my review.
```

### 31 December 2026: Phase 1, Lesson 1.3

- **Tool:** Claude Code in VS Code
- **Model:** Claude Opus 5.6 (`claude-opus-5-6`)
- **AI-generated:** the Lesson 1.3 notebook, `backend/app/schemas.py`, 27 test cases and documentation updates
- **AI-run checks:** all 44 test cases, and temporary copies of the notebook (exercises blank, solved and deliberately wrong). Expected outputs in the notebook were copied from a real run. Lessons 1.1 and 1.2 were also run again
- **Model API calls made by the project:** none
- **Student review:** not recorded yet

Prompt:

```text
Read the project instructions, original instructor brief and existing source files.

Implement Lesson 1.3 only: Pydantic and Data Modeling.

Create notebooks/01_3_pydantic_data_modeling.ipynb.

Teach fundamental and nested Pydantic models, validators, strict validation, serialization and error handling.

Introduce initial data contracts in backend/app/schemas.py.

Use synthetic examples and test successful and invalid inputs.

Demonstrate structurally valid but factually incorrect information.

Include practical exercises, line-by-line explanations and six concept-check questions.

Update project documentation and report actual test results.

Do not call real LLMs, commit changes or proceed to Lesson 1.4 without review.
```

### 1 January 2027: Phase 1, Lesson 1.4

- **Tool:** Claude Code in VS Code
- **Model:** Claude Opus 5.6 (`claude-opus-5-6`), plus two AI helper agents that read public provider documentation
- **AI-generated:** the Lesson 1.4 notebook, the reply checker, retry client, real model adapter and client factory in `backend/app/llm/`, two prompt files, 79 test cases and documentation updates
- **AI-run checks:** all 123 test cases, 14 deliberate faults in temporary copies, a test server on the same computer, and temporary copies of the notebook (exercises blank, solved and deliberately wrong). Expected outputs in the notebook were copied from a real run. Lessons 1.1 to 1.3 were also run again
- **Model API calls made by the project:** none
- **Student review:** not recorded yet

Prompt:

```text
Create the Lesson 1.4 notebook.

Implement reusable structured-output handling.

Align the JD Analyzer prompt with its Pydantic schema.

Implement bounded retries and failure handling.

Prepare the configurable real LLM adapter.

Add tests for valid and invalid responses.

Update documentation with actual results.

Stop for review before Lesson 1.5.
```

### 1 January 2027: Gemini setup and smoke test

- **Tool:** Claude Code in VS Code
- **Model:** Claude Opus 5.6 (`claude-opus-5-6`), plus one AI helper agent that read Google's public documentation
- **AI-generated:** the local `.env` file without a key (not committed), `scripts/llm_smoke_test.py` and documentation updates
- **Done by the student:** created the API key, entered it in `.env`, confirmed the free tier and approved the request
- **Also AI-generated:** the fix for Gemini's error format and 14 more test cases
- **Model API calls made by the project:** 3, each approved by the student. Two to `gemini-3.8-flash` failed (a timeout, then HTTP 503). One to `gemini-3.5-flash-lite` succeeded. See RESEARCH.md
- **Student review:** not recorded yet

Prompt for the smoke test:

```text
My Gemini API key is configured successfully in the local .env file.

Perform one small real Gemini API smoke test using the existing LLM adapter.

Verify model and endpoint compatibility.

Use synthetic data only.

Extract two skills from a short job description.

Validate the output with Pydantic.

Record actual latency, tokens and validation results.

Disable retries for this test.

Never expose my API key or make paid calls.

Explain the complete request-response lifecycle.

Do not start Lesson 1.5, commit or push yet. Stop after the smoke test and report the results.
```

Prompt for the second request:

```text
Proceed with one additional free-tier Gemini API request.

- Use the existing `gemini-3.8-flash` model.
- Use a simple prompt: "Reply with OK."
- Temporarily increase the timeout to 180 seconds.
- Do not include the JobProfile schema.
- Disable all automatic retries.
- Record the actual response, HTTP status, latency and token usage, if available.
- Never expose my API key.
- Update RESEARCH.md with the actual results.

If the request succeeds, stop and report the results so we can test structured outputs next.

If it fails, recommend testing `gemini-3.5-flash-lite` or the native Gemini API. Do not send additional requests without my approval.
```

Prompt for the third request and the error fix:

```text
Proceed with one controlled Gemini API request using gemini-3.5-flash-lite.

- Confirm the model is available on my free tier.
- Use the same API key and endpoint.
- Send only the prompt "Reply with OK."
- Use a temporary 180-second timeout.
- Disable automatic retries.
- Record the actual HTTP status, response, latency and token usage.
- Never expose my API key.
- Do not permanently modify the model configuration yet.

Also fix the identified error-handling issue involving Gemini's nested error format. Add unit tests to distinguish temporary rate limits, exhausted quotas and provider overload.

Update RESEARCH.md with actual results and run all automated tests.

Do not send additional API requests, commit, push or start Lesson 1.5 without my approval.
```

### 1 January 2027: Phase 1, Lesson 1.5

- **Tool:** Claude Code in VS Code
- **Model:** Claude Opus 5.6 (`claude-opus-5-6`)
- **AI-generated:** the JD Analyzer, input guardrails, two schemas, `jd_analyzer_v4`, four synthetic cases with expected answers, the experiment runner, 41 test cases, the Lesson 1.5 notebook and documentation updates
- **AI-run checks:** all 178 test cases, 13 deliberate faults in temporary copies (one was missed at first, so a test was added), a rehearsal against a pretend server, and temporary copies of the notebook
- **Model API calls made by the project:** 4, to `gemini-3.5-flash-lite`, approved by the student before sending
- **Student review:** not recorded yet

Prompt:

```text
Implement the Job Description Analyzer Agent using our existing architecture.

Verify Gemini connectivity and structured outputs with controlled, approved experiments.

Reuse the LLM adapter, Pydantic schemas and versioned prompts.

Extract job requirements with supporting evidence.

Implement input guardrails and failure handling.

Write automated tests and a concise learning notebook.

Document actual results and limitations.

Stop for review before Lesson 1.6.
```

## Student review record

Complete this yourself after each phase.

| Phase | Date | What I ran and saw | What I changed or questioned |
|---|---|---|---|
| 0 | | | |
| 1, Lesson 1.1 | | | |
| 1, Lesson 1.2 | | | |
| 1, Lesson 1.3 | | | |
| 1, Lesson 1.4 | | | |
| 1, Lesson 1.5 | | | |
