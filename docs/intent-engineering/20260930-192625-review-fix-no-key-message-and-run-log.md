# ie-review: fix/no-key-message-and-run-log (post-open pass on pull request #21)

- **Run:** 20260930-192625-c05e2a65
- **Branch:** `fix/no-key-message-and-run-log` (pull request #21), reviewed at `b95a7b2`, against `c1be223` (the head of the final pre-PR pass)
- **Fixes:** `17aae54`
- **Verdict:** Ready with fixes. Four P2 findings are applied, and two are declined with a reason.
- **Completed:** 2026-09-30

**Intent.** The commits after the final pre-PR pass: `f809104` (wording), `4c255ae` (a linked log no longer locks the folder), `1a87665` (docs), and `b95a7b2` (Devin's threads: a moved log is not named, and the docs say when the log holds a report). This pass used a convergence rule: P0 to P2 are findings, and P3 items are observations.

**Lens team.** Predictability and simplicity always run. Convention ran against AGENTS.md. Experience ran because the messages and the README changed. Architecture did not run: the delta changes no structure.

## Applied

| # | File | Fix | Lens |
|---|---|---|---|
| 1 | `README.md` | The log holds the run's report "when it has one". A run cut short by Ctrl-C or an unexpected error logs only how it stopped, and the log of a killed run just stops. | predictability (with the ce correctness reviewer) |
| 2 | `src/codegrasp/index.py`, `src/codegrasp/search.py`, `README.md`, `docs/plans/INDEX-phase-1.md` | The `incomplete` reason and the search note both say "an index run stopped early", with or without a cause. | experience |
| 3 | `docs/plans/INDEX-phase-1.md`, `README.md`, `STATUS.md` | One INDEX bullet holds the exact rule for naming the log: the run did work, the log says how it ended, and the path still holds this run's log. The other lines say that a message "can name the run log". | simplicity, experience (with the ce project-standards reviewer) |
| 4 | `src/codegrasp/index.py` | A comment says why the stop message is changed in place: `KeyRejected` takes no exit code, so a new error of the same type does not fit. | convention |

Validation: 461 tests pass, and pyflakes is clean. A mutation sweep bent five guards, and a test caught each.

## Findings not applied

| # | File | Issue | Principle | Lens | Conf |
|---|---|---|---|---|---|
| 5 | `src/codegrasp/index.py:28` | Add a clause that says the cause and the latest log can come from different runs. | ux-design | experience | 100 |
| 6 | `src/codegrasp/index.py:112` | Name a moved log with its own phrase ("this run wrote a log, but it is no longer at the path"). | ux-design | experience | 100 |

- **#5** (P2). Declined again, as in the final pre-PR pass. The reason no longer claims that the cause and the log belong to one run, and the log's first line says which run it is. The case needs a later run that stops before it clears the cause. A longer message weighs on every normal stop.
- **#6** (P2). The finding offered two fixes. The docs fix is applied in #3. The message fix is declined: a log moves during a run only when someone moves it, and that person knows where it went.

## Observations

Fixed in `17aae54`:

- The INDEX and STATUS said that a run removes "anything" or "whatever is at" the log path. A folder there is not removed. The words now list a link, a hard link, and a pipe (predictability).
- A test comment still said that `check_folder` refuses a linked log (predictability; also cubic and five ce reviewers).
- The `names_log` docstring said that a replaced log keeps its lines. After a replace, the path no longer shows them (predictability).
- The README's `incomplete` row says "when a run recorded one" (predictability).
- The log's first line is the run's options as a `codegrasp index` command, not a command that someone typed. A run that the EP-05 server starts has no typed command (predictability).
- `index.incomplete` had a comment that repeated its docstring (simplicity).

Not changed:

- Each resumable stop message ends with "run `codegrasp index` again to resume" (`index.py`, unchanged in this pull request). After a stopped `--rebuild`, the word "again" can invite an up-arrow run of `--rebuild`, which pays again. The message names plain `codegrasp index`, and the README says to resume with it. The `index --help` epilog, "run it again to resume", has the same weak point (predictability).
- The STATUS note for the EP-05 branch stays. When both runs of the parity test drop the log clause, the placeholder step changes nothing, and the messages still match. A mismatch would be a real parity bug (experience).
- One file in `.codegrasp/` now has its own link rule. The code comment and the INDEX say why (convention).

## Tensions

- **#1:** the docs fix makes the README true, but the spend of a paid run cut short by Ctrl-C shows nowhere. The code option is to keep the run's counts and log its report on Ctrl-C too. Not taken: it is new behavior, and issue #20 asked for a log to debug with.

## Coverage

- **Config:** plugin defaults. No `.intense/` config was found from the repo up to `/`.
- **Config sources (auto):** 3 files: AGENTS.md, CLAUDE.md, and `.github/workflows/test.yml` (a note only).
- **Scope:** `c1be223..b95a7b2`, 7 files, in the separate worktree. No untracked files besides this run's own `.intense/` folder.
- **Lens status:** predictability clean (1 finding, 6 observations), simplicity clean (1 finding, 3 observations), convention clean (1 finding, 2 observations), experience clean (3 findings, 2 observations).

## Verdict

Ready with fixes. The applied fixes are in `17aae54`.
