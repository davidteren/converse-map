# STATUS

**What this is:** CodeGrasp gives a coding agent one call to find the right place in a repo.
**What we finished:** The review of pull request #24, the agent connection, is done, and its fixes are pushed (EP-05, F-11).
**What you do next:** Decide issue #22, so the run log in pull request #21 can merge before pull request #24 (EP-05, F-11).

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

## Open questions for David

- The F-21 thread about how tokens are read, on pull request #15, is still open for your call.
- Pull request #24: the plan asks for a recorded Claude Code and Grok client check in the README. Nobody has run it yet.
- Pull request #24 now also refuses a first build that stopped early, and a server asks for a restart after an upgrade (issue #13). Say if either should change.
- Issue #12 is still a design call.
