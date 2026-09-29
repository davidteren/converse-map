# ie-review: feat/ep-04-search (after the second round of PR fixes)

- **Run:** 20260929-171534-396ba886
- **Branch:** `feat/ep-04-search`, reviewed at `aa58e31`, against `97e81f6` (the head of the previous ie-review)
- **Fixes:** `c38e41d`
- **Verdict:** Ready with fixes. Every mechanical fix is applied. Two design questions go to David, in issues #19 and #20.
- **Completed:** 2026-09-29

**Intent.** Three commits since the last ie-review. `a5dc55a` made the rebuild reason, the FTS5 probe, and the vector norm tell the truth. `a5df072` added the last report and named issues #17 to #19 in STATUS. `aa58e31` caps each embedding request at 64 texts and 150,000 characters, embeds the search question before the read snapshot opens, counts unstored new files in the rebuild size after a vector-length change, and refuses a vector that does not scale to length 1.

**Lens team.** Predictability and simplicity always run. Convention ran against AGENTS.md and the Python pack. Experience ran because the CLI messages and the README changed. Architecture ran because the Python pack applies and the delta restructures `search.py` and adds `embed.batches`.

## Applied

| # | File | Fix | Lens |
|---|---|---|---|
| 1 | `src/codegrasp/embed.py` | The `batches` docstring and the `BATCH_CHARS` comment say that one text longer than the budget goes alone, and that the document prefix is not counted. | predictability |
| 2 | `README.md` | The `needs_rebuild` row says that only a model, chunk-rule, or vector-length change gives the size of the rebuild. | predictability |
| 3 | `docs/plans/INDEX-phase-1.md` | The `needs_rebuild` causes include git tracking files under `.codegrasp/`. | predictability |
| 4 | `docs/reviews/deep-review-ep-04-2026-09-29.md` | The 384,000-character request risk is marked as partly fixed in `aa58e31`. The mid-run exit-2 line also covers a vector-length stop, and names issue #20. | predictability |
| 5 | `tests/test_search.py` | The new test's spies are plain named functions, as in the rest of the suite. | convention |

Validation: 435 tests pass, and pyflakes is clean.

## Findings not applied

| # | File | Issue | Principle | Lens | Conf |
|---|---|---|---|---|---|
| 6 | `src/codegrasp/index.py:191` | A vector-length stop in the middle of a run prints no partial report, unlike the stops that exit 1. | ux-design | experience | 75 |
| 7 | `src/codegrasp/search.py:48` | Search prints no progress line during its OpenRouter wait of up to 31 seconds. | human-interface-guidelines | experience | 75 |
| 8 | `src/codegrasp/store.py:171` | On an incomplete index, the rebuild size for a schema, model, or chunk-rule change counts only the stored chunks. | least-astonishment | predictability | 75 |

- **#6** (P2). Not applied. The INDEX says stdout stays empty on exit 2 (lines 146 and 157), and the deep review kept the same trade-off for a rejected key. Changing it changes the exit contract that EP-05 will also follow. That is David's call: issue #20.
- **#7** (P2). Not applied. The wait predates this delta, and the typical wait is under a second. A line on every search would add stderr noise for the agents that call it. A slow call already shows up as a `timeout` vector lens.
- **#8** (P3). Not applied. It needs a design choice, such as "at least N" wording, and that touches three callers. The case is narrow: an incomplete index that also meets a schema, model, or chunk-rule change. Plan line 122 fixes the advice text.

## Tensions

- **#1:** sending an oversize text alone lets a run move on, against a docstring that promised a hard cap. The fix keeps the behavior and corrects the promise.
- **#6:** one simple exit-2 rule, against showing the caller what a stopped run spent.

## Observations

- Simplicity noted, below the gate, that the new length-1 check also catches a norm that is not finite. Both checks stay, because each gives a true message.
- The `BATCH_CHARS` comment rests on Voyage's tokenizer. A byte-level tokenizer can spend 3 or 4 tokens on one rare character, so a very dense request could still be refused. This is a watch item.
- `store.replace_file` now raises `NeedsRebuild` with no next step, because the index run adds it. A future caller must add the advice too, and the code comment says so.
- INDEX line 135 says `status` runs the same check as search, but search also checks the question vector's length. The line waits for issue #19.
- Architecture found no new structural issue. The length of `_Run.run` is tracked in issue #11.
- cubic in local mode on `aa58e31` raised the search length mismatch (issue #19) and the missing report after a mid-run key rejection (issue #20).

## Coverage

- **Config:** plugin defaults. No `.intense/` config was found from the repo up to `/`.
- **Config sources (auto):** 3 files: AGENTS.md, CLAUDE.md, and `.github/workflows/test.yml` (a note only).
- **Scope:** `97e81f6..aa58e31`, 11 files. The report folder `docs/intent-engineering/` is out of scope. No untracked files.
- **Lens status:** predictability clean (5 findings), simplicity clean (1, below the gate), convention clean (1), experience clean (2), architecture clean (none).
- **Suppressed:** 1 finding at anchor 50 (simplicity).

## Verdict

Ready with fixes. Every mechanical fix is applied in `c38e41d`. #6 waits for David in issue #20, and the search question stays in issue #19.
