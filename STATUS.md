# STATUS

**What this is:** Map gives a coding agent one call to find the right place in a repo.
**What we finished:** `conv-map doctor`, `conv-map setup`, the install lines, and version 0.2.0 are built on the branch `feat/f-23-install-native`, with the suite green (F-23 pull request one).
**What you do next:** Run the review gate on that branch, then the manual client check for Claude Code, Codex, and Grok, then open the pull request (F-23).

## Board

Use only these ids. They live in `docs/PRD.md`, `docs/EPICS.md`, and `docs/ROADMAP.md`.

| Id | Meaning |
|---|---|
| F-1 to F-26 | Features in the product requirements. F-21 is the Augment comparison. F-22 is code and docs side by side. F-23 to F-26 are the release track: install in one step, the public comparison, the project site, and setup and usage skills. |
| EP-01 to EP-09 | Epics. EP-09 is release and adoption. |
| Phase 1, Phase 2, Phase 3 | Build order in the roadmap |
| Release track | F-23 to F-26, beside the phases. Its worklist is `docs/plans/INDEX-release.md`. |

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
- Issue #20: every index run writes `.conv-map/last-run.log`. A run that stops after it did work can name that log at the end of its message (the INDEX gives the exact rule), so debugging can start there. A linked copy of the log (for example one kept with `ln`) never locks the folder: each run removes a link, a hard link, or a pipe at the log path and never follows it.

## Decisions on 2026-10-16

This replaces the log file and its link rule in the 2026-09-30 decision on issue #20.

- Issue #22: each `conv-map index` run that takes the run lock writes its own log. This includes a run refused after the lock. The path is `.conv-map/logs/<UTC start time>.log`. When that name is not later than the newest log's name, the log takes one second after it. So names sort in run order. A new log removes the oldest, so the newest 10 stay. A stop message names that run's own log. A retry cannot remove it: it goes only when 10 newer logs exist. A stopped log describes only its own run. When the index is `incomplete`, `status` names the latest log, the newest one that is a file. A run refused before the lock still writes no log: no key, a failed `--rebuild` key check, or another run going. Issue #25 (tokens, cost, and commit for each run and search) is separate.

## Decisions on 2026-10-23

- The MCP tools `index`, `search`, and `status` take an optional repo path, so one server can serve any git repo. The home-folder refusal, the deny list, and the run lock stay. The key is never stored or printed.
- The index tool may run a first build and may resume a stopped build. A rebuild runs only when `rebuild` is true and `confirm` is the exact string `rebuild`.
- A tool result is one compact JSON text block and the same object as `structuredContent`. An error has `message` and `next`. An index result includes tokens and cost, or `unknown`.

## Decisions on 2026-12-02

- F-23 pull request one (#61): when a client's own `mcp add` fails, `conv-map setup` shows that client's error text, with the value of `OPENROUTER_API_KEY` hidden. Another token that a client quotes from its own config can still show. David accepted that, because the error is what a person needs to fix the registration.

## Open questions for David

- The F-21 thread about how tokens are read, on pull request #15, is still open for your call.
- EP-05 The agent connection (merged in pull request #24): the plan asks for a recorded Claude Code and Grok client check in the README. Nobody has run it or recorded it yet.
- EP-05 The agent connection: a server asks for a restart after an upgrade (issue #13). Say if that should change. The question about a refused first build is answered: on 2026-11-10 David allowed the `index` tool to start a first index and a rebuild (decision 5 in `docs/plans/INDEX-release.md`).
- Issue #12 is still a design call.
- The release track has open decisions in the table "Decisions for David" in `docs/plans/INDEX-release.md`. Two of them block work: the key in Docker (pull request two of F-23, install in one step), and the public repo for the question set (F-24, the public comparison).
