# fit-review: fix/no-key-message-and-run-log (issue #22, one log for each run, on pull request #21)

- **Run:** 20261016-214443-e8c9814c
- **Branch:** `fix/no-key-message-and-run-log` (pull request #21), reviewed at `dc0b79b`, against `789d968` (the head before issue #22)
- **Fixes:** `b67bcbe` (the gated fixes), and the commit that adds this report (the manual fixes)
- **Verdict:** Ready with fixes. No P0, P1, or P2 finding. All five P3 findings are fixed.
- **Completed:** 2026-10-16

**Intent.** David's decision on issue #22: each `codegrasp index` run that takes the run lock writes its own log at `.codegrasp/logs/<UTC start time>.log`, also when it is refused after the lock. A name that is not later than the newest log's takes one second after it, so names sort in run order. A new log removes the oldest, so 10 stay. A stop message names that run's own log, and `status` names the latest log when the index is `incomplete`. No link is followed, and a failed log write never changes how a run ends. The ce code review had already run on `0c563b5`, and its fixes are in `dc0b79b`.

**Lens team.** Predictability and simplicity always run. Convention ran against AGENTS.md and the Python conventions. Experience ran because the stop messages, the `status` reason, and the README steps changed. Architecture did not run: this is a Python CLI with no web or worker framework, so the Python pack covers conventions only.

## Applied

| # | File | Fix | Lens | Status |
|---|---|---|---|---|
| 1 | `tests/test_index_embed.py` | The test helper `run_logs` lists every name in the logs folder, not only run logs. It is now `logs_folder_names`. | predictability (P3) | fixed `b67bcbe` |
| 2 | `tests/test_index_embed.py` | `test_a_run_that_did_no_work_does_not_point_at_a_log` made only checks that the retry test makes with the same setup. It is removed, and the retry test says why its retry names no log. | simplicity (P3) | fixed `b67bcbe` |
| 3 | `STATUS.md` | STATUS said that a retry can never erase the named log. Ten newer logs do remove it. The handoff and the decision now say what holds. | experience (P3) | fixed in the report commit |
| 4 | `src/codegrasp/store.py` | `LOG_NAME` holds a date format, unlike the other `*_NAME` constants, which are file names. It is now `LOG_NAME_FORMAT`. | convention (P3) | fixed in the report commit |
| 5 | `README.md`, `docs/plans/INDEX-phase-1.md`, `STATUS.md` | The new log text had sentences of 35 to 51 words, against the 20-word rule. The README paragraph is now two: how to find a log, then how logs are kept. The INDEX bullet uses short sentences. | convention (P3), experience (P3, advisory) | fixed in the report commit |

A verifier read the cited code for #1 and #2 before they were applied, and confirmed both.

Also in the report commit, from observations and from issue #22:

- The call site of `store.new_log` in `index.run` says that making the log also removes the oldest logs (predictability).
- The README row for `ready` said "The last index run finished." A later run that stops before it changes the index leaves `ready`. The row now says that, and that the run's own log says it stopped. This is the second case in issue #22.

Validation: the suite passes before each commit.

A re-review of the final head (correctness, testing, and project standards, plus Codex and local cubic) found more sentences over 20 words, and a README sentence that said the last listed name is the newest log. A file saved in the folder can sort after the dated names. Both are fixed in the commit after this report. The subject of `b67bcbe` uses the `fix(fit-review):` form, not the plain `type: what changed` form. It is pushed, so it stays.

## Observations

Not changed:

- `names_log` now guards only a log that a person moves or replaces during the run, because no other run can take a per-run name. The INDEX rule still requires that the path holds this run's log, so it stays (simplicity, a YAGNI tension).
- `KEEP_LOGS` reads like a setting, but the comment and the tests use 9 and 10 as literals. No change while the value stays 10 (simplicity).
- After a clock that ran ahead, later log names stay ahead of real time, one second at a time. Run order stays right, and the README says that the first line holds the real start time (predictability, experience).
- Ten refused retries in a row remove the log that an earlier stop message named. This follows from two settled choices: refused runs log too, and 10 stay (predictability).
- A run refused after the lock writes a log, but its message names none, as before (experience).
- A `.codegrasp/last-run.log` from an earlier build of this branch stays, and nothing reads it. `main` never shipped that file (predictability).
- The first log line uses `begun.isoformat`, and the other lines use `_now()`. The output is the same format (convention, simplicity, at 50).

## Coverage

- **Config:** plugin defaults. The walk-up found `/Users/davidteren/Projects/DT/code_grasp/.expectation-fit`, but it holds no config file.
- **Scope:** `789d968..dc0b79b`, 8 files, 1091 diff lines, in the session worktree. The report folder file and `.expectation-fit/runs/` are out of scope. No untracked files.
- **Lens status:** predictability (1 finding, 6 observations), simplicity (1 finding, 6 observations), convention (2 findings, 8 observations), experience (2 findings, 5 observations; one at confidence 50). Each lens read all 1091 diff lines.
- **Merged:** the convention finding on long sentences and the experience finding on the README layout are one fix (#5).

## Verdict

Ready with fixes. The gated fixes are in `b67bcbe`, and the manual fixes are in the commit that adds this report.
