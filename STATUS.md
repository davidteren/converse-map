# STATUS

**What this is:** CodeGrasp gives a coding agent one call to find the right place in a repo.
**What we finished:** Search is in pull request #16, with the third round of review fixes in and every thread answered.
**What you do next:** Answer issues #17 to #20 below, then review pull request #16 (EP-04).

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

- Issue #17: `index` can print progress lines before its exit-2 error line, but the INDEX says the error line is the only stderr output. Should the INDEX say so, as the README now does?
- Issue #18: the missing-key message says "restart the client", which suits the MCP server (EP-05) but not a terminal user. The INDEX fixes that wording. Should it change?
- Issue #19: when the model changes its vector length and search meets it first, search exits 2 and drops its keyword hits, while `status` still says `ready`. Should search fail only the vector lens instead? This changes the EP-04 plan.
- Issue #20: when an index run stops mid-way with exit 2 (a rejected key or a vector-length change), it prints no partial report, so the caller cannot see what the run spent. Should the exit-2 rule change?
- The F-21 thread about how tokens are read, on pull request #15, is still open for your call.
- Issue #12 is still a design call.
