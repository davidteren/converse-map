# CodeGrasp

**What.** CodeGrasp is a local check for work an agent does in a repository. Before the code, it finds the files and docs the work touches. After the code, it runs the checks you trust and says pass or fail.

**Why.** A green test run is not enough. The spec can miss the real code, and a passing suite can miss a one-line change. CodeGrasp keeps both checks on your machine, in one command.

**How.** You point CodeGrasp at a repo. It reads a small config file. It runs the checks you named, including Mutineer when that gem is installed. Later it also keeps a local search index of the code and the docs in that repo, and answers plain questions with a file and a line range.

## Status

This repository is the plan. The command does not run yet.

The 2025 attempt is not this product. It tried to run a large embedding model on the Mac, then stopped. That history is on the branch `archive/2025-qodo-local-model`. Do not build on that code. The lesson is in the product requirements: use an embedding API, and split code by syntax.

The GitHub repo is private. The intended license, when David opens it, is MIT.

## Stack

| Piece | Choice |
|---|---|
| Form | A local command, plus a local MCP server |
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

1. **Phase 1.** A command that runs lint, tests, and Mutineer, and exits pass or fail. No API key.
2. **Phase 2.** A local index of the code and the docs, and a search tool an agent can call.
3. **Phase 3.** The same gate in GitHub, a rerank step, and a check of a spec against the index.

## What you do next

Read [docs/PRD.md](docs/PRD.md), then build Phase 1 from [docs/ROADMAP.md](docs/ROADMAP.md). Do not start the index until the command can fail a bad check.
