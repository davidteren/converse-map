# ie-review: feat/ep-04-search (after the PR opened)

- **Run:** 20260929-155219-c2712976
- **Branch:** `feat/ep-04-search`, reviewed at `97e81f6`, against `0beb827` (the head when pull request #16 opened)
- **Fixes:** `a5dc55a`
- **Verdict:** Ready with fixes. Every fix is applied. One behavior question goes to David.
- **Completed:** 2026-09-29

**Intent.** `97e81f6` answered the first review threads on pull request #16. It records the cause when the model starts to return vectors of another length, refuses a SQLite without FTS5 before a rebuild deletes anything, and refuses a vector whose squares overflow. This pass looked at that delta only.

**Lens team.** Predictability and simplicity always run. Convention ran against AGENTS.md. Experience ran because the README and the CLI messages changed. Architecture ran because the delta changes Python structure.

## Applied

| # | File | Fix | Lens |
|---|---|---|---|
| 1 | `src/codegrasp/store.py` | The FTS5 probe runs the real schema on an in-memory database, not a second, smaller statement. The FTS5 check in `_create` is live again. | simplicity, convention |
| 2 | `src/codegrasp/index.py` | One method records both causes (`record`), so the rebuild cause no longer repeats the stop-cause code. | convention |
| 3 | `src/codegrasp/embed.py` | `_unit` uses `math.hypot`, so a huge but finite vector is normalized. Only a norm past the largest float is refused, and the message is true. | predictability, simplicity |
| 4 | `src/codegrasp/store.py`, `src/codegrasp/index.py` | The length check runs before the delete, so the recorded advice counts every chunk. The reason starts with "the last index run found that", so it does not read as a new model reply. | predictability |
| 5 | `README.md` | The `needs_rebuild` row lists its causes with semicolons. It says that an index run finds a length change, and a new sentence says what search does. | experience, predictability |
| 6 | `README.md` | The exit-2 row names a SQLite without FTS5. | experience |
| 7 | `docs/plans/INDEX-phase-1.md` | The EP-04 line says that pull request #16 is open and not merged yet. | predictability (observation) |

Validation: 429 tests pass, and pyflakes is clean. A mutation sweep bent six of these guards, and a test caught each change.

## Findings not applied

| # | File | Issue | Principle | Lens | Conf |
|---|---|---|---|---|---|
| 8 | `src/codegrasp/index.py:37` | `status` says `ready` while every search exits 2, when only search has met a length change. | ux-design | experience | 75 |

- **#8** (P2). Not applied. Search must not write (AGENTS.md rule 9), and `status` makes no network call. EP-04 plan lines 257 and 548 require search to exit 2 on a length mismatch. The README now says that `status` learns of the change only when an index run meets it, and a test pins that. Failing only the vector lens would keep the keyword hits, but it changes the plan. That is David's call: issue #19.

## Tensions

- **#8:** an honest `status` against "a search does not write" and the plan's exit 2.
- **#3:** normalize a huge reply against refuse it. Either is fine if the message is true. `hypot` normalizes it.

## Observations

- A recorded rebuild cause stays until `--rebuild` deletes the file. After a one-off provider fault, a plain run cannot resume. A rebuild costs cents, so this trade is fair.
- On a Python whose SQLite has no FTS5, only `index` runs the probe. `status` and `search` meet the gap later. This was so before the delta too.
- The architecture lens found no new structural issue.

## Coverage

- **Config:** plugin defaults. No `.intense/` config was found from the repo up to `/`.
- **Config sources (auto):** 3 files: AGENTS.md, CLAUDE.md, and `.github/workflows/test.yml` (a note only).
- **Scope:** `0beb827..97e81f6`. No untracked files in scope.
- **Lens status:** predictability clean (3 findings), simplicity clean (2), convention clean (2), experience clean (3), architecture clean (none).

## Verdict

Ready with fixes. Every fix is applied in `a5dc55a`. #8 waits for David's call in issue #19.
