# STATUS

**What this is:** CodeGrasp gives a coding agent one call to find the right place in a repo.
**What we finished:** Each index run now keeps its own log, and the newest 10 stay, so a retry no longer replaces the log a stop message named (issue #22).
**What you do next:** Review and merge pull request #21, then merge `main` into the agent connection branch (EP-05, F-11).

## Board

Use only these ids. They live in `docs/PRD.md`, `docs/EPICS.md`, and `docs/ROADMAP.md`.

| Id | Meaning |
|---|---|
| F-1 to F-21 | Features in the product requirements. F-21 is the Augment comparison. |
| EP-01 to EP-08 | Epics |
| Phase 1, Phase 2, Phase 3 | Build order in the roadmap |

The Phase 1 plans use these ids. Their worklist, in build order, is `docs/plans/INDEX-phase-1.md`.

Do not invent a second set of labels in chat.

## Decisions on 2026-09-29

- Issue #17: the shared plan (INDEX) says `index` may print progress lines before the exit-2 message.
- Issue #18: keep the missing-key message that says to restart the client. Refine the wording later if a terminal user needs it.
- Issue #19: when search meets a new vector length first, only the vector lens fails. Keyword hits stay. `status` stays `ready` until an index run meets the change.
- Issue #20: when an index run stops partway on exit 2, the message says so and names what the run spent. With `--json`, the partial summary prints.

## Decisions on 2026-09-30

These replace the 2026-09-29 decisions on issues #18 and #20.

- Issue #18: David asked for a recommendation. The missing-key message now suits both readers, and it keeps the key in the environment, never in a client's settings file: "export it in your shell and run the command again, or export it in the shell that starts the agent and restart the agent".
- Issue #20: every index run writes `.codegrasp/last-run.log`. A run that stops after it did work can name that log at the end of its message (the INDEX gives the exact rule), so debugging can start there. A linked copy of the log (for example one kept with `ln`) never locks the folder: each run removes a link, a hard link, or a pipe at the log path and never follows it.

## Decisions on 2026-10-16

This replaces the log file and its link rule in the 2026-09-30 decision on issue #20.

- Issue #22: each `codegrasp index` run that takes the run lock writes its own log, `.codegrasp/logs/<UTC start time>.log`, also when it is refused after the lock. When that name is not later than the newest log's, the log takes one second after it, so names sort in run order. A new log removes the oldest, so the newest 10 stay. A stop message names that run's own log. A retry cannot remove it: it goes only when 10 newer logs exist. A stopped log describes only its own run. When the index is `incomplete`, `status` names the latest log, the newest one that is a file. A run refused before the lock (no key, a failed `--rebuild` key check, or another run going) still writes no log. Issue #25 (tokens, cost, and commit for each run and search) is separate.

## Note for the EP-05 branch

After `feat/ep-05-mcp-server` merges `main`, its parity test `test_an_index_that_stops_early_says_how_far_it_got_and_that_it_resumes` fails once: a stopped run's message now ends with that run's own log path, which holds the run's start time. Map each log path to one placeholder before the two messages are compared, and keep the check strict.

## Open questions for David

- The F-21 thread about how tokens are read, on pull request #15, is still open for your call.
- Issue #12 is still a design call.
