# Research

**No real model has been called yet.** The only findings so far come from testing our own code with scripted replies. Record measured observations here, with the date, exact model name and notebook used.

## Questions for Phase 1

| Question | How it will be tested | Finding |
|---|---|---|
| Which model follows our schemas most reliably? | Same small synthetic cases for each candidate model | NOT RUN |
| What do those calls cost, and how long do they take? | Record tokens, price on the test date, and elapsed time | NOT RUN |
| Which PDF library suits the project? | Compare extracted text on one-column and two-column files; review licenses | NOT RUN |
| Can the text of DOCX tables be extracted in a sensible order? | Extract a synthetic DOCX that contains a table | NOT RUN |
| Can the checker catch planted false claims? | Mix supported and invented claims | NOT RUN |
| Does `jd_analyzer_v2` make fewer mistakes than `jd_analyzer_v1`? | Same model, settings and golden cases, with repeated runs | NOT RUN |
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

## Source notes

| Date | Source | What I learned | Decision affected |
|---|---|---|---|
| 31 Dec 2026 | [Google: prompt design strategies](https://aistudio.google.com/docs/prompting-strategies) | Keep the format of examples consistent. No fixed number of examples is recommended, and too many can make a model copy them too closely | One example in `jd_analyzer_v2`, to be tested later |
| 31 Dec 2026 | [OWASP: prompt injection prevention](https://cheatsheetseries.owasp.org/cheatsheets/LLM_Prompt_Injection_Prevention_Cheat_Sheet.html) | Separate trusted and untrusted text, but do not treat labels or wording as an enforced boundary. Validate output before using it | Several layers of defence, including checks in code |

The AI assistant looked up these sources. The student should read them and add their own notes.
