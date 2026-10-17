# ie-review: fix/no-key-message-and-run-log (second pre-PR pass)

- **Run:** 20260930-172642-dc0ff01a
- **Branch:** `fix/no-key-message-and-run-log`, reviewed at `9b6280f`, against `7c8bbcd` (the head of the first pass)
- **Fixes:** `41e7b1c`
- **Verdict:** Ready with fixes. Every fix at or above the gate is applied.
- **Completed:** 2026-09-30

**Intent.** The first pass led to a new log design in `2612dc5`. Each run removes the old log and creates a new file under the lock, and keeps it open. `status` points at the log of a run that stopped early. This pass looked at that design.

**Lens team.** Predictability and simplicity always run. Convention ran against AGENTS.md and the Python pack. Experience ran because the messages and the README changed. Architecture ran because the log code moved into `store.py`.

## Applied

| # | File | Fix | Lens |
|---|---|---|---|
| 1 | `src/codegrasp/index.py` | `status` names "the latest run log" whenever the index is `incomplete` and the file is there. It no longer claims the log is "that run's", and a Ctrl-C or a crash now gets the pointer too. | experience, predictability (and Codex, cubic, and four code reviewers) |
| 2 | `src/codegrasp/store.py` | `new_log` uses `open(path, "x")`: the same exclusive create in one call. | simplicity |
| 3 | `src/codegrasp/index.py` | The open log is `log_file`; `log` means a path everywhere else. | convention |
| 4 | `src/codegrasp/store.py`, `docs/plans/INDEX-phase-1.md` | The module docstring and the INDEX module list say `store` owns the files in `.codegrasp/`, not "SQLite only". | architecture, predictability |
| 5 | `README.md`, `docs/plans/INDEX-phase-1.md` | The docs say the log's first line repeats the run, and when `status` names the log. | experience, predictability |
| 6 | `tests/test_index_embed.py` | The pipe test drops the case for a check that no longer exists. | simplicity, predictability |

Validation: 457 tests pass, and pyflakes is clean. A mutation sweep bent six guards, and a test caught each.

## Findings not applied

| # | File | Issue | Principle | Lens | Conf |
|---|---|---|---|---|---|
| 7 | `src/codegrasp/store.py:126` | A linked log still makes every command refuse the folder, though no write follows it now. | dwim | predictability | 50 |
| 8 | `src/codegrasp/index.py:372` | The run's own message and `status` use different tests for naming the log. | look-and-feel | experience | 50 |

- **#7:** one rule for every file in `.codegrasp/`, against not refusing a repo over a harmless kept copy. The refusal's advice (delete the folder) loses a paid index. This is David's call.
- **#8:** below the gate. The run's own message needs the ending line to have been written, and `status` needs only the file. Both claims stay true.

## Tensions

- **#1:** tie the log to the run that recorded the cause (a stored stamp, and a read of the log in `status`), against a pointer whose words are true in any order of runs. The pointer won: `status` stays a pure look, and the log's first line says which run it is.
- **#7:** defense in depth against DWIM.

## Observations

- A person who wrote-protected a failed run's log to keep it loses it on the next run. The README says each run replaces the log.
- The log's first line is a rebuilt command. When the EP-05 server runs an index, the log shows a shell command that no one typed.

## Coverage

- **Config:** plugin defaults. No `.intense/` config was found from the repo up to `/`.
- **Config sources (auto):** 3 files: AGENTS.md, CLAUDE.md, and `.github/workflows/test.yml` (a note only).
- **Scope:** `7c8bbcd..9b6280f`, 6 files, in a separate worktree. No untracked files.
- **Lens status:** predictability clean (5 findings), simplicity clean (2), convention clean (1), experience clean (2), architecture clean (1).
- **Suppressed:** 2 findings at anchor 50.

## Verdict

Ready with fixes. Every applied fix is in `41e7b1c`.
