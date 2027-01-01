# AI CV Builder & Optimizer

A web service that helps a candidate write a CV for a specific job without inventing facts about them.

> **Status: Phase 1, Lesson 1.5.** A health check, five learning notebooks, versioned prompts, data contracts, a model client with bounded retries and the first agent, the JD Analyzer, exist. The agent handled four synthetic test texts with a real Gemini model. No other agents, database, user interface or deployment have been built.
>
> **Public URL:** not deployed yet.

## What it will do

- **Path A, build:** the user pastes a job description, answers a short interview, and receives a new CV.
- **Path B, optimize:** the user pastes a job description and uploads a CV. They receive a tailored version, a gap report, before and after scores, and a change log.

Every factual claim must link to something the candidate said or supplied. A separate Fact-Checker must approve the claims before a CV can be downloaded.

## Mandatory requirements

These were checked against the instructor's brief on 31 December 2026. See the [requirements cross-check](docs/requirements-cross-check.md) for differences and coverage.

- [ ] Both paths working from start to finish
- [ ] FastAPI backend with an interactive frontend
- [ ] Typed outputs from every agent
- [ ] Interview that can pause and resume, even after a server restart
- [ ] Independent claim checking, with evidence
- [ ] PDF and DOCX downloads
- [ ] Path B gap report and before/after score
- [ ] Visible agent activity and monitoring
- [ ] Automated tests and measured evaluation
- [ ] Privacy, ownership and deletion controls
- [ ] Live deployment, samples and complete documentation

## Set up on Windows

You need Python 3.12 and Git. Run these commands in PowerShell from the project folder:

```powershell
py -3.12 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
```

These commands call the virtual environment's Python directly, so you do not need to activate it.

On macOS or Linux, create the environment with `python3.12 -m venv .venv` and use `.venv/bin/python` in the commands. This setup has not been tested on those systems.

## Run the tests

```powershell
.\.venv\Scripts\python.exe -m pytest -v
```

## Open the learning notebooks

Install the extra notebook packages once:

```powershell
.\.venv\Scripts\python.exe -m pip install -r requirements-notebooks.txt
```

Open a notebook in VS Code with the Python and Jupyter extensions. Choose **Select Kernel**, then the Python inside `.venv`.

| Lesson | Topic | Uses a real model? |
|---|---|---|
| [1.1](notebooks/01_1_llm_fundamentals.ipynb) | Requests, responses, tokens, prompts and structured outputs | No |
| [1.2](notebooks/01_2_prompt_engineering.ipynb) | Prompt design, templates, versions, injection and evaluation | No |
| [1.3](notebooks/01_3_pydantic_data_modeling.ipynb) | Pydantic models, validators, strict checks, JSON and data contracts | No |
| [1.4](notebooks/01_4_structured_outputs.ipynb) | Checking replies, bounded retries, failure handling and the real model adapter | No |
| [1.5](notebooks/01_5_jd_analyzer.ipynb) | The JD Analyzer agent: input checks, evidence and failures | No; it reads saved results from a real run |

## Run the JD Analyzer experiment

This prints the plan and sends nothing:

```powershell
.\.venv\Scripts\python.exe evals/run_jd_analyzer.py --model gemini-3.5-flash-lite
```

Add `--send` to send one request per case. This needs a key in `.env`, uses your Gemini limit, and may cost money on a paid account.

## Run the server

```powershell
.\.venv\Scripts\python.exe -m uvicorn app.main:app --app-dir backend --reload
```

- Health check: <http://127.0.0.1:8000/healthz> returns `{"status":"ok"}`
- Interactive API page (Swagger): <http://127.0.0.1:8000/docs>

Press `Ctrl+C` to stop the server.

## Configuration

The app runs without any configuration and uses the fake model. When you need your own settings, copy the example and edit the copy:

```powershell
Copy-Item .env.example .env
```

Git ignores `.env`. Never put a real key in `.env.example`.

To prepare a real model later, set these in `.env`. Nothing in the app sends a model request yet.

| Setting | Meaning |
|---|---|
| `LLM_PROVIDER` | `fake` or `openai_compatible` |
| `LLM_BASE_URL` | The provider's address. `.env.example` lists examples |
| `LLM_MODEL`, `LLM_API_KEY` | The model name and your private key |
| `LLM_TIMEOUT_SECONDS`, `LLM_MAX_OUTPUT_TOKENS` | Limits for one request |
| `LLM_MAX_TRANSIENT_RETRIES`, `LLM_MAX_REPAIRS` | Extra tries after a temporary failure, and after a badly formed reply |

## Project structure

```text
backend/app/main.py      creates the app and attaches routes
backend/app/config.py    reads typed settings
backend/app/schemas.py   data contracts shared by parts of the app
backend/app/guardrails.py  checks on pasted text and quotes
backend/app/agents/      one file per agent
backend/app/api/         HTTP routes
backend/app/llm/         model contract, fake and real clients, reply checks and retries
backend/app/prompts/     versioned prompt files and their loader
evals/                   synthetic cases, experiment runner and saved results
scripts/                 manual checks; the smoke test sends one real request
tests/unit/              fast tests that need no network
notebooks/               lessons and experiments
docs/                    requirements cross-check
```

Other folders from the plan, such as `agents/` and `frontend/`, are added when they get their first real file.

## Documents

- [DESIGN.md](DESIGN.md): decisions and the reasons for them
- [EVAL.md](EVAL.md): evaluation plan and results
- [RESEARCH.md](RESEARCH.md): questions to investigate and findings
- [AI_USAGE.md](AI_USAGE.md): how AI tools were used
- [AGENTS.md](AGENTS.md): full plan and working rules
