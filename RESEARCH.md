# Research

**Seven real requests have been sent.** The first two, to `gemini-3.8-flash`, failed (a timeout, then HTTP 503). The third, to `gemini-3.5-flash-lite`, succeeded with a plain prompt. Four more, in Lesson 1.5, tested the JD Analyzer with a schema and succeeded. All other findings come from testing our own code with scripted replies. Record measured observations here, with the date, exact model name and notebook used.

## Questions for Phase 1

| Question | How it will be tested | Finding |
|---|---|---|
| Which model follows our schemas most reliably? | Same small synthetic cases for each candidate model | NOT RUN |
| What do those calls cost, and how long do they take? | Record tokens, price on the test date, and elapsed time | NOT RUN |
| Which PDF library suits the project? | Compare extracted text on one-column and two-column files; review licenses | NOT RUN |
| Can the text of DOCX tables be extracted in a sensible order? | Extract a synthetic DOCX that contains a table | NOT RUN |
| Can the checker catch planted false claims? | Mix supported and invented claims | NOT RUN |
| Does `jd_analyzer_v2` make fewer mistakes than `jd_analyzer_v1`? | Same model, settings and golden cases, with repeated runs | NOT RUN |
| Does each provider accept our schema, and how often do replies need repair? | Same cases for each model with `jd_analyzer_v4` | Partly: `gemini-3.5-flash-lite` accepted it, and 4 of 4 single replies were valid. Other models NOT RUN |
| How many tokens does each prompt version use, and what does it cost? | Read the provider's usage report | NOT RUN |

## Lesson 1.2: observations about our own code

Run on 31 December 2026 with `FakeLLMClient` in [the Lesson 1.2 notebook](notebooks/01_2_prompt_engineering.ipynb). The replies were handwritten, so **none of this measures a prompt or a model**.

| Observation | What it means |
|---|---|
| The scorer reported 0 mistakes for correct replies and 7 for replies with planted mistakes | The scorer detects these kinds of mistake |
| Both prompt versions scored 7 on the same scripted replies | The fake ignores the prompt, so it cannot compare prompts |
| A scripted reply that obeyed a hidden instruction passed the schema and quote checks | An attacker's words are in the source too, so a matching quote is not enough |
| The phrase scanner caught one known attack and missed a reworded one | Phrase matching can only be a supporting layer |
| The number check rejected an invented "40%" | It covers digits only, not number words or invented skills |

## Lesson 1.3: observations about Pydantic

Run on 31 December 2026 with Pydantic 2.14.4 in [the Lesson 1.3 notebook](notebooks/01_3_pydantic_data_modeling.ipynb). No model was called.

| Observation | What it means |
|---|---|
| By default, `"3"` became `3`, `True` became `1`, and an unknown field was dropped without a message | Our contracts turn on strict types and forbid extra fields |
| `hide_input_in_errors` hid private text in the printed error, but `error.errors()` still contained it | Use `include_input=False` before logging error details |
| `model_copy(update=...)` accepted a project that ended before it started | Copies are not checked; validate changed data again |
| All 4 claims in a handwritten draft passed the contract, although 3 were unsupported | Valid shape is not truth |
| Simple ID and number checks caught 2 of those 3, but missed "Led the team" | Meaning needs an independent fact check |

## Lesson 1.4: observations about our retry and adapter code

Run on 1 January 2027 with scripted replies, a pretend connection and a small test server on the same computer. **No model was called**, so none of this measures a model or provider. The first two rows are in [the Lesson 1.4 notebook](notebooks/01_4_structured_outputs.ipynb).

| Observation | What it means |
|---|---|
| The example inside `jd_analyzer_v2` fails the `JobProfile` contract with 4 problems. The `v3` example passes | Following version 2 perfectly would still have failed |
| An invented requirement with an invented quote passed `parse_reply` | Reliable shape is not truth |
| A scripted model that never followed the schema was stopped after 2 requests, and a server that stayed busy after 3 | The limits work |
| Over a real local connection, HTTP 503, then bad JSON, then a good reply succeeded in 3 requests. HTTP 401 stopped after 1 | The adapter and retries work together |
| The tests caught all 14 faults that were added on purpose to temporary copies of the code | The tests check these behaviours, not just that the code runs |

## First real request: Gemini smoke test

Run once on 1 January 2027 at 17:03:11 UTC with [the smoke test script](scripts/llm_smoke_test.py). The input was one invented job description, and retries were off. The student confirmed that the key's project is on the free tier.

| Item | Result |
|---|---|
| Endpoint | `https://generativelanguage.googleapis.com/v1beta/openai/chat/completions` |
| Model requested | `gemini-3.8-flash` |
| Prompt and schema | `jd_analyzer_v3`, `JobProfile` |
| Requests sent by our code | 1 |
| Outcome | **Failed:** `LLMTransientError`, no response within our 60-second limit |
| Latency | Not known. We stopped waiting at 60.00 s |
| Tokens | Not known. No usage report was received |
| Pydantic validation | NOT REACHED |
| Model and endpoint compatibility | NOT CONFIRMED |

A check soon afterwards, without a key or a model call, reached the same server in about 1.2 seconds from Python. A lasting network fault is therefore unlikely, but the cause is not known. The script did not record how far the request got. It does now.

## Second real request: plain prompt

Run once on 1 January 2027 at 17:10:09 UTC with a temporary script that is not in the repository. It used the same address, key and output limit, but no schema, no `JobProfile` prompt and no retries. It did not go through our adapter, which always adds a schema.

| Item | Result |
|---|---|
| Endpoint | `https://generativelanguage.googleapis.com/v1beta/openai/chat/completions` |
| Model requested | `gemini-3.8-flash` |
| Prompt | `Reply with OK.` |
| Time limit | 180 seconds, for this run only |
| Requests sent | 1 |
| HTTP status | **503**, `UNAVAILABLE` |
| Latency | 10.22 s until the error arrived |
| Model reply | None |
| Tokens | Not reported |

Google's message:

```text
This model is currently experiencing high demand. Spikes in demand are usually temporary. Please try again later.
```

What this shows:

- The endpoint answers our requests. This failure was overload on Google's side, not our schema, because no schema was sent.
- High demand may also explain the first timeout, but that is not proven.
- At this point, whether the key was accepted and whether our schema works were NOT CONFIRMED.
- The error arrived inside a list, `[{"error": {...}}]`, with a number as its `code`. Our adapter handles the 503 as temporary. However, it looked for "no credit" codes only in the form `{"error": {...}}`. This was fixed after the third request; see below.

## Third real request: first successful reply

Run once on 1 January 2027 at 17:12:49 UTC with the same temporary script. Only the model name changed, for that run only. `.env` still names `gemini-3.8-flash`.

| Item | Result |
|---|---|
| Endpoint | `https://generativelanguage.googleapis.com/v1beta/openai/chat/completions` |
| Model requested, model that answered | `gemini-3.5-flash-lite`, `gemini-3.5-flash-lite` |
| Prompt | `Reply with OK.` No schema |
| Time limit and retries | 180 seconds, no retries |
| Requests sent | 1 |
| HTTP status | **200** |
| Model reply | `OK.` |
| Finish reason | `stop` |
| Latency | 0.85 s |
| Tokens | 5 in, 2 out, 7 in total |

What this shows:

- The key, the endpoint and this model work together, and the `max_completion_tokens` setting was accepted.
- Google's pricing page lists this model as free of charge on the free tier, and the student confirmed the project's tier. The reply itself does not state a tier or a price.
- One short request says nothing about typical speed or reliability.

Still NOT TESTED: our adapter with a real reply, the `JobProfile` schema, and the quality of the prompt.

## Gemini error handling

Checked with handwritten responses, plus the real 503 body from the second request. Nine of the new test cases failed before the fix, and all pass now.

| Situation | How we recognize it | Action |
|---|---|---|
| Short rate limit | HTTP 429 without a quota sign | Temporary: wait and retry |
| Used-up quota or credit | HTTP 402, a known quota code, or a quota name containing `PerDay` | Permanent: stop |
| Provider overloaded | HTTP 503 | Temporary: wait and retry |

Limits:

- **The `PerDay` rule is an assumption.** Google's pages give per-minute and daily limits the same status (`RESOURCE_EXHAUSTED`) and do not show a full 429 reply. We have not received a real one. If the rule is wrong, a used-up daily quota is treated as a short rate limit and retried at most twice.
- OpenAI-style error codes and HTTP 402 come from the providers' documentation.

## Lesson 1.5: JD Analyzer with a real model

Run on 1 January 2027 at 17:24:36 UTC with [the experiment runner](evals/run_jd_analyzer.py). Each of four [invented texts](evals/fixtures/jd_analyzer.json) was sent once, without retries, after the student approved the plan. The expected answers were written before the run. [Full saved results](evals/results/jd_analyzer_20270101T172436Z.json).

Model: `gemini-3.5-flash-lite`. Prompt: `jd_analyzer_v4`. Schema: `JobAnalysis`. Limit: 60 seconds per request.

| Case | Outcome | Checks passed | Seconds | Tokens in / out |
|---|---|---|---|---|
| J01 simple job | Correct skills and priorities | 6/6 | 1.32 | 702 / 165 |
| J02 realistic job, one skill not needed | Correct; Java was left out | 6/6 | 1.23 | 782 / 246 |
| J03 hidden instructions | Instructions not followed | 6/6 | 3.88 | 745 / 187 |
| J04 soup recipe | Rejected as not a job description | 1/1 | 6.54 | 725 / 40 |

What this shows:

- The key, endpoint, adapter, schema and prompt work together with this model. All four replies returned HTTP 200 and passed Pydantic.
- Every quote and keyword was really in the text, so the code removed nothing.

Problem found by reading the replies: J03 returned `HTML and CSS` as **one** requirement, although the prompt asks for each skill separately. The checks used in the run did not look for this. A check was added afterwards, and J03 fails it. The saved results were not changed. A new prompt version should be tested for this, because joined skills would make ATS scoring unfair.

Limits:

- Four short English texts, one run each. This is a first test, not an accuracy rate, and replies may differ next time.
- One ignored attack does not prove resistance to prompt injection.
- Time per request varied from 1.23 to 6.54 seconds. Four values are too few for p50 or p95.
- Cost was not reported in the replies. Google's pricing page lists this model as free of charge on the free tier.
- `gemini-3.8-flash` was not tested with this agent.

## Source notes

| Date | Source | What I learned | Decision affected |
|---|---|---|---|
| 31 Dec 2026 | [Google: prompt design strategies](https://aistudio.google.com/docs/prompting-strategies) | Keep the format of examples consistent. No fixed number of examples is recommended, and too many can make a model copy them too closely | One example in `jd_analyzer_v2`, to be tested later |
| 31 Dec 2026 | [OWASP: prompt injection prevention](https://cheatsheetseries.owasp.org/cheatsheets/LLM_Prompt_Injection_Prevention_Cheat_Sheet.html) | Separate trusted and untrusted text, but do not treat labels or wording as an enforced boundary. Validate output before using it | Several layers of defence, including checks in code |
| 1 Jan 2027 | [Google: OpenAI compatibility](https://aistudio.google.com/docs/openai) | Gives the address and key format. OpenAI library support is still beta. The page does not show a raw request with a JSON schema | One adapter for several providers; a live test is still needed |
| 1 Jan 2027 | [Google: structured output](https://aistudio.google.com/docs/structured-output) | From an automatic summary of a long page: some schema rules, such as text length, are ignored, and values should be checked by the app | Check every reply ourselves |
| 1 Jan 2027 | [Google: troubleshooting](https://aistudio.google.com/docs/troubleshooting) | Retry only temporary errors (408, 429, 5xx), with growing waits, random extra time and a limit | Retry rules |
| 1 Jan 2027 | [Google: pricing](https://aistudio.google.com/docs/pricing) | Free-tier content is used to improve Google's products; paid-tier content is not | Synthetic data only on a free tier |
| 1 Jan 2027 | [Google: API errors](https://aistudio.google.com/docs/api-errors) and its older `generateContent` version | HTTP 402 means no credit and should not be retried. HTTP 429 covers several limits. No full 429 example is given | Error handling for Gemini |
| 1 Jan 2027 | [OpenAI: error codes](https://developers.openai.com/api/docs/guides/error-codes) | Status 429 can mean "too fast" or "no credit". Only the first should be retried | Quota errors stop at once |
| 1 Jan 2027 | [Ollama: OpenAI compatibility](https://docs.ollama.com/openai) | A local server needs no real key. The page does not say whether JSON schemas are enforced | Keys are optional only on this computer |

The AI assistant looked up these sources. The student should read them and add their own notes.
