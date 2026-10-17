# ie-review: fix/no-key-message-and-run-log (final pre-PR pass)

- **Run:** 20260930-174712-3dd8c5a9
- **Branch:** `fix/no-key-message-and-run-log`, reviewed at `c1be223`, against `9b6280f` (the head of the second pass)
- **Fixes:** `f809104`
- **Verdict:** Ready with fixes. The three P2 findings are wording, and two are applied. One is declined with a reason.
- **Completed:** 2026-09-30

**Intent.** The second pass's fixes in `41e7b1c`: `status` names "the latest run log", `store.new_log` uses `open(path, "x")`, the open log is `log_file`, and the docs say what the store owns. This pass used a convergence rule: P0 to P2 are findings, and P3 items are observations.

**Lens team.** Predictability and simplicity always run. Convention ran against AGENTS.md. Experience ran because the `status` wording and the README changed. Architecture did not run: the delta changes no structure.

## Applied

| # | File | Fix | Lens |
|---|---|---|---|
| 1 | `README.md` | `status` names the latest run log "if it is there", as the code does. | experience |
| 2 | `README.md` | The log's first line holds the time and the command that started the run. `codegrasp index` resumes a stopped run, even a stopped `--rebuild`, and running a `--rebuild` line again would pay again. | experience (with correctness, predictability) |
| 3 | `src/codegrasp/index.py` | The cause part of the `incomplete` reason reads "an index run stopped early (cause)", because the latest run can stop before it clears an earlier run's cause. | predictability, correctness (observations), experience |
| 4 | `docs/plans/INDEX-phase-1.md`, `src/codegrasp/store.py` | The INDEX says "the run's own message never names another run's log". The store docstring lists the `.gitignore`, and the log comment says which runs replace the log. | simplicity, predictability (observations) |

Validation: 457 tests pass, and pyflakes is clean.

## Findings not applied

| # | File | Issue | Principle | Lens | Conf |
|---|---|---|---|---|---|
| 5 | `src/codegrasp/index.py:28` | Add an in-message cue that the shown cause and the latest log can come from different runs. | ux-design | experience | 75 |

- **#5** (P2). Declined. With #3, the reason no longer claims that the cause and the log belong to one run. "The latest run log" and the log's first line say which run it is. The case is rare, and a longer message would weigh on every normal stop.

## Observations

- A linked or hard-linked log made every command refuse the folder (cubic, and earlier lenses). Resolved after this pass: cubic rated it a P2 regression on the final head, because the refusal guarded no write and its advice lost a paid index. The log is no longer on the `check_folder` list.
- The log's file mode follows the umask, like the other files in `.codegrasp/`.
- Two test simplifications were suggested (a one-line stub, and one duplicate pipe case). They carry forward to the post-open round.

## Coverage

- **Config:** plugin defaults. No `.intense/` config was found from the repo up to `/`.
- **Config sources (auto):** 3 files: AGENTS.md, CLAUDE.md, and `.github/workflows/test.yml` (a note only).
- **Scope:** `9b6280f..c1be223`, 5 files, in a separate worktree. No untracked files.
- **Lens status:** predictability clean (no finding), simplicity clean (no finding), convention clean (no finding), experience clean (3 findings).

## Verdict

Ready with fixes. The applied fixes are in `f809104`.
