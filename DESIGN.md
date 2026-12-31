# Design

This document separates what exists from what is only proposed. The full plan is in [AGENTS.md](AGENTS.md).

## What exists after Phase 0

```text
HTTP request -> FastAPI app (main.py) -> health route (api/health.py) -> {"status":"ok"}
```

The settings and fake model client are tested, but no route uses them yet.

## Decision log

| # | Decision | Reason | Alternative considered |
|---|---|---|---|
| 1 | One Python application split into modules | Easier to understand, test and deploy than several services | Microservices: more moving parts with no measured need |
| 2 | Python 3.12 | The plan targets it, and all Phase 0 packages were tested on it | Python 3.14: also installed on the development machine, but not tested here |
| 3 | FastAPI with Pydantic | Checks inputs and outputs against types and generates the Swagger page | Flask: would need extra packages for the same features |
| 4 | Routes contain no business logic | The same logic can be tested, or run from a graph or script, without a web server | Logic inside routes: quicker at first, harder to test and reuse |
| 5 | All model calls go through one `LLMClient` contract | The provider can change without rewriting the agents | Calling a provider's library inside each agent |
| 6 | A scripted fake model for tests | Tests are free, offline and repeatable | Real model calls: slow, may cost money, and answers vary |
| 7 | Our instructions and user text are separate inputs to the model client | CV and job text is untrusted and must not be treated as commands. Separation helps but does not stop prompt injection alone | One combined prompt string |
| 8 | Schema errors do not repeat the model's reply | A reply may contain CV details that should not reach logs | Passing on Pydantic's full error message |
| 9 | Exact versions for all packages, including indirect ones | A fresh install gets the versions that were tested | Pinning only direct packages: indirect ones could change |
| 10 | `httpx2` for the test client | Starlette, which FastAPI is built on, deprecated `httpx` for this use | Keeping `httpx` and its warning |
| 11 | Create folders when they get a real file | The repository shows only what exists | Creating the full planned tree now |
| 12 | Notebook packages in a separate `requirements-notebooks.txt` | The deployed server does not need about 30 extra packages | One file: simpler, but a larger install on the server |
| 13 | One file per prompt version, such as `jd_analyzer_v2.md`; code must name the version | Results can be traced to exact wording, and prompts can be reviewed without reading Python | Prompts inside Python strings, or one file edited in place |
| 14 | Python's built-in `string.Template` with `$name` blanks | Prompts contain JSON, whose `{ }` would clash with Python's usual format style | `str.format`: needs every brace doubled. Jinja2: more features than we need, and another package |
| 15 | Stop if a template value is missing or unexpected | A typo is caught before a model is called | Leaving the blank in the prompt |
| 16 | `jd_analyzer_v1` and `v2` are drafts until tested with a real model | No evidence yet shows that v2 is better | Choosing v2 because it looks better |
| 17 | Contracts use strict types and reject unknown fields | A wrong type or extra field in model output is a warning sign we want to see | Pydantic's defaults, which convert `"3"` to `3` and drop unknown fields without a message |
| 18 | Every fact stores the candidate's exact words and where they came from | The brief requires every claim to be traceable to a CV section or interview answer | Storing only a cleaned-up value |
| 19 | New facts start as `unconfirmed`; an approved profile may hold only confirmed or denied facts | Nothing becomes true just because it was left out or a model said so | Treating extracted facts as confirmed |
| 20 | A draft claim must name at least one fact | A claim with no stated evidence is rejected at once. The evidence itself is checked separately | Adding evidence after writing |
| 21 | Contracts are frozen | A change means a new version, so approvals stay tied to exact data | Editing in place |

## Data contracts

The first contracts are in [schemas.py](backend/app/schemas.py): `JobProfile`, `CandidateProfile` and `CVDraft`, plus the smaller models inside them. They check **shape, not truth**.

Known limits:

- **`jd_analyzer_v2` does not return a `JobProfile`.** The prompt returns `must_have` and `nice_to_have` lists. The contract uses one `requirements` list with IDs, and also needs `responsibilities`. The JD Analyzer work must either convert the reply or add a version 3 prompt.
- **Facts are not grouped yet.** Nothing links a job title and dates to their employer. This is needed before parsing CVs.
- **Contact details, page numbers, normalized values and user edits as a source** are not included yet.
- **Frozen is not complete protection.** A field cannot be reassigned, but Python can still change the lists inside it. Saved approved versions need their own protection.
- **Links between objects are not checked.** For example, `CVDraft` cannot tell whether a fact ID exists in the profile. That check belongs to the fact-checking work.
- **A model could return `confirmed`.** The code that receives model output must stop that; only the candidate may confirm a fact.

Still to add with their features: `InterviewDecision`, `VerificationReport`, `ATSReport`, `ChangeLog`, `SessionState` and the API request and response models.

## Proposed, not built

- **Agents:** JD Analyzer, CV Parser, Interviewer, CV Writer and Fact-Checker
- **Orchestration:** LangGraph
- **Storage:** PostgreSQL
- **Frontend:** Next.js, with simple HTML as the fallback
- **Limits:** 12 interview questions and 2 rewrites, to be adjusted after testing

## Open questions

- Two points in the instructor's brief are unclear. See Q1 and Q2 in the [requirements cross-check](docs/requirements-cross-check.md), which also lists details the plan misses.
- Which model provider and model will be used? To be decided from a Phase 1 experiment.
- Which library will extract PDF text? PyMuPDF's license must be reviewed first; pypdf is the alternative.
- Where will the app be hosted, and what budget is approved?

## Sections to complete in later phases

Agent inputs, outputs, tools and stop conditions; text extraction; interview strategy; evidence tracking; ATS scoring; rendering; saved state and deletion; security; and comparison with a single agent.
