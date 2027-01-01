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
| 22 | One adapter for OpenAI-style chat requests, sent with `httpx2` | Gemini, OpenAI and Ollama document this style, so the provider can be chosen after an experiment without new code | One library per provider: more features, but more packages and a choice made too early |
| 23 | Sort failures into repair, wait or stop | Each needs a different response. Repeating a request with a rejected key cannot help | Retrying every error |
| 24 | By default, at most 2 waits and 1 repair, so 4 requests per operation | Follows the plan's limit of 2 temporary retries. Starting values, not measured | One shared limit, or no limit |
| 25 | Send a repair request that lists the problems, but not the rejected reply | The reply is untrusted text and must not enter our instructions | Sending the whole reply back |
| 26 | Reject JSON with extra words or code fences around it | Cutting JSON out means guessing. How often this happens must be measured | Searching the reply for JSON |
| 27 | Check replies ourselves even though the schema is sent to the provider | Providers may ignore some schema rules, and Google's guide advises checking values | Trusting the provider |
| 28 | Require `https` for the provider, except on this computer | Plain `http` would expose the key and the CV text | Allowing any address |
| 29 | The model only reads the text. Input limits, quotes and keywords are checked in code | Code gives the same answer every time and costs nothing | Asking the model to check its own answer |
| 30 | Remove requirements without a real quote, and report them | One bad item should not lose the whole analysis, but nothing should vanish unseen | Failing the whole request, or asking again at extra cost |
| 31 | Reject text that is not a job description with a separate error from model failures | The user needs to know whether to change the text or try later | One general error |
| 32 | `JobAnalysis` adds `keywords` and `is_job_description` to `JobProfile` | The instructor's brief requires ATS keywords and a check that the text is a job description | Changing `JobProfile`, which earlier lessons use |

## Data contracts

The first contracts are in [schemas.py](backend/app/schemas.py): `JobProfile`, `CandidateProfile` and `CVDraft`, plus the smaller models inside them. They check **shape, not truth**.

Known limits:

- **Facts are not grouped yet.** Nothing links a job title and dates to their employer. This is needed before parsing CVs.
- **Contact details, page numbers, normalized values and user edits as a source** are not included yet.
- **Frozen is not complete protection.** A field cannot be reassigned, but Python can still change the lists inside it. Saved approved versions need their own protection.
- **Links between objects are not checked.** For example, `CVDraft` cannot tell whether a fact ID exists in the profile. That check belongs to the fact-checking work.
- **A model could return `confirmed`.** The code that receives model output must stop that; only the candidate may confirm a fact.

Still to add with their features: `InterviewDecision`, `VerificationReport`, `ATSReport`, `ChangeLog`, `SessionState` and the API request and response models.

## JD Analyzer

```text
pasted text -> check_job_text -> model (jd_analyzer_v4) -> check shape -> is it a job? -> check quotes -> CheckedJobAnalysis
```

- **Input:** pasted text. **Output:** `CheckedJobAnalysis`. **Tools:** none.
- **Stops:** after one model operation. The retry client limits the number of requests.
- **Model:** tested with `gemini-3.5-flash-lite` only. The final choice is still open.

| Check | Limit or rule | Error |
|---|---|---|
| Empty, or only invisible characters | | `JOB_TEXT_EMPTY` |
| Too short, too long | 50 to 30,000 characters. 30,000 is the plan's limit. 50 only blocks text too short to describe a job | `JOB_TEXT_TOO_SHORT`, `JOB_TEXT_TOO_LONG` |
| Not readable text | At least half of the visible characters must be letters | `JOB_TEXT_NOT_TEXT` |
| Not a job description | The model decides | `NOT_A_JOB_DESCRIPTION` |
| No requirements found | | `NO_REQUIREMENTS_FOUND` |
| All quotes invented, or the model failed | | `LLMError` |

Invisible characters are removed first, because they can hide instructions.

Known limits:

- **A real quote is not proof.** If the model obeys a hidden instruction, the attacker's sentence is a real quote. Job requirements must therefore never become candidate facts.
- **Role, seniority, responsibilities and priority are not checked in code.**
- **Two skills can be joined in one requirement**, as in `HTML and CSS`. This must be solved before ATS scoring.
- **An altered quote is removed even when the requirement is real.** The removed list makes this visible.
- **No API route uses the agent yet.**

## Model requests

```text
agent -> RetryingLLMClient -> OpenAICompatibleClient or FakeLLMClient -> parse_reply -> typed object
```

| Failure | Error | Action |
|---|---|---|
| Reply breaks the schema | `LLMOutputError` | Ask again with the list of problems |
| Timeout, no connection, HTTP 408, short rate limit (429) or 5xx | `LLMTransientError` | Wait about 1 s, then 2 s, or as long as the provider asks, up to 20 s |
| Other HTTP errors, used-up quota or credit (HTTP 402, and some 429), refusal, cut-off reply, unreadable response | `LLMRequestError` | Stop at once |

When a limit is reached, the error is raised and no partial result is returned. Errors and our log messages contain no prompts, replies or keys. Each successful call logs the model, time and token counts.

`jd_analyzer_v3` now asks for the `JobProfile` shape. Tests check that its example fits the contract and that it describes every field.

Known limits:

- **Little tested with a real provider.** On 1 January 2027, two requests to `gemini-3.8-flash` failed (a timeout and an overloaded server). A plain request and then four JD Analyzer requests to `gemini-3.5-flash-lite` succeeded, with our adapter and schema in the last four. Otherwise it has been tested with a pretend connection and a small test server on the development computer. Gemini accepted our schema with `$defs` and `pattern`. Other providers must be tested. Google calls its OpenAI library support beta.
- **Gemini's daily quota is recognized by an assumed name.** Its real quota error has not been seen. If the name differs, the request is retried at most twice before stopping.
- **A timeout is retried, although the first request may have been processed.** This could be charged twice. It changes no data.
- **The time limit is per request.** A slow operation can take up to four requests plus the waits. Check this against the hosting time limit.
- **Token counts are only logged.** Cost reports need them in a saved form.

## Proposed, not built

- **Agents:** CV Parser, Interviewer, CV Writer and Fact-Checker
- **Orchestration:** LangGraph
- **Storage:** PostgreSQL
- **Frontend:** Next.js, with simple HTML as the fallback
- **Limits:** 12 interview questions and 2 rewrites, to be adjusted after testing

## Open questions

- Two points in the instructor's brief are unclear. See Q1 and Q2 in the [requirements cross-check](docs/requirements-cross-check.md), which also lists details the plan misses.
- Which model provider and model will be used? The adapter is ready, but the choice needs a Phase 1 experiment that the student approves.
- Which library will extract PDF text? PyMuPDF's license must be reviewed first; pypdf is the alternative.
- Where will the app be hosted, and what budget is approved?

## Sections to complete in later phases

Agent inputs, outputs, tools and stop conditions; text extraction; interview strategy; evidence tracking; ATS scoring; rendering; saved state and deletion; security; and comparison with a single agent.
