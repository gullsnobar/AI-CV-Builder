# Requirements cross-check

Compared on 31 December 2026:

- **Brief:** the instructor's `Portfolio-02-AI-CV-Builder.pdf`, 14 pages. This is the authority.
- **Plan:** [AGENTS.md](../AGENTS.md). Its text matches the blueprint PDF; only link addresses and page headers differ.

**Result:** the plan covers every mandatory area of the brief. Nothing in it forces us to break a brief requirement. However, some brief details are missing or worded differently in the plan, and the brief is unclear in two places.

## Questions for the instructor

| # | Unclear point in the brief | What we do until answered |
|---|---|---|
| Q1 | Section 3 (Frontend, mandatory) says "paste or upload a job description". Sections 4B and 5E say uploading one is a bonus. | Build paste first. Treat upload as a bonus. |
| Q2 | The detailed Path B flow on page 4 has no profile review step. The overview on page 2 shows review for both paths. | Include review in both paths. |

## Details the plan misses or words differently

The brief wins in each case. "Phase" is when we must act.

| # | Brief requires | Plan says | Action | Phase |
|---|---|---|---|---|
| D1 | ATS scoring covers keywords, section structure, **length** and formatting (3) | 15% for "format/structure"; length is not named | Add a length check to the rubric | 4 |
| D2 | A **weak match** is stated honestly (4E) | Weak-match test cases and a report, but no rule for what counts as weak | Define a threshold and message | 3-4 |
| D3 | When the user lacks something, look for **transferable experience** instead (4C, Path A) | Records denied facts; transferable experience is described only for Path B | Add this to the Path A interviewer | 1, 3 |
| D4 | Interview in a **chat panel** (3) | "One question at a time" | Show one new question at a time inside a chat with history | 5 |
| D5 | Baseline uses **the same prompts** and all the tools (4G) | "Equivalent instructions" | Reuse the same prompt text; record any unavoidable change | 6 |
| D6 | Interview efficiency includes **% of the fact sheet captured** (4G) | Counts only job-relevant facts | Report both figures | 6 |
| D7 | Justify the **model used by each agent** (3) | One configurable model | One model is allowed, but give a reason for each agent in DESIGN.md | 1, 6 |
| D8 | Prompts in separate, **versioned** files (3, 8) | A `prompts/` folder; versions not mentioned | Put a version in each prompt file name. **Started** in Lesson 1.2 | 1-2 |
| D9 | **Agent diagram** in README with connections and every stop condition (3) | "Architecture and agent responsibilities/stop conditions" | Draw an actual diagram | 3 |
| D10 | Descriptions and **example requests and responses for every endpoint** (4J) | "Document in Swagger" | Add examples to every route, including `/healthz` | 4 |
| D11 | **No spelling errors** in the CV (4F) | Not mentioned | Add a spelling check or a rubric item | 4, 6 |
| D12 | **Comments and docstrings** are graded (8) | Not mentioned | See Phase 0 findings below | All |
| D13 | Empty job text, text that is not a job description, and a CV with no extractable text return **400** (4I) | 400 for "malformed or invalid input"; these cases are not named | Use 400 for exactly these cases | 4 |
| D14 | Separate **feature branches**, such as `feature/jd-analyzer` (7) | One branch per phase | Use smaller feature branches within each phase | All |

## Where the plan asks for more than the brief

These are project choices, not instructor requirements. They matter if time runs short.

| Topic | Brief | Plan |
|---|---|---|
| Failed fact checks | Remove the claim **or** rewrite it, with a retry limit | Rewrite only, at most twice, then block the export |
| Saved state | Pause and resume with state intact; any storage | PostgreSQL, and survival of a server restart |
| Ownership | Never leak another user's data; accounts are a bonus | Private owner cookie on every session, and a 401 status |
| Frontend | HTML and CSS are enough; React or Next.js earns extra marks | Next.js preferred, HTML as fallback |
| Framework | Any framework, no-code tool or own code | LangGraph |

## Mandatory requirement coverage

"Done" means it exists and was checked. Everything else is planned only.

| Brief section | Requirement | Planned phase | Status |
|---|---|---|---|
| 1, 2 | Both paths end to end, never inventing facts | 2-5 | Not started |
| 3 | At least two agents, one an independent fact checker | 1-3 | Not started |
| 3 | Routing by input, pause and resume, typed outputs, limits on every loop | 1-3 | Started: first typed contracts exist. No routing, pausing or loops yet |
| 3 | Frontend: chat, profile editing, preview, activity panel, ATS report, change log | 5 | Not started |
| 3 | Every decision justified in DESIGN.md | All | Started |
| 4A, 4I, 4J | Session API, correct status codes, Swagger documentation | 4 | Not started; only `/healthz` exists |
| 4B | PDF, DOCX and job text checks | 1, 4 | Started: job text checks exist. PDF and DOCX not started |
| 4C, 4D | Path A interview; Path B gaps, preserved facts, change log, scores | 1, 3, 4 | Not started |
| 4E | Every claim traceable, verdicts stored and shown | 2, 5 | Not started |
| 4F | Matching PDF and DOCX, one column, normally 1-2 pages, no protected attributes | 4 | Not started |
| 4G | 15+ cases (7+ Path A, 8+ Path B), simulated candidate, six metrics, 10+ student labels, single-agent baseline, one command | 6 | Not started |
| 4H | Input and output guardrails, each proven; private data never logged | 2, 4-6 | Started: job text guardrails exist with tests. Screenshots for the evidence folder still needed |
| 4K | Backend and frontend at a public URL until marking ends | 7 | Not started |
| 4L | Traces, p50/p95 latency, tokens, cost and error rate by agent and path | 6 | Not started |
| 6 | Notebooks, plus tests for routing, loop limits, planted fabrication and rendering | 1-4 | Notebooks 1.1 to 1.5 written; the four required tests not started |
| 7 | Public repository, `main`, feature branches, regular commits | 0 | Started: GitHub repository, `main` and feature branches exist; one feature branch merged |
| 8 | Timeouts, retries, async calls, request logging, type hints, docstrings | All | Started: model requests have time limits, bounded retries and metadata logs. Worked in four real JD Analyzer requests |
| 9 | Prompts, chat history, tools and settings disclosed | All | Started in AI_USAGE.md |
| 10 | Samples, Swagger screenshots, evidence folder, by 5 January 2027 | 4-7 | Not started |

## Phase 0 verification

Checked on 31 December 2026 with Python 3.12.10:

- 9 of 9 tests passed.
- A local server returned `200` and `{"status":"ok"}` from `/healthz`.
- `pip check` found no broken packages.

Follow-up during Lesson 1.2, also on 31 December 2026:

- **Git:** now set up by the student.
- **Docstrings:** added. A scan found no backend or test module, class or function without one.

Still open:

- **The student review of Phase 0** is still blank in [AI_USAGE.md](../AI_USAGE.md).
