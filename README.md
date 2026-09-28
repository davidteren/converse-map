# CodeGrasp

**What.** CodeGrasp gives a coding agent one call for the context of a repo. The call should return the place in the code, who uses it, what else moves, and the requirement when one was provided. The first build answers by meaning, by exact text, and, when a language server is installed, by symbol. The full picture is [docs/CONTEXT.md](docs/CONTEXT.md).

**Why.** The miss is cheaper to catch in an early stage than on the pull request. The lifecycle may be Compound Engineering, spec-driven development, or another agentic lifecycle. CodeGrasp is the piece that should replace Augment for "where is this handled," but only after the same questions show it is equal or better on hits, speed, and tokens. The skills of that lifecycle stay outside this repo.

**Where it sits.** The agent already has an internal harness. That harness can change when the model changes. CodeGrasp serves the external harness a team writes: a few skills, each pointed at one input. One example is Ablefy's spec-driven set: brainstorm, spec, implement epic, verify epic, and init docs. Many checks run under those names. The engineer recalls the names and the next step.

**How.** A local MCP server indexes the code and the docs in one checkout. Exact search uses ripgrep. Symbol lookup uses a language server, not IntelliJ. A team can later host that index on a stronger machine and refresh it when a branch is merged.

## Status

This repository is the plan. The command does not run yet.

The 2025 attempt is not this product. It tried to run a large embedding model on the Mac, then stopped. That history is on the branch `archive/2025-qodo-local-model`. Do not build on that code. The lesson is in the product requirements: use an embedding API, and split code by syntax.

The GitHub repo is private. The intended license, when David opens it, is MIT.

## What CodeGrasp never reads and what the index skips

CodeGrasp lists a repo's files with git: tracked files, plus untracked files that the repo's `.gitignore` does not exclude. Untracked files also follow the machine's global git excludes file, so they can differ between machines. Tracked files are the same everywhere.

### Never read

No lens opens these files, and their contents never appear in any output. The index report only counts them. The patterns follow gitignore rules: a leading slash, or a slash inside a pattern, anchors it at the repo root; a trailing slash means a folder at any depth; any other pattern matches a file name at any depth.

| Category | Patterns |
|---|---|
| Secret | `.env*`, `*.env`, `*.pem`, `*.key`, `*.p12`, `*.pfx`, `id_rsa*`, `id_ed25519*`, `.npmrc`, `.netrc`, `.pgpass`, `*.yml.enc`, `config/database.yml`, `secrets.yml`, `.htpasswd`, `*.jks`, `*.keystore`, `*.tfvars`, `*credentials*.json`, `*service-account*.json`, `.aws/`, `.docker/`, `.bundle/` |
| Dependency or build output | `/vendor/`, `/tmp/`, `/log/`, `/coverage/`, `/build/`, `/dist/`, `/public/assets/`, `/public/packs/`, `node_modules/` |
| Tool folder | `.git/`, `.codegrasp/`, `.ruby-lsp/` |

`*.key` covers Rails `config/master.key` and `config/credentials/*.key`. `*.yml.enc` covers Rails encrypted credentials. `config/database.yml` is on the list because many apps keep passwords there, and indexing sends file text to an embedding service. The root folders carry a leading slash, so source folders such as `app/models/log/` stay visible.

### Skipped by the index

The index does not split these files into chunks. They are not secret.

- Lockfiles: `Gemfile.lock`, `package-lock.json`, `yarn.lock`, `pnpm-lock.yaml`, `uv.lock`, `poetry.lock`, `Cargo.lock`, `composer.lock`.
- Minified files and source maps (`*.min.js`, `*.min.css`, `*.map`), and SVG images (`*.svg`).
- Files over 1 MB, binary files (a NUL byte in the first 8 KB), and files that are not UTF-8.
- Symlinks, submodules, and anything else that is not a regular file inside the repo.
- Files the operating system does not let CodeGrasp read.

Markdown splits on ATX headings (`#` to `######`) only. A setext heading, a line underlined with `===` or `---`, stays inside the section above it.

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
| [docs/CONTEXT.md](docs/CONTEXT.md) | The one call we want an agent to make. The destination, not the build order |
| [docs/PRD.md](docs/PRD.md) | What is scheduled, feature by feature |
| [docs/EPICS.md](docs/EPICS.md) | The work, in epics and stories |
| [docs/ROADMAP.md](docs/ROADMAP.md) | The order to build it |
| [docs/plans/INDEX-phase-1.md](docs/plans/INDEX-phase-1.md) | The Phase 1 plans, in build order, and the decisions they share |
| [AGENTS.md](AGENTS.md) | How any agent must work in this repo |
| [STATUS.md](STATUS.md) | Where the work stands |

## Roadmap at a glance

1. **Phase 1.** Meaning search, exact search, and symbol lookup, on one machine.
2. **Phase 2.** Lint, tests, and Mutineer, plus a finding stored against a file.
3. **Phase 3.** A shared index that updates when a branch is merged, and the same gate in GitHub.

## What you do next

Read [docs/PRD.md](docs/PRD.md). Phase 1 is the context layer. Do not start with the check runner.
