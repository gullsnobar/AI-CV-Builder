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

## Student review record

Complete this yourself after each phase.

| Phase | Date | What I ran and saw | What I changed or questioned |
|---|---|---|---|
| 0 | | | |
| 1, Lesson 1.1 | | | |
| 1, Lesson 1.2 | | | |
