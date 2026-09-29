# ie-review: feat/ep-04-search (pre-PR gate)

- **Run:** 20260929-105452-fe0845b1
- **Branch:** `feat/ep-04-search`, reviewed at `64423c9`, against `main` (`e2ba212`)
- **Fixes:** `409e592`
- **Verdict:** Ready with fixes. Every fix is applied. One wording question goes to David.
- **Completed:** 2026-09-29

**Intent.** EP-04 adds semantic search: an OpenRouter embedding client, schema 2 with vectors and keyword rows, an index run that embeds changed chunks and resumes, a `search` command that merges a keyword lens and a vector lens, and new `status` fields. The deep review and the pre-PR code review had already run. This pass looked hardest at what their fixes changed.

**Lens team.** Predictability and simplicity always run. Convention ran against AGENTS.md and the sibling modules. Experience ran because the CLI output and help text are the user surface. Architecture ran because Python has an architecture pack and the diff changes structure.

## Applied

| # | File | Fix | Lens |
|---|---|---|---|
| 1 | `src/codegrasp/search.py` | The vector lens sorts its scores, instead of a heap and a one-use pop generator. | simplicity |
| 2 | `src/codegrasp/search.py` | The deny check runs where each lens takes its best 50, with no memo threaded through three functions. | simplicity |
| 3 | `src/codegrasp/embed.py` | Each wait between attempts is capped once, in the client, not up to three times. | simplicity |
| 4 | `src/codegrasp/embed.py` | A `Retry-After` of more than six digits waits the most, not the least. | predictability |
| 5 | `src/codegrasp/embed.py`, `scripts/openrouter_live_check.py` | `BadReply` names a reply that the client refuses, and the live check catches only that. | predictability |
| 6 | `src/codegrasp/index.py` | The stop cause is recorded as its own step, not inside a message string. | predictability |
| 7 | `src/codegrasp/index.py` | `index --rebuild` prints a line before its check request. | experience, predictability |
| 8 | `src/codegrasp/cli.py` | `status` text prints a lens's reason only when it differs from the state's reason. | experience |
| 9 | `src/codegrasp/cli.py` | `search --help` says that the vector lens sends the question to OpenRouter and needs the key. | predictability |
| 10 | `README.md` | The exit-2 row groups its causes by command. | predictability |
| 11 | `tests/test_search.py` | The test imports `urllib.error`, instead of `__import__`. | convention |
| 12 | `scripts/openrouter_live_check.py` | `cosine` uses `math.sumprod`, as the client does. | convention |
| 13 | `scripts/openrouter_live_check.py` | The live check survives a cut-off error body, a body that is not JSON, and a plain-text error. | predictability (cubic found the same) |

Validation: 421 tests pass, and pyflakes is clean. A mutation sweep bent ten of these guards, and a test caught each change. The fixes are committed in `409e592`.

## Findings not applied

| # | File | Issue | Principle | Lens | Conf |
|---|---|---|---|---|---|
| 14 | `src/codegrasp/embed.py:23` | The missing-key message says "restart the client", and a terminal user has no client. | human-interface-guidelines | experience | 75 |
| 15 | `src/codegrasp/search.py:104` | A question of only question words answers with zero hits, so a failed vector lens still exits 0. | error-handling | predictability | 75 |
| 16 | `src/codegrasp/index.py:76` | A failed rebuild check exits 2, and the same failure during a run exits 1. | error-handling | predictability | 75 |

- **#14** (P2). Not applied. The INDEX fixes this shared wording, and EP-05's MCP server returns the same message, where "restart the client" is right. Changing it is David's call.
- **#15** (P3). Not applied in this pass, because plan lines 131 and 568 decide "answered, zero hits, with a note". cubic then raised it as P2, citing AGENTS.md rule 8 ("a skip is not a pass"), which outranks the plan. Applied in `209fe8b`: the keyword lens is `skipped` with that reason.
- **#16** (P3, advisory). Not applied. The code review chose exit 2, because nothing ran, and the exit-1 contract promises counts that do not exist yet.

## Tensions

- **#15:** the plan's "answered with a note" against an exit code that reads as success.
- **#16:** the meaning of a network fault against the output that exit 1 promises.
- **#8:** the repeated reason helps a JSON reader. So the fix changes only the text output.

## Observations

- Architecture found nothing new. The per-lens deny filter separates the concerns more cleanly than the earlier filter after the fusion.
- The deep review listed a key that follows a redirect as a residual risk. `64423c9` closed it, and the doc now says so.
- While a run held the lock and no index file existed yet, `status` showed both lenses as available, and `search` said a run was in progress. cubic raised this later, and `3b1ee3a` fixed it: `status` now marks both lenses unavailable until there is a readable index.
- `stopped_early` and `stop_cause` spell the same fact in two ways.
- The token and cost totals count only the replies that arrived.

## Coverage

- **Config:** plugin defaults. No `.intense/` was found from the repo up to `/`.
- **Config sources (auto):** 3 files (agents: 2; workflows: 1, `.github/workflows/test.yml`, a note only).
- **Scope:** 26 files, `e2ba212..64423c9`. No untracked files.
- **Lens status:** predictability clean (7 findings), simplicity clean (3), convention clean (2), experience clean (3), architecture clean (none).
- **Suppressed:** experience's "no progress line before the rebuild check" was at anchor 50. It was applied anyway, because predictability saw the same gap.

## Verdict

Ready with fixes. Every fix is applied in `409e592`. #14 waits for David's call on the INDEX wording.
