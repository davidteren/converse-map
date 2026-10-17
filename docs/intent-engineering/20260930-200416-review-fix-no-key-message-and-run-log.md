# ie-review: fix/no-key-message-and-run-log (second post-open pass on pull request #21)

- **Run:** 20260930-200416-095a2a4b
- **Branch:** `fix/no-key-message-and-run-log` (pull request #21), reviewed at `17d392f`, against `b95a7b2` (the head of the first post-open pass)
- **Fixes:** `99a0bc8`
- **Verdict:** Ready with fixes. The one P2 finding is applied.
- **Completed:** 2026-09-30

**Intent.** The fixes from the first post-open pass: `17aae54` (`status` never names or follows a symbolic link at the log path; "an index run stopped early" for the `incomplete` reason and the search note; one INDEX rule for naming the log; three new tests) and `17d392f` (the README says that the `--rebuild` key check is not in the log). This pass used a convergence rule: P0 to P2 are findings, and P3 items are observations.

**Lens team.** Predictability and simplicity always run. Convention ran against AGENTS.md. Experience ran because the messages and the README changed. Architecture did not run: the delta changes no structure.

## Applied

| # | File | Fix | Lens |
|---|---|---|---|
| 1 | `README.md` | `status` names the latest run log only "if it is a file and not a symbolic link", as the INDEX and the code say. | convention, experience (with the ce correctness reviewer and the predictability lens, at P3) |

Also in `99a0bc8`, from P3 observations:

- `index.incomplete` writes the stopped-early sentence once, and `INCOMPLETE` comes from it, so the two forms cannot drift apart again (simplicity; also the ce maintainability reviewer).
- Two lines get their space after `=` back (simplicity).
- The resume test uses the `sent_paths` helper (simplicity).
- STATUS points at the INDEX for the exact rule on naming the log (predictability).

Validation: 461 tests pass, and pyflakes is clean. A mutation sweep bent the one sentence twice, and a test caught each.

## Observations

Not changed:

- The link check in `status` is two calls, `is_symlink()` and then `is_file()`. The simplicity lens calls this the simplest correct form on Python 3.12. The ce correctness reviewer notes a race: another process could swap in a link between the two calls. Only a hostile local process can do that, and the worst result is a `status` exit 2. When the minimum Python version reaches 3.13, `is_file(follow_symlinks=False)` replaces both calls (simplicity, correctness).
- The README row for `ready` says "The last index run finished." After a complete index, a later run that stops before its first index write leaves `ready`, so the row is not true for that run. The state itself is right. This is the case in issue #22 (Devin's thread about an interrupted refresh), so it stays with that issue (predictability).
- The README exit-code rows say that a message "can name the run log" without a pointer to the rule. The rule is in the same README paragraph above them and in the INDEX (experience, advisory).
- The cause and the latest log in one `incomplete` reason can come from different runs. This was declined in the first post-open pass, and there is no new evidence (experience).

## Coverage

- **Config:** plugin defaults. No `.intense/` config was found from the repo up to `/`.
- **Config sources (auto):** 3 files: AGENTS.md, CLAUDE.md, and `.github/workflows/test.yml` (a note only).
- **Scope:** `b95a7b2..17d392f`, 8 files, in the separate worktree. The report folder `docs/intent-engineering/` is out of scope. No untracked files besides this run's own `.intense/` folder.
- **Lens status:** predictability clean (no finding, 4 observations), simplicity clean (no finding, 5 observations), convention clean (1 finding, 3 observations), experience clean (1 finding, 2 observations).
- **Merged:** the convention and experience findings on `README.md:46` are one finding.

## Verdict

Ready with fixes. The applied fix is in `99a0bc8`.
