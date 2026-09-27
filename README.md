# CodeGrasp

**What.** CodeGrasp gives a coding agent the context of a repo. It answers by meaning, by exact text, and, when a language server is installed, by symbol. Later it can also run checks and keep a note of what failed.

**Why.** The miss is cheaper to catch while planning than on the pull request. CodeGrasp is the piece that should replace Augment for "where is this handled," but only after the same questions show it is equal or better on hits, speed, and tokens. The brainstorm, the plan, the work, and the reviews stay in their own skills.

**How.** A local MCP server indexes the code and the docs in one checkout. Exact search uses ripgrep. Symbol lookup uses a language server, not IntelliJ. A team can later host that index on a stronger machine and refresh it when a branch is merged.

## Status

This repository is the plan. The command does not run yet.

The 2025 attempt is not this product. It tried to run a large embedding model on the Mac, then stopped. That history is on the branch `archive/2025-qodo-local-model`. Do not build on that code. The lesson is in the product requirements: use an embedding API, and split code by syntax.

The GitHub repo is private. The intended license, when David opens it, is MIT.

## Stack

| Piece | Choice |
|---|---|
| Form | A local MCP server, plus a command. Later, the same server on a team machine |
| Language | Python 3.12 or newer |
| Index store | One SQLite file in the target repo, gitignored |
| Embeddings | OpenRouter, model `voyage-code-4`, recorded in the index |
| Mutation check | The separate Mutineer gem, run as a check, not copied into this repo |
| Tests here | pytest |

This is not a Rails app. It does not own an application database.

## Docs

| Doc | What it decides |
|---|---|
| [docs/PRD.md](docs/PRD.md) | What CodeGrasp is, feature by feature |
| [docs/EPICS.md](docs/EPICS.md) | The work, in epics and stories |
| [docs/ROADMAP.md](docs/ROADMAP.md) | The order to build it |
| [AGENTS.md](AGENTS.md) | How any agent must work in this repo |
| [STATUS.md](STATUS.md) | Where the work stands |

## Roadmap at a glance

1. **Phase 1.** Meaning search, exact search, and symbol lookup, on one machine.
2. **Phase 2.** Lint, tests, and Mutineer, plus a finding stored against a file.
3. **Phase 3.** A shared index that updates when a branch is merged, and the same gate in GitHub.

## What you do next

Read [docs/PRD.md](docs/PRD.md). Phase 1 is the context layer. Do not start with the check runner.
