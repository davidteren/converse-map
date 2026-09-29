# STATUS

**What this is:** CodeGrasp gives a coding agent one call to find the right place in a repo.
**What we finished:** Search indexed Miela for $0.29 and found the right file for each of four plain questions.
**What you do next:** Say "open the PR" to run the review gate and open the pull request (EP-04).

## Board

Use only these ids. They live in `docs/PRD.md`, `docs/EPICS.md`, and `docs/ROADMAP.md`.

| Id | Meaning |
|---|---|
| F-1 to F-21 | Features in the product requirements. F-21 is the Augment comparison. |
| EP-01 to EP-08 | Epics |
| Phase 1, Phase 2, Phase 3 | Build order in the roadmap |

The Phase 1 plans use these ids. Their worklist, in build order, is `docs/plans/INDEX-phase-1.md`.

Do not invent a second set of labels in chat.

## Open questions for David

- The INDEX says that on exit 2 the only stderr output is `codegrasp: <message>`. `index` can print progress lines before that line. Should the INDEX say so, as the README now does? See `docs/reviews/deep-review-ep-04-2026-09-29.md`, "Questions for David".
- The missing-key message says "restart the client", which suits the MCP server (EP-05) but not a terminal user. The INDEX fixes that wording. Should it change? See `docs/intent-engineering/20260929-105452-review-feat-ep-04-search.md`, #14.
- The F-21 thread about how tokens are read, on pull request #15, is still open for your call.
- Issue #12 is still a design call.
