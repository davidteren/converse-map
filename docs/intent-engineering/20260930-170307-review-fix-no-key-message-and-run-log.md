# ie-review: fix/no-key-message-and-run-log (pre-PR gate)

- **Run:** 20260930-170307-04c58ff5
- **Branch:** `fix/no-key-message-and-run-log`, reviewed at `7c8bbcd`, against `main` (`6a9cd48`)
- **Fixes:** `2612dc5`
- **Verdict:** Ready with fixes. Every fix that the lenses and cubic agreed on is applied.
- **Completed:** 2026-09-30

**Intent.** Two decisions David made on 2026-09-30. For issue #20, every `codegrasp index` run writes `.codegrasp/last-run.log`, and a run that stops partway names that log in its message. For issue #18, the missing-key message serves a person at a terminal and an agent, and it keeps the key in the environment. The pre-PR code review had already run. This pass looked at the result.

**Lens team.** Predictability and simplicity always run. Convention ran against AGENTS.md and the Python pack. Experience ran because the CLI messages, the log, and the README changed. Architecture ran because the Python pack applies and the delta adds log code to the index run.

## Applied

| # | File | Fix | Lens |
|---|---|---|---|
| 1 | `src/codegrasp/store.py`, `src/codegrasp/index.py` | A run removes the old log and creates a new file (O_EXCL) under the lock, and keeps it open for the run. Six guards on each write are gone: a link, a pipe, or an old log at the path is removed, not followed. | simplicity |
| 2 | `src/codegrasp/store.py` | The log's file work moved to `store.new_log` and `store.write_log`, beside the other `.codegrasp` file guards. | architecture, convention |
| 3 | `src/codegrasp/index.py` | A message names the log only when the log also says how the run ended. | predictability (observation) |
| 4 | `src/codegrasp/index.py` | The log's first line is a command that runs: `codegrasp index --repo <path>`. | predictability |
| 5 | `src/codegrasp/index.py` | `status` names the log in its `incomplete` reason when the stopped run recorded its cause. | experience |
| 6 | `README.md`, `docs/plans/INDEX-phase-1.md` | The docs say which lines the log holds, that a refused run leaves the old log, and when a message names the log. | predictability, cubic |

Validation: 455 tests pass, and pyflakes is clean. A mutation sweep bent nine guards, and a test caught each.

## Findings not applied

| # | File | Issue | Principle | Lens | Conf |
|---|---|---|---|---|---|
| 7 | `src/codegrasp/embed.py:28` | The other key messages (a bad key, HTTP 401 and 403) still speak only to a terminal user. | least-astonishment | predictability | 50 |
| 8 | `src/codegrasp/embed.py:24` | The missing-key message joins two readers in one sentence. | ux-design | experience | 50 |
| 9 | `src/codegrasp/index.py:110` | A stop with no report that still wrote the log could name it too. | look-and-feel | experience | 50 |
| 10 | `src/codegrasp/index.py:109` | `CodegraspError.__str__` could return the message once, instead of patching `args`. | framework-idiom | convention | 50 |

All four are below the confidence gate. #7 and #8 are wording choices for David, if he wants them.

## Tensions

- **#1:** the reviewed six-guard writer, against a simpler new-file writer. The new file also closes the case of a `.codegrasp` folder that becomes a link during a run.
- **#9:** one gate for the log note, against naming the log on every stop.

## Observations

- Each run replaces the log. An agent that retries at once replaces the failed run's log before a person reads it. Keeping one earlier log is the next step if that matters.
- A hard-linked log makes every command refuse the folder, and the message says to delete the whole folder, which loses a paid index. The message could name the linked file.
- The docs say "the shell that starts the agent", and the EP-05 plan says "the shell that starts the client". Pick one word when EP-05 merges main.

## Coverage

- **Config:** plugin defaults. No `.intense/` config was found from the repo up to `/`.
- **Config sources (auto):** 3 files: AGENTS.md, CLAUDE.md, and `.github/workflows/test.yml` (a note only).
- **Scope:** `6a9cd48..7c8bbcd`, 10 files, in a separate worktree. No untracked files.
- **Lens status:** predictability clean (3 findings), simplicity clean (1), convention clean (2), experience clean (3), architecture clean (1).
- **Suppressed:** 4 findings at anchor 50.
- **Note:** simplicity finished after the fixes began, and its point was checked against the final code.

## Verdict

Ready with fixes. Every applied fix is in `2612dc5`.
