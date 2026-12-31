# Portfolio 02 — AI CV Builder & Optimizer

## Implementation blueprint and coding-agent instructions

Prepared for Gull Snobar. Instructor: Osama Izhar. Revision: 1.0, 30 December 2026. Submission deadline in the supplied brief: 5 January 2027 (student must confirm it has not changed).

**Start here.** This is an actionable engineering plan, not a completed implementation or a report of measured results. Copy this file to the root of a new project repository as AGENTS.md. Give your coding agent the original portfolio PDF alongside this document. Work through Phase 0 first; do not generate the complete application in a single pass.

**Mission:** build a deployable, evidence-grounded multi-agent service that creates a CV from a job description (Path A) or tailors an existing CV (Path B). Never invent candidate facts to improve the CV. Keep the application understandable to a beginner and reproducible for a mentor.

### Non-negotiable working agreement

- The original instructor brief is authoritative. If requirements conflict, stop and ask the student instead of silently changing scope.
- Implement one phase on one feature branch at a time. Inspect the current repository before writing. Never overwrite unrelated files.
- Start with Jupyter notebooks and small synthetic experiments. Move proven logic into reusable Python modules, then use FastAPI and the frontend. Do not copy experimental notebook code into routes.
- Before changes, explain the concept, proposed files, alternatives, risks and tests in plain English. After changes, report actual commands, outcomes, limitations, next steps and three questions the student must answer.
- Write code and tests, but never pretend the student ran them, labelled judgments, verified a demo, created accounts, or understood the code. Never fabricate metrics, screenshots, reviews, sources or commits.
- Keep credentials in local environment variables or hosting secret stores. Do not request them in chat, log them, put them in frontend JavaScript or commit them. Ask for an explicit decision before paid services or exposing a public URL.
- Stop after each phase and wait for the student's review. A failing test, unresolved security issue or unverified output is a blocker, not a completed phase.

### First decision: scope

Required: both paths; FastAPI with interactive frontend; independently verified claims with evidence; typed outputs; resumable interview; PDF and DOCX; gap report and before/after score for Path B; traceable activity; automated tests; live deployment; measured evaluation; privacy and documentation.

Bonus, only after core gates: signup/login with JWT, React/Next.js (recommended frontend), cover letter, multiple ATS templates, extra input sources, visual diff and extra edge cases. Do not let these delay core completion. A simple styled HTML interface is a valid fallback if Next.js blocks delivery.

## 1. Architecture and technology decisions

Use a modular monolith: one Python application containing reusable modules. Keep the UI separate from business logic; use a single browser origin for API calls where practical. Deploy the frontend and backend together or as two services behind one origin. Do not create microservices, use Kubernetes, add Redis or a vector database without a measured reason.

| Layer | Preferred choice | Reason and alternative |
|---|---|---|
| Python runtime | Python 3.12 (verify compatibility) | Stable learning target; agent must check its installed environment and lock dependencies. |
| Orchestration | LangGraph | StateGraph, conditional routing, parallel analysis and parsing, persistent checkpoints and interrupts. Assignment 11 selected it as a proposed design, not a speed benchmark. |
| API and data contracts | FastAPI, Pydantic v2, Uvicorn | Typed requests/outputs, Swagger/OpenAPI; simple async Python server. |
| Model | One configurable LLM provider and model | First test an eligible Gemini model with synthetic data if the student has access; otherwise use an approved available provider or local model. A deterministic fake client is mandatory for tests. Choose actual model after a small quality/cost/latency experiment. |
| Data | PostgreSQL; SQLAlchemy 2; Alembic | Store ownership, sessions, facts and documents; use PostgreSQL checkpointer for graph progress. SQLite/in-memory is permitted for local experiments only. |
| UI | Next.js, TypeScript, Tailwind CSS | Clear interface for two flows, review, activity and export; basic HTML + CSS fallback if time runs out. |
| Documents | PyMuPDF, python-docx, ReportLab | Extract PDF/DOCX text and render one verified canonical data model to both formats. Inspect license/deployment suitability of PDF extraction; pypdf is a permissive alternative if needed. |
| Quality | pytest; custom evaluation runner; Langfuse or LangSmith | Deterministic unit tests, real evaluation and redacted tracing. DeepEval optional if it simplifies a defined metric. |
| Delivery | Git/GitHub, Docker, managed PostgreSQL and approved hosting | Reproducible builds and public demo. Verify plan limits, costs, data policies and persistence before committing. |

### System boundaries

Browser UI -> HTTPS API -> application services -> LangGraph workflow -> LLM adapter.

Application services also access PostgreSQL, private document storage and trace events. The LLM cannot directly read arbitrary files, access the database, create downloads, or execute code. Tool calls are restricted to explicitly implemented functions and validated inputs. Only the backend can authorize and publish an artifact.

- **API routes** validate transport input and call services; they do not implement the graph or scoring.
- **Graph** owns execution order and checkpoint state; it references a versioned candidate profile. Do not maintain conflicting copies of facts in multiple places.
- **Repository layer** owns durable domain data; use transactions and a version check or session lock to prevent two requests advancing the same interview at once.
- **LLM adapter** isolates model configuration, structured response handling, timeouts and bounded retries. Provider-specific logic stays outside agents.
- **Rendering** receives the verified CV only, never raw LLM text. Observability emits metadata, not private contents.

## 2. End-to-end workflows and agents

### Agent responsibilities

| Agent | Typed input -> typed output | Why it uses an LLM |
|---|---|---|
| JD Analyzer | JD text -> JobProfile | Extract role, seniority, responsibilities, must-have/nice-to-have requirements and keywords from varied language. |
| CV Parser | Extracted text + locators -> CandidateProfile | Interpret varied layouts and map text to typed candidate facts; text extraction itself is ordinary code. |
| Interviewer | JobProfile + evidence/gaps + answers -> InterviewDecision | Plan relevant questions and clarify vague answers; extract proposed facts with source references. |
| CV Writer | Approved CandidateProfile + JobProfile + prior verdicts -> CVDraft | Tailor wording and ordering without adding facts. |
| Fact-Checker | Same approved evidence + draft claims -> VerificationReport | Independently judge whether each claim is entailed by the evidence. It may not trust the writer's prose or verdict. |

Five proposed LLM-backed responsibilities; this is a design choice, not an assignment-mandated number. Gap matching, ATS scoring, validation, routing, rendering, retry limits and authorization are deterministic functions where possible. Do not call every function an agent. Compare this design to the single-agent baseline in EVAL.md.

### Path A — Build from scratch

1. User selects Path A and provides JD. Validate length, content and role requirements; reject invalid input.
2. Analyze JD. Plan the next relevant question. Interrupt and persist the graph; return pending question ID and status.
3. Receive answer for that question, resume same thread, capture sourced facts or explicit absence. Ask follow-up if vague. Stop when relevant information is sufficient or the question cap is reached.
4. Show profile and evidence. Accept user edits as new sourced facts; approve a specific profile version.
5. Generate a draft; independently check every factual claim. If rejected, rewrite using evidence and checker feedback; maximum two rewrites. If still rejected, fail closed and allow review/regeneration; never publish.
6. Compute ATS report, render PDF and DOCX from the same verified version, display preview and history, enable downloads.

### Path B — Optimize existing CV

1. User selects Path B, provides JD and uploads PDF/DOCX. Perform safe extraction and validation first.
2. Dispatch JD Analyzer and CV Parser concurrently; join their typed outputs. Persist an immutable snapshot of source facts and original CV content.
3. Compute baseline ATS score and gap report (matched, missing, transferable). Ask only plausible missing must-haves; skip interview if none. Use the same interrupt/resume loop.
4. Review/approve collected facts. Employers, original job titles, dates, degrees and certifications must remain exactly correct; contradictions require explicit clarification, not silent changes. Rephrase, reorder or emphasize only.
5. Use the shared Writer -> Fact-Checker -> bounded rewrite pipeline; score verified version and compute changes with before/after evidence. Render and return both files, before/after score and change log.

### Graph topology and limits

```text
START -> validate -> route by path
  A -> analyze JD -> interview decisions
  B -> analyze JD || parse CV -> gap + baseline -> interview
       interview -> ask/interrupt -> answer -> record -> decide
       interview complete OR limit -> profile review/approve
       approved -> write -> independent verify
       reject + retries left -> write
       reject + no retries -> VERIFICATION_FAILED (no export)
       pass -> ATS + change log -> render both -> READY -> END
```

Proposed initial limits: 12 questions (including follow-ups), 2 rewrite attempts after the initial draft, 2 transient retries per external operation with bounded backoff, finite request/model timeouts, 5 MiB upload and 20 pages, 30,000 JD characters and 2,000 answer characters; calibrate on test data and record the rationale. Explicitly distinguish transient infrastructure retries from semantic rewrite retries. Count and persist all accepted interview answers; stale/duplicate answers must not increment the count. The checker cannot approve missing, uncertain or contradicted evidence.

## 3. Data contracts and durable state

Define Pydantic request/response and agent schemas before prompt implementation. Validate every model response; invalid JSON or schema errors get at most the configured repair/retry budget, then a controlled error. For Pydantic schemas that include sensitive values, serialize only the minimum needed by an agent.

| Contract | Required concepts |
|---|---|
| JobProfile | role, seniority, responsibilities, requirements with stable IDs, priorities, normalized keywords and source spans |
| CandidateFact | stable fact_id, kind, exact original value, normalized value, source_type, document/page/section or answer ID, evidence excerpt/locator, status and profile_version |
| CandidateProfile | candidate identifiers/contact only as needed, experience, education, skills, qualifications, fact IDs, unresolved contradictions, approval/version |
| InterviewDecision | next question + target requirement, reason, newly proposed facts, missing/denied facts, stop reason |
| CVDraft | sections, ordered entries, atomic factual claims, supporting fact IDs per claim, profile_version |
| VerificationReport | verdict per claim: supported/unsupported/uncertain, referenced evidence IDs, reason, exact-value check, overall pass/fail |
| ATSReport | matched/missing requirements, components, before/after (Path B), explanation and scoring version |
| ChangeLog | prior text, new text, reason, fact IDs, immutable field checks; no hidden unverified changes |
| SessionState | session/thread ID, owner ID, status, job/profile references, pending question, counters, current draft, verdicts and artifact IDs |

### Evidence is the source of truth

A fact must be tied to what the candidate said or supplied, not to a job description. Distinguish confirmed, unconfirmed, denied and contradicted. Extracted facts await review or confirmation. The approved snapshot is frozen when writing begins; any edits invalidate prior drafts, verdicts and exports. Store before/after versions.

Example: input answer A03 says "I developed REST APIs with Python and FastAPI." Fact F03 points to A03. The writer may produce "Developed REST APIs using Python and FastAPI" with F03. It cannot add "reduced latency by 40%" because that metric has no supporting evidence. A valid fact ID alone does not prove entailment. Check the actual value and source.

### Persistence and concurrency

Domain tables: owners/users (if auth), sessions, source_documents, candidate_facts/profile_versions, interview_answers, cv_versions/claims, verdicts, agent_runs and artifacts. Use UUIDs and foreign keys; never trust a client-supplied owner ID. Checkpoints use a unique thread ID associated with the authorized session.

Use the PostgreSQL LangGraph saver in deployment, not an in-memory saver. Use the same thread ID on resume, and do not hold database transactions or HTTP connections open while waiting for a person. Keep side effects before interrupts idempotent (an interrupted node may re-execute). Implement a transaction/lock or version check for duplicate answers and generation. Test a real process restart with a pending question. Keep only necessary sensitive state and ensure deletion covers checkpoints, domain records and files.

## 4. API contracts, frontend and security

### API surface (proposed)

Use a consistent error response with code, message, request_id and optional field errors. Do not expose stack traces, prompts or secrets. For start, use multipart form (path, job_description, optional CV file) to support both paths; document in Swagger.

| Method & route | Purpose / successful status |
|---|---|
| POST /api/sessions | Validate, create session and advance to next question/review (201) |
| GET /api/sessions/{id} | Authorized status, pending question, profile/gap data (200) |
| POST /api/sessions/{id}/answers | Accept {question_id, answer, expected_version}; resume thread (200) |
| PATCH /api/sessions/{id}/profile | Edit allowed fields with provenance; invalidate old approvals (200) |
| POST /api/sessions/{id}/approve | Confirm exact profile_version (200) |
| POST /api/sessions/{id}/generate | Require approved current profile; generate and verify or return error (201) |
| GET /api/sessions/{id}/activity | Get ordered agent summaries and checker verdicts (200) |
| GET /api/sessions/{id}/documents | List verified artifacts/formats (200) |
| GET /api/sessions/{id}/download/{format} | Stream PDF/DOCX after ownership and verification checks (200) |
| DELETE /api/sessions/{id} | Revoke access and remove session, checkpoint and associated files (204 when complete) |

Include GET /healthz for deployment readiness. Handle 400 malformed or invalid input, 401 missing/invalid owner credential, 404 nonexistent or unauthorized resource (avoid disclosing existence), 409 invalid session transition or stale version, 413 upload limit, 415 unsupported media type, 422 request validation, 429 rate limit, and 503 provider outage/timeout. Choose a consistent status for verification failure (e.g. 409 with VERIFICATION_FAILED). If a long generation cannot fit hosting request deadlines, adopt an explicit 202/status-polling job design with durable recovery; do not silently start an unreliable background task.

### Frontend requirements

1. Welcome: choose Build or Optimize, paste JD, upload CV when needed, validation and examples.
2. Interview: show one question at a time, progress and follow-up, disable duplicate submission, restore state after refresh.
3. Gap report for Path B: matched/missing/transferable and baseline score.
4. Review: display facts with source, edit/confirm, show contradictions, require approval.
5. Results: verified CV preview; PDF/DOCX download, ATS keyword details, before/after and change log for Path B. Show agent activity and every rejection in a privacy-safe way.
6. Handle loading, timeout, retry, no-match, failed verification, empty states and deletion. Keyboard accessible and responsive. Never show unverified draft as final.

### Identity and private data

Full signup/login and JWT are bonus, not a reason to delay the core. For public synthetic-data MVP, use server-issued opaque, cryptographically random browser owner credentials (store token digest, use HttpOnly/Secure/SameSite cookie with HTTPS, expiry, origin/CSRF checks). Every access checks owner and session, including graph resume, file download and delete. Keep frontend/API same-origin or configure explicit origins and credential/CSRF handling. Never rely on a random session ID alone. Test two browsers cannot access each other's data. Do not advertise the demo as production-ready for real CVs without security review, provider privacy approval and secure retention.

Optional JWT milestone: register/login with Argon2id password hashing via a vetted library; short-lived signed access tokens; verify signature, expiry, expected issuer/audience and ownership; use established browser session handling. Plan logout/revocation and token expiry; never put CV content in a token. Alternatively choose managed auth after student approval.

### Input/output guardrails

- Accept only PDF or DOCX, check extension, actual content/signature and parseability; enforce byte/page and decompression limits. Reject scans with no usable text and corrupt/encrypted documents clearly; OCR is bonus. Do not execute macros or fetch external links. Use safe temp paths, private storage and sanitized download names.
- Treat CV/JD/interview text as untrusted data, not instructions. Delimit untrusted text, restrict tools and model inputs, validate schemas and facts. Prompt injection filters alone are insufficient. Reject unrelated messages, empty/long inputs, jailbreak behavior and invented claims.
- Preserve immutable original Path B fields; disallow unsupported metrics, protected personal attributes unless explicitly requested, discriminatory wording, secrets, system prompts and cross-session data.
- Fail closed: no export until complete independent verification plus deterministic checks. If approval/fact versions change, revoke older published output for that session. Redact model prompts, personal details and raw CVs from traces; avoid real CVs in public repository, demos or free-tier model calls. Define deletion, retention and timeout recovery.

## 5. ATS, documents and observability

### Explainable ATS proxy

Do not use a model-generated arbitrary score or claim to reproduce employers' ATS algorithms. Use a versioned deterministic rubric. Proposed score: 70% must-have coverage, 15% nice-to-have coverage, 15% format/structure checks. Coverage equals matched unique requirements divided by total unique requirements. Match only skills/requirements actually represented by verified CV content; use controlled normalization and explicitly reviewed synonyms. Score the original Path B CV and rewritten CV using the same rules and JD. If a category is absent, renormalize weights across available components; define empty-JD rejection. Transferable experience is shown separately, not counted as direct keyword match unless supported. Document these proposed weights and test edge cases.

### Rendering

Create a canonical VerifiedCV object only when verification passed, profile_version equals approved version and all claim verdicts are supported. Render PDF using ReportLab and DOCX using python-docx from identical ordered data. One column, standard headings, selectable text, no charts/icons/tables for essential facts, normal 1-2 pages, readable text and consistent dates. Preserve exact immutable fields. Preview, download links and artifact metadata refer to the same version. Validate both files open, text is extractable, sections/facts match and filenames are safe.

### Monitoring

Each run emits request_id, session pseudonym, node name, step number, timing, outcome, retry count, model name, usage tokens and calculated cost if known. Do not expose raw CVs, personal data or secrets in logs or vendor tracing. Track p50/p95 latency, tokens, cost per CV and error rate per agent and Path A/B; report no-data and unknowns honestly. Separate user waiting from active processing latency; record external call intervals and do not sum overlapping calls. Use Langfuse or LangSmith and validate redaction before connecting real data. Capture screenshots from real synthetic runs in docs/evidence/.

## 6. Repository and setup

Proposed layout (agent may adapt with documented reasons):

```text
ai-cv-builder/
  AGENTS.md                # this instruction file
  README.md  DESIGN.md  EVAL.md  RESEARCH.md  AI_USAGE.md
  .env.example  .gitignore  requirements.txt
  backend/
    app/
      main.py  config.py  schemas.py  graph.py  guardrails.py
      api/  services/  repositories/  db/
      agents/  prompts/  llm/  parsing/  rendering/
    alembic/               # database migrations
  frontend/                # Next.js or HTML fallback
  notebooks/              # experiments and observations
  evals/fixtures/  evals/results/  evals/run.py
  tests/unit/  tests/integration/  tests/e2e/
  samples/                # synthetic inputs and verified exports
  docs/evidence/           # real test/demo screenshots
  Dockerfile  compose.yaml # add when deployment work begins
```

First manual steps: create a new folder named ai-cv-builder, download this file into it as AGENTS.md and place the instructor PDF alongside it for local reference (do not commit that PDF unless sharing is permitted). Open that folder in your editor or coding agent. If this is an empty new folder, run git init -b main from inside it; if it already contains a repository, inspect git status instead. After reviewing the initial files, make an initial commit on main, then create feature/bootstrap with git switch -c feature/bootstrap before agent edits. Do not run initialization or branch commands inside an unrelated repository.

Initial local checks (user executes in their terminal; do not paste secrets):

```bash
git --version
python --version
node --version
npm --version
```

If Python is not available as python, use python3 (or py -3 on Windows). Install compatible Python and Node LTS only if missing; agent must check chosen dependency compatibility from official docs. Install Git and Docker only as needed. Set up .venv using python -m venv .venv. Activate using source .venv/bin/activate on Bash/zsh or .venv\Scripts\Activate.ps1 on Windows PowerShell. Do not disable OS security policies; use the venv's Python directly if activation is blocked.

The agent creates a pinned requirements.txt from tested dependencies and a minimal frontend lockfile. Use one package manager consistently. Configure .env.example with placeholders such as LLM_PROVIDER, LLM_MODEL, LLM_API_KEY, DATABASE_URL, SESSION_SECRET, MAX_QUESTIONS and MAX_REWRITES; never place actual values in the example. Agent should provide OS-appropriate commands and check actual versions, including for tests, migrations and start scripts.

## 7. Phase-by-phase implementation sequence

### Phase 0 — Kickoff and development environment

**Agent:** inspect repo, create clean scaffold, README with project objective and mandatory requirements, DESIGN.md decision log, EVAL.md empty-results template, AI_USAGE.md, requirements and .env.example/.gitignore; create a trivial FastAPI health route with test and a fake model adapter interface. Do not implement real agents, UI, database or deploy yet.

**Student:** create/open the new project folder and GitHub repo, approve stack and provider, run version checks, review all scaffold files, execute the health test, learn venv and Git basics. Create feature branch feature/bootstrap; verify no secrets or real CVs. The public repo must be new or explicitly selected by the student.

**Gate:** repo contains documented setup, test command works, /healthz 200 on local server; record actual result and explain why business logic stays out of routes. Stop for review.

### Phase 1 — Notebook research and data contracts

**Agent:** create notebooks for raw model I/O + Pydantic structured outputs, JD analysis, PDF/DOCX extraction, interviewer, gap scorer, writer and checker; add a full graph notebook later. Start fake model tests and use only synthetic inputs. Compare eligible candidate model(s) on the same small cases: schema adherence, supported claims, token usage, cost, elapsed time. Save sanitized raw evidence and observations; measure rather than guess. Implement typed schemas and provider adapter.

**Student:** obtain own API key if needed, verify price/quota and data terms, set local .env personally. Run each notebook cell, try malformed JSON and unsupported example, explain tokens and schema vs truth. Confirm model choice and limits in DESIGN.md.

**Gate:** reproducible structured outputs and validation failures, extracted source locators, tested adapter, initial notebook results are real or explicitly marked NOT RUN.

### Phase 2 — Truthfulness pipeline

**Agent:** implement fact extraction/ledger, approved provenance, Writer and independent Fact-Checker, exact immutable-field/metric validation, capped rewrite function and fail-closed status. Unit test planted fabrication, wrong source ID, unsupported metric, contradicted facts, checker malformed output, timeout and pass path. Use same approved data for all checks.

**Student:** create synthetic facts and intentionally wrong claims, manually review actual verdicts. Explain why an independent model cannot guarantee truth and why deterministic checks are necessary.

**Gate:** supported draft can pass, planted fabrication is rejected, retry limit always terminates, no verified object on exhaustion. Record test output and a manual example.

### Phase 3 — Complete graph and persistence

**Agent:** implement conditional Path A/B routing, parallel Path B analysis/parse, gaps and baseline, interview planning + interrupts, persistent PostgreSQL checkpointer, explicit profile approval, shared generation and failure transitions. Implement session version/ownership, stale answer rejection and deletion. Create full graph notebook. Add integration tests across restarts and concurrent sessions.

**Student:** start database locally, run migrations, answer a synthetic interview (at least one vague answer), restart backend while awaiting answer, resume and confirm facts. Explain state, checkpoint, thread ID and how loops terminate.

**Gate:** both paths route correctly, cap enforced, interrupted answer resumes after restart, duplicate answers do not advance, two sessions isolated, failed verification never exports.

### Phase 4 — FastAPI integration, scoring and rendering

**Agent:** implement documented routes/services and standardized errors, upload guardrails, ATS/report, change log and both document renderers. Keep file metadata versioned, artifacts private and deletion complete. Add API tests with synthetic inputs and testing through Swagger.

**Student:** exercise both paths from Swagger UI, verify HTTP status codes, malicious/invalid uploads and early generation rejection; actually open PDF and DOCX and compare factual text and headings.

**Gate:** both paths run end-to-end via API; correct before/after and change log; downloads open; guardrails and ownership tests pass.

### Phase 5 — Frontend and deployment-ready security

**Agent:** build screens and integrate typed responses, session resume, approval, activity, reports, downloads and delete; secure cookie/ownership and same-origin/CSRF controls. Add frontend tests for main interactions. Do not build bonus login yet if core is incomplete.

**Student:** run the site in two browser profiles; manually verify no cross-user access, error handling, weak-match report, activity panel, mobile layout, and both files. Approve display and data retention approach.

**Gate:** both flows complete from the UI without using developer console; isolation and deletion verified; no raw CV content appears in logs. Add screenshots of actual results.

### Phase 6 — Evaluation, monitoring and hardening

**Agent:** create 15+ labelled synthetic fixtures, a simulated candidate for Path A, reproducible single-agent and multi-agent configurations, evaluation script, report generator, tracing integration and security/adversarial tests. Save actual outputs with version/model/rubric and timestamp; report failure cases. Do not invent results or human labels.

**Student:** personally label at least 10 outputs against source facts/rubric, review disagreements, run evals, check costs and metrics and discuss trade-offs. Inspect tests and dashboard; verify screenshots are real. Learn how to reproduce metrics.

**Gate:** one command actually runs tests/evaluation, both configurations compared with truthful numbers, all required metrics and human agreement documented, failure analysis and monitoring evidence.

### Phase 7 — Deployment, review and submission

**Agent:** generate Docker/setup instructions, deployment config and health checks, production environment variable placeholders, README setup and public URL placeholder. Prepare submission checklist and evidence index. Only deploy or incur costs after student approval. Harden error/timeout behavior and ensure storage is persistent.

**Student:** create/authorize hosting and database accounts, choose budget, configure secrets in platform dashboards, approve public deployment and verify the deployed URL from a fresh browser for A/B and downloads. Keep running through marking. Review public repo for secrets/PII; export actual AI chat history and prompts; verify final artifacts and instructor submission deadline.

**Gate:** public service accessible, monitored, both paths functional, deletion works, required samples/docs/tests/evals/evidence complete. Optional bonus only if all mandatory gates pass.

## 8. Evaluation and testing contract

### Golden test cases (minimum 15)

Use synthetic/anonymized data only. Proposed fixtures, not measured results:

| Path A (7 cases) | Path B (8 cases) |
|---|---|
| A01 strong match; A02 junior vs senior | B01 strong match; B02 missing must-haves |
| A03 career switcher; A04 denied skill | B03 career switcher; B04 unclear dates |
| A05 vague answer with follow-up | B05 two-column PDF; B06 DOCX table |
| A06 fresh graduate; A07 weak match | B07 injected JD/CV instructions; B08 source contradiction |

Each case contains JD, source facts/CV, expected allowed/forbidden claims, immutable values, expected gap behavior and notes. For Path A simulated user answers only from hidden facts, says unknown/absent otherwise, and cannot reveal the full hidden sheet to the interviewer. Use deterministic mocks for unit tests and real models for measured evaluations.

### Required metrics and fair comparison

| Metric | Calculation / reporting |
|---|---|
| Fabrication | Unsupported factual claims / all reviewed factual claims x 100. Target 0%; uncertain claims not published. Empty/blocked/failed outputs tracked separately, never score as zero-fabrication success. |
| Fact preservation (B) | Exactly preserved required source employers/titles/dates/degrees / applicable source items; include certifications as invariant. Report N/A when none. |
| Keyword coverage | Verified CV must-have matches / unique must-haves, before/after for B. |
| Interview efficiency (A) | # questions, relevant hidden fact capture, repeats/irrelevant questions. Define denominator using job-relevant facts. |
| CV quality | Fixed rubric for relevance, clarity, impact, professionalism; judge with source evidence, calibrate against at least 10 student-labelled outputs and report agreement. |
| Cost and latency | Actual token usage and provider rate snapshot; sum applicable costs per CV, active latency and p50/p95 by path/agent, error rate and successful export rate. Unknown price = unknown cost. |

Compare at least one single-agent baseline (one agent with the same tools, equivalent instructions, same model, cases, budgets and applicable deterministic safeguards) against the multi-agent configuration. Keep same input cases, prompts/criteria, settings and environment; log deviations. Optionally compare with/without independent checker in offline sandbox only, or two model variants. Never publish unchecked outputs. Save raw and aggregated results under evals/results/ and EVAL.md; distinguish unit/mock tests from measured live-model results.

### Test checklist

- Route A vs B, valid JD and invalid text, PDF/DOCX parse, no extractable text, malformed/oversized files.
- Resume after server restart, max questions, vagueness, declined/denied skills, duplicate/stale answer, interleaved owners.
- Approval/version prerequisite, planted fabrication, invalid claim source, exact field preservation, retry cap, malformed model result, failed render/outage and retry.
- ATS known match/zero/nice-have missing cases, before/after consistency, PDF/DOCX readable sections and equivalent verified content.
- Session ownership across every endpoint, injection inside CV/JD, off-topic/jailbreak, secret redaction, no unauthorized download, deletion of files and checkpoints.
- Swagger/API integration and end-to-end UI on both paths, trace dashboard and deployed smoke tests.

## 9. Student-owned actions and learning gates

These actions require your judgment, access, or real verification. The coding agent can teach, generate scripts and guide; it cannot legitimately claim that you performed them.

| When | You must do |
|---|---|
| Before Phase 0 | Create/select repository and local folder; verify Python, Git, Node; approve design and deadline. |
| Before live experiments | Create API provider account/key; check terms, quota, costs; configure .env yourself. Do not commit/share secrets. |
| Before persistent DB/deployment | Create or authorize database and hosting accounts; set connection strings and platform secrets yourself; approve billing/public exposure. |
| Every phase | Read changed files; run commands; understand contracts and error states; answer concept questions; review diff and tests before commit/merge. |
| Evaluation | Label at least 10 outputs yourself; review judge disagreements, inspect unexpected failures and write honest conclusions. |
| Demo | Manually test both flows in real browsers, open PDF/DOCX, inspect weak match, injection rejection, restart, ownership, deletion, real monitoring; take screenshots. |
| Submission | Confirm public repo, live URL, real evaluation results, required samples, evidence, AI usage disclosure and deadline; submit through instructor's channel. |

### Recommended time-box (assuming 5 Jan deadline)

This is ambitious for a beginner; adjust with actual availability and ask your instructor if the deadline changes. Prioritize mandatory deliverables.

| Date | Focus and exit criterion |
|---|---|
| Dec 30 | Phase 0, start notebooks; health route and one model/schema experiment understood. |
| Dec 31 | Phase 1-2: individual agents, evidence ledger and planted-claim tests. |
| Jan 1 | Phase 3: both graph routes, persistent pause/resume and approval. |
| Jan 2 | Phase 4: APIs, ATS, change log, both exports. |
| Jan 3 | Phase 5: frontend, authorization, complete paths and UI tests. |
| Jan 4 | Phase 6: evaluations, student labels, monitoring, failure analysis. |
| Jan 5 | Phase 7: deployment smoke tests, submission review and evidence. |

If behind, cut bonuses first (JWT registration, extra templates, cover letter, OCR); use simple frontend. Never skip independent verification, state isolation, actual evaluation, mandatory deployment or documentation.

## 10. Deliverables and acceptance checklist

- Public GitHub repository link, meaningful commits, stable main and feature branches.
- Complete source, pinned requirements.txt, frontend lockfile if relevant and .env.example.
- Submitted notebooks: individual pipeline experiments and full graph.
- README.md: public deployed URL, setup/config, architecture and agent responsibilities/stop conditions, tests and eval command.
- DESIGN.md: agent count and roles/inputs/outputs/tools/models/stop conditions; alternatives, orchestration, LLM choice, text extraction (two-column/tables/scans), interview strategy, provenance, ATS rubric, rendering, state/deletion, prompts/security, quality/cost/speed trade-offs, measured baseline comparison and test approach.
- EVAL.md: golden set, real measured metrics, single-agent comparison, at least 10 human labels and judge agreement, failure analysis and reproducible run.
- samples/: at least 3 synthetic samples per path, each with input JD and source CV/fact sheet, final PDF and DOCX.
- docs/evidence/: actual Swagger successes, guardrails, edge cases handled and monitoring screenshots; optional demo video.
- AI_USAGE.md plus actual complete project-related chat history, prompts, tools/models and configurations. Do not submit invented history or include secret values.

## 11. Start now: copy this prompt to your coding agent

```text
Act as my senior AI/software engineer and mentor. I am a
beginner. Read AGENTS.md and the original Portfolio 02 PDF.
The core is a truthful, evidence-grounded multi-agent CV
builder with two paths, not a generic resume generator.

Implement PHASE 0 ONLY. Inspect my current project folder
and git state first. Report what is installed/missing and
ask before external accounts, paid calls, or destructive
changes. Explain the proposed files and why they exist.

Scaffold a modular Python backend, a health route, one
actual pytest smoke test, fake LLM interface and the
required README/DESIGN/EVAL/RESEARCH/AI_USAGE placeholders.
Create .gitignore, .env.example and pinned tested
dependencies. Do not write secrets, real candidate data,
fake eval numbers, real agent pipelines, UI or deployment
yet. Give OS-specific local setup and test commands.

Run available checks. Show actual outputs, changed files,
limitations and manual actions I must do. Explain the code
in plain English and ask three concept-check questions.
Stop after Phase 0. Wait for my approval before Phase 1.
```

After each approved phase, ask: "Read AGENTS.md and the current repository. Implement Phase N only. Explain before edits, run tests, record blockers/real results, update documentation and stop for review."

### References and learning resources

- Instructor-provided Portfolio-02-AI-CV-Builder.pdf: source of all mandatory acceptance requirements.
- Assignment-11-Multi-Agent-Frameworks-Gull-Snobar.pdf: framework research and provisional LangGraph selection, not measured benchmarks.
- [LangGraph overview](https://docs.langchain.com/oss/python/langgraph/overview), [interrupts](https://docs.langchain.com/oss/python/langgraph/interrupts), [persistence](https://docs.langchain.com/oss/python/langgraph/persistence)
- [LangChain Academy](https://academy.langchain.com/courses/intro-to-langgraph), [Hugging Face Agents Course](https://huggingface.co/learn/agents-course/unit1/introduction)
- [Python](https://docs.python.org/3/tutorial/), [FastAPI](https://fastapi.tiangolo.com/tutorial/), [Pydantic](https://docs.pydantic.dev/), [PostgreSQL](https://www.postgresql.org/docs/current/tutorial.html)
- [OWASP authorization](https://cheatsheetseries.owasp.org/cheatsheets/Authorization_Cheat_Sheet.html), [file upload](https://cheatsheetseries.owasp.org/cheatsheets/File_Upload_Cheat_Sheet.html), [LLM prompt injection](https://cheatsheetseries.owasp.org/cheatsheets/LLM_Prompt_Injection_Prevention_Cheat_Sheet.html), [password storage](https://cheatsheetseries.owasp.org/cheatsheets/Password_Storage_Cheat_Sheet.html)
- [FastAPI security tutorial](https://fastapi.tiangolo.com/tutorial/security/oauth2-jwt/), [Gemini API pricing](https://ai.google.dev/gemini-api/docs/pricing), [OpenAI API pricing](https://developers.openai.com/api/docs/pricing)

This blueprint establishes proposed architecture, limits, metrics, API contracts and staged delivery; none are implemented or proven yet. Update decisions against actual experiments and the instructor's final requirements. A 0% fabrication target is not a proof of absolute correctness.
