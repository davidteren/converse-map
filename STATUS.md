# STATUS

**What this is:** CodeGrasp gives a coding agent one call to find the right place in a repo.
**What we finished:** The missing-key message keeps the key in the environment for a terminal and an agent, and a stopped index run names its log (issues #18 and #20).
**What you do next:** Review pull request #21, answer issue #22, then merge #21 before the agent connection (EP-05, F-11).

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
- Issue #20: every index run writes `.codegrasp/last-run.log`. A run that stops after it did work names that log at the end of its message, while the path still holds that run's log, so debugging can start there. A linked copy of the log (for example one kept with `ln`) never locks the folder: each run removes a link, a hard link, or a pipe at the log path and never follows it.

## Note for the EP-05 branch

After `feat/ep-05-mcp-server` merges `main`, its parity test `test_an_index_that_stops_early_says_how_far_it_got_and_that_it_resumes` fails once: a stopped run's message now ends with that repo's own log path. Map each repo's log path to one placeholder before the two messages are compared, and keep the check strict.

## Open questions for David

- Issue #22: the run log keeps only the latest run, and a run replaces it as soon as it takes the lock. A retry that is refused after the lock (for example, the index needs a rebuild) replaces the log that the previous stop message named. Start the log only once the run is accepted, keep one earlier log, or keep it as it is?


- The F-21 thread about how tokens are read, on pull request #15, is still open for your call.
- Issue #12 is still a design call.
