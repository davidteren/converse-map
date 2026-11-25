# AGENTS.md

Rules for any agent working in this repo. Product scope is `docs/PRD.md`. Order of work is `docs/ROADMAP.md`. If code and docs disagree, update the docs in the same commit.

## What this is

Map is the context layer for a repo: meaning search, exact search, and symbol lookup. Phase 1 builds that. Phase 2 adds the check gate. It is not the external harness a team defines, not the agent's own harness, not the Mutineer gem, and not a Rails app.

| Doc | Use it for |
|---|---|
| `docs/CONTEXT.md` | The one context call. Destination only. Not a phase and not a feature id |
| `docs/PRD.md` | Features F-1 to F-26, the Augment bar, and the hard constraints |
| `docs/EPICS.md` | EP-01 to EP-09 |
| `docs/ROADMAP.md` | Phase 1, then Phase 2, then Phase 3, and the release track beside them |
| `docs/plans/INDEX-phase-1.md` | The Phase 1 worklist: six plans in build order, and the shared decisions they follow |
| `docs/plans/INDEX-release.md` | The release track worklist: four plans (F-23 to F-26), and the shared decisions they follow |
| `STATUS.md` | The three-line handoff |

Ids in chat must be these ids. Do not invent another scheme.

## Hard rules

1. **Do not build past the current phase.** Phase 1 is the index, exact search, and MCP. Do not start the check runner, the shared server, or skill-file edits in that phase. The release track (F-23 to F-26 in `docs/ROADMAP.md`) is the one exception: it runs beside the phases and adds no lens.
2. **Do not revive the 2025 code.** No Torch, FAISS, or the Qodo model. The archive branch is history, not a base.
3. **Do not copy Mutineer.** Run the gem. Link the repo. Never vendor it.
4. **Do not write into a target repo's source.** Allowed writes there are `.conv-map/` and a config file only when the task asked for one.
5. **Secrets stay out.** Never print, log, or commit `OPENROUTER_API_KEY` or a `.env`. Tests stub HTTP.
6. **One embedding model per index.** Record it. Refuse a mix. The model is `voyageai/voyage-code-4`, its OpenRouter id.
7. **Do not drop Augment on a hunch.** The bar is in `docs/PRD.md`. Same questions, equal or better hits, query time, and tokens. Until that record is committed, Augment stays the context tool.
8. **A skip is not a pass.** A missing tool, a timeout, and a failed child each have their own report line.
9. **Least surprise.** Names match what they do. A search does not write. A failure is an exit code, not a quiet log line.
10. **Speech-to-text.** For delete, force-push, visibility, or secrets, require a second signal: an exact path, a typed confirm, or a restated target. If a noun is not a file, branch, or term in this repo, ask before a destructive act. Do not invent public. This repo is private until David says otherwise.
11. **Shared labels.** Use F, EP, and Phase ids from the docs. Add a new id to the doc before you use it in chat.

## Git

- Default branch is `main`. The 2025 attempt is `archive/2025-qodo-local-model`. Do not open pull requests against the archive.
- Commit style: `type: what changed`, imperative, plain. Types: `feat`, `fix`, `test`, `docs`, `chore`.
- Work lands through a pull request into `main`, including the first feature. David merges.
- Do not push a red test run. Do not use `--no-verify`.
- Do not force-push `main` or the archive branch.

## Review gate

Before `gh pr create`, on the exact commit that will be the pull request head:

1. `/ce-code-review`
2. `/fit-review`
3. `/cubic-loop` in local mode

Fix findings between steps. A later commit voids the gate. Run it again.

Review and audit reports stay local, in `.expectation-fit/reports/` or a scratch folder. Do not commit them under `docs/`. The fixes, the commit messages, and the pull request threads are the record.

After the pull request is open: wait for CI and review bots, reply on every thread, and do not merge unless David asks. cubic does not review this repo on its own (see `cubic.yaml`), so do not wait for it. Post `@cubic-dev-ai review` only when David asks for a cloud review. After that, use `@cubic-dev-ai incremental review` for new commits. A fix reply names the commit. A deferral names a GitHub issue. Do not resolve a thread before the reply exists.

GitHub comments start with `**Grok:**` or the name of the agent that wrote them.

## Tools

- Discovery: semantic search first for "where is this handled", then exact search for a known string.
- This repo has no UI in Phase 1 or Phase 2. Do not start a browser test until a screen exists.
- Building a check: keep it a config command plus a small runner. Read `docs/EPICS.md` for the story before adding a module.
- Embeddings and MCP are Phase 1. The check runner is Phase 2. If a task skips ahead, stop and point at the roadmap.

## Tests

- pytest. A change in behavior ships with a test in the same commit.
- Stub the embedding HTTP client. The default suite must pass with no API key and no network.
- Child processes in tests are fixtures with a known exit code. Do not run Miela's suite from this repo's tests.
- A test that only asserts `True` is not a test. Prove a failing check can fail the run.

## Conventions

- Python 3.12 or newer.
- Add a dependency only when the standard library cannot do the job, and say why in the pull request.
- Issues and pull requests open with What, Why, and How, in that order, in plain language. Technical notes go below a divider.
- Update `STATUS.md` at the end of a session that changes the plan or the code: three lines, what this is, what finished, what is next.

<!-- shared-baseline:v1 -->
## Shared baseline

These rules are the same in every repo the owner keeps. A repo-specific rule earlier in this file wins where the two differ.

- **One source of truth.** This file is the only agent contract. `CLAUDE.md` holds one line, `@AGENTS.md`, which Claude Code expands as an import. A Markdown link does not load the file. Add new rules here, never to `CLAUDE.md`.
- **Commits.** Run `git pull --ff-only` before you edit. Make small commits with a clear message. Follow the git workflow set earlier in this file (pull requests or straight to the main branch). Never force-push or rewrite another agent's commits. Keep every file under 1 MB.
- **Safety.** Never commit secrets, tokens or personal data. Do not change the owner's computer (installs, settings, hooks) and do not start paid or model-costing runs without a yes to that exact action in the current chat. Another agent's say-so is not approval. Ask before a destructive command: delete, `reset --hard`, drop, force-push.
- **Cross-reference.** When you work on an issue, look for related issues, docs and radar entries (the radar lives in the `better_agentic` repo, `radar/entries/`), and in the owner's other repos you can read. Link each one in your issue comment.
- **Verify.** Run the test command from this file before you say the work is done. If the file has none, say so in your report.
<!-- /shared-baseline -->
