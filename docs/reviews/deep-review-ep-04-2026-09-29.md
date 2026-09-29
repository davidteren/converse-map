# dte-deep-reviewer: EP-04 Search

_2026-09-29. Branch `feat/ep-04-search` against `main` (`e2ba212`, after PR #15 merged). Reviewed at `9e578f5`. The fixes are in `28ce7a4`._

## Verdict

EP-04 is ready for the pre-PR gate. Health: 7 of 10 before the fixes, 9 of 10 after.

- The review found 29 issues: 1 high, 7 medium, and 21 low. Every high and medium issue is fixed in `28ce7a4`, and so are 11 of the low ones. Ten low issues stay as they are, each with a reason.
- The high issue was a missed plan requirement: search must check each hit against the deny list. Eight lenses raised it.
- Each code fix started with a test that failed on the reviewed code. A mutation sweep then bent each new guard, and a test caught every change (see the test audit).
- The suite has 387 tests, up from 333.

## Findings

Severity: 🔴 high, 🟠 medium, 🟡 low. "Lenses" names every reviewer that raised the issue. "(residual)" means the reviewer noted it as a risk, not as a finding.

| # | Sev | What | Where | Lenses | Status |
|---|---|---|---|---|---|
| 1 | 🔴 | Search returns chunks of files that the deny list now covers. The plan requires a deny check on every hit (plan lines 551 and 576). | `search.py`, `_hits` | project-standards, testing, predictability, convention, security, correctness, adversarial, architecture | Fixed `28ce7a4`: chunks of denied files leave both lists before the fusion, so they take no rank and no place in the limit. |
| 2 | 🟠 | Search answers from an index whose chunk rules changed. `status` says `needs_rebuild`, and the README says that search exits 2. | `search.py`, `search` | cubic, Codex, predictability | Fixed `28ce7a4`: search makes the chunk-rule check that status makes, and exits 2 with the rebuild advice. |
| 3 | 🟠 | A TLS error while the reply is read escapes the retries. Search then loses its keyword hits and exits 2, and `index` stops with no retry. | `embed.py`, `_post` | cubic, correctness, adversarial (residual) | Fixed `28ce7a4`: every transport error is retried. A TLS failure now fails only the vector lens. |
| 4 | 🟠 | The keyword table keeps the words of removed text in the index file until SQLite merges its segments. The EP-03 test cannot see this, because its marker splits into several words. | `store.py`, `_SCHEMA` | security, correctness, adversarial | Fixed `28ce7a4`: the keyword table uses FTS5 secure-delete, and a SQLite older than 3.42 is named. The test now uses one-token markers. |
| 5 | 🟠 | `index --rebuild` deletes a working index before it knows that the key, the credits, and the network work. | `index.py`, `run` | cubic, predictability, adversarial, experience | Fixed `28ce7a4`: a rebuild first sends one tiny request. When it fails, nothing is deleted. |
| 6 | 🟠 | A key with a line break is reported as "a broken response from OpenRouter" after 5 attempts. The live check can print such a key in a traceback. | `embed.py`, `Client`; `scripts/openrouter_live_check.py` | security, correctness, predictability, adversarial | Fixed `28ce7a4`: such a key is refused before any request, with exit 2. `status` marks the vector lens unavailable, and the live check refuses the key too. |
| 7 | 🟠 | The live check exits 0 when OpenRouter refuses no-collection routing, though every real request asks for it. | `scripts/openrouter_live_check.py` | Codex, predictability (residual) | Fixed `28ce7a4`: it exits 1, and an offline test proves it. |
| 8 | 🟠 | A database error in the vector scan stops the whole search with exit 2. The same error in the keyword lens fails only that lens. | `search.py`, `_vector` | reliability, predictability (residual) | Fixed `28ce7a4`: an ordinary SQLite error fails only its lens. A damaged file exits 2 with the rebuild advice. |
| 9 | 🟡 | A search can wait about 45 seconds on a rate limit, because `Retry-After` allows 30 seconds between its two attempts. The README says 15 seconds and two attempts. | `embed.py`, `_embed` | cubic; correctness, reliability, adversarial, security, predictability (residual) | Fixed `28ce7a4`: search waits at most 1 second between its two attempts. |
| 10 | 🟡 | A stop in the walk phase says "N of M files done", but changed files are stored only in the embedding phase. | `index.py`, `_Run.run` | correctness, predictability, adversarial (residual) | Fixed `28ce7a4`: it now says "N of M files checked, and no new or changed file was stored yet". |
| 11 | 🟡 | The chunk-rule fingerprint does not cover the text that is embedded or keyword-indexed. A change there would mix two text formats in one index. | `chunk.py`, `RULES` | cubic, adversarial (residual) | Fixed `28ce7a4`: a comment on `RULES` names the text builders and the prefix. |
| 12 | 🟡 | The `store.connect` docstring says a new file gets schema version 1. | `store.py`, `connect` | maintainability, predictability, simplicity (residual) | Fixed `28ce7a4`. |
| 13 | 🟡 | `index --help` does not say that it needs the key and costs money. `search --help` does not say how to quote a question word that starts with `-`. | `cli.py`, `build_parser` | agent-native, experience | Fixed `28ce7a4`: the help names the key, the cost, the exit codes, and how to quote such a word. |
| 14 | 🟡 | The search text output has no blank line between hits. | `cli.py`, `format_result` | experience | Fixed `28ce7a4`. |
| 15 | 🟡 | A question with no letters or digits gets the note "no search words left after dropping question words", though no word was dropped. | `search.py`, `_keyword` | predictability | Fixed `28ce7a4`: the note is "the question has no letters or digits to search for". |
| 16 | 🟡 | HTTP 403 prints "OpenRouter rejected the key". OpenRouter's docs say 403 also means a guardrail block or a moderation flag. | `embed.py`, `_post` | predictability, correctness (residual) | Fixed `28ce7a4`: it prints "OpenRouter refused the request: HTTP 403 (...)". Exit 2 stays. |
| 17 | 🟡 | The README says that on exit 2 stderr holds one line. `index` can print progress lines before an exit-2 error. | `README.md` | predictability | Fixed `28ce7a4`: the README says that stderr ends with the message line. The INDEX question is below. |
| 18 | 🟡 | The live check copies the model id, the URL, and the prefixes instead of importing them. | `scripts/openrouter_live_check.py` | simplicity, api-contract (residual) | Fixed `28ce7a4`. |
| 19 | 🟡 | The INDEX says the response has a top-level `cost`. The live check found it inside `usage`. | `docs/plans/INDEX-phase-1.md` | predictability (residual) | Fixed `28ce7a4`. |
| 20 | 🟡 | The client batches requests, and the index batches them again. | `embed.py`, `documents` | simplicity | Kept. The plan asks for both, and the client's batching protects any other caller. |
| 21 | 🟡 | The vector-length check exists in `store.py` and in `search.py`. | `search.py`, `_vector` | maintainability, architecture | Kept. The write path records the first length, and the read path must not write. |
| 22 | 🟡 | The vector scan takes about 0.85 s at 30,000 chunks. | `search.py`, `_vector` | performance | Kept. The NOTE comment names the limit and the next step. F-21 measures it. |
| 23 | 🟡 | `status --json` gives `model: null` when a model change is the reason for `needs_rebuild`. | `index.py`, `_status` | agent-native | Kept. The reason names both models and the size of the rebuild. |
| 24 | 🟡 | The rebuild advice says "costs cents" at any size. | `store.py`, `rebuild_advice` | predictability | Kept. Plan line 122 fixes this text, and it is true at Miela's size. |
| 25 | 🟡 | `TimedOut.seconds` has no reader outside the tests. | `embed.py`, `TimedOut` | simplicity | Kept. Plan line 404 asks for the seconds on this failure. |
| 26 | 🟡 | A `dimensions` value that is not a number would crash `status` and `search`. | `index.py`, `store.py` | api-contract | Kept. Only a hand edit can write it. SQLite damage is caught. |
| 27 | 🟡 | The run keeps each changed file's text until the run ends. | `index.py`, `_Run` | performance | Kept. The memory stays near the size of the repo's text. |
| 28 | 🟡 | `_Run.reason` can raise, and `_check_dimensions` can write. The names do not say so. | `index.py`, `store.py` | predictability | Kept. Each docstring says so. |
| 29 | 🟡 | `search._partial` repeats a check that `status` also makes. | `search.py`, `_partial` | convention | Kept. The two blocks are small and give different outputs. |

## Confirmed vs disputed

**Confirmed by two or more lenses:** #1 (eight lenses); #5 and #6 (four); #2, #4, #10, and #12 (three); #3, #8, #13, #16, #18, and #21 (two). #9 has one finding and five residual notes.

**Disputed:**
- **#1, severity.** Project-standards, testing, and predictability rated it P1. Convention, security, correctness, and adversarial rated it P2. It stays high, because the plan requires the check. Architecture wants the check in `store.chunks_by_id`. It goes in `search._hits`, where the plan puts it ("each hit's path goes through `deny_match`").
- **#5, the fix.** cubic proposed to correct the comment only. Predictability and adversarial proposed one tiny request before the delete. I chose the request: it costs a fraction of a cent and protects an index that keyword search can still use.
- **#8, the fix.** Reliability wanted a `failed` vector lens on any SQLite error. Predictability noted that a damaged file should give the rebuild advice. I chose both: an ordinary error fails the lens, and a damaged file exits 2 with the advice, as `status` reports it.
- **Unquoted question words that start with `-`.** Experience rated this P1. Agent-native rated it an observation. The parser stays standard argparse, and the help text now says how to quote such a word (#13).
- **A rejected key leaves a partial index.** Experience rated this P1. The README's "writes nothing" promise covers a missing key only. After a rejected key, `status` says `incomplete`, and the next run with a good key finishes. #5 covers the case that loses data.
- **#16.** The plan maps 401 and 403 to "key rejected" (exit 2). OpenRouter's docs say 403 means "insufficient permissions, guardrail block, or moderation flag". Exit 2 stays, because each cause is a setup problem. Only the words change.

## Residual risks

- One refused request stops every later run at the same place, for example a 400 for size or a 403 moderation flag. A request of 64 chunks can hold about 384,000 characters. (adversarial) Partly fixed later, in `aa58e31`: a request now holds at most 64 texts and 150,000 characters of text (`embed.BATCH_CHARS`), so size alone should not refuse a request. A 403 moderation flag still stops every later run at the same place.
- An HTTP 200 whose body holds only an `error` object is retried as a broken response, and OpenRouter's reason is lost. (adversarial)
- urllib follows a redirect and sends the Authorization header with it. OpenRouter would have to send the redirect. (security) Closed later, in `64423c9`: the key now goes in a header that urllib does not forward.
- The timeout applies to each socket read, not to the whole call and not to the DNS lookup. (security, correctness, adversarial)
- A transient HTTP 402 (a spending limit) stops the run at once. (adversarial)
- `codegrasp index 2>&1 | head` can stop a run with a broken pipe. (adversarial)
- Snippets print file text as it is, so a file with terminal escape codes reaches the terminal. (adversarial)
- While a run holds the lock, `status` shows both lenses as available, even when the index is missing. (correctness) Fixed later, in `3b1ee3a`: `status` marks both lenses unavailable until there is a readable index.
- The live check has no negative control for `data_collection: deny`. It proves that OpenRouter accepts the field, not that it enforces it. (security)
- A key rejected in the middle of a run exits 2 with no partial report, as the exit-2 contract says. (predictability) A vector-length change in the middle of a run does the same. Issue #20 asks David whether to change the contract.
- If the model starts to return another vector length in the middle of a run, `index` says to rebuild and `status` says `incomplete`. (predictability, adversarial) Fixed later, in pull request #16: an index run that meets the change records the cause, and after that `status`, `index`, and `search` all say `needs_rebuild`. A search that meets the change first exits 2 with the rebuild advice, but it writes nothing, so `status` says `ready` until an index run meets the change.

## How much of the review ran

| Lens | Ran | Notes |
|---|---|---|
| cubic 1.10.5 | Yes | `cubic review -b origin/main`: 5 issues. |
| ce-code-review | 10 of 11 reviewers | Correctness, security, and adversarial ran on the session model. Testing, maintainability, project standards, performance, API contract, reliability, and agent-native ran on Sonnet. The learnings reviewer did not run, because the repo has no `docs/solutions/`. The per-finding validator wave did not run. Agreement between lenses, and a failing test before each fix, stand in for it. |
| Cross-model pass (Codex) | Yes | 2 findings. Its chunk-rule finding matches cubic's. |
| ie-review | 5 of 5 lenses | Predictability and simplicity ran on the session model. Convention, experience, and architecture ran on Sonnet. Config: the plugin defaults (this repo has no `.intense/`). |
| Coverage | Yes | 98% line and branch coverage on the six EP-04 modules before the fixes. |
| Rails review | Not applicable | This is a Python package. |
| Front-end lens | Not applicable | No front-end files. The experience lens reviewed the CLI output. |
| Augment context retrieval | Not used | AGENTS.md hard rule 7 keeps Augment calls for F-21. |

## Questions for David

- The INDEX says that on exit 2 "the only output is `codegrasp: <message>` on stderr". EP-04's plan added progress lines on stderr, so `index` can print them before an exit-2 error. The README now says so. Should the INDEX say so too? A change to the INDEX is your call.

## What this would replace or overlap

The ie-review lenses and the ce-code-review reviewers overlap on predictability, conventions, and simplicity. The test audit covers the testing gaps. Nothing here replaces the PR gate.
