# Evals

**What.** A hand-run comparison of how Claude Code answers Rails questions from three sources, alone and combined.

**Why.** The harness needs a code-intel stack. This folder is the record of that choice. It is not a phase, and it does not add a feature. See [docs/ROADMAP.md](../docs/ROADMAP.md).

**Not the Augment bar.** F-21 in [docs/PRD.md](../docs/PRD.md) compares CodeGrasp with Augment on hits, query time, and tokens. These scenarios do not replace that record, and they do not drop Augment.

## Target

Every scenario says `{{TARGET_REPO}}`. That is a placeholder. David will fill it in later. Do not guess a repo, and do not hardcode one. Until he names it, do not run a scenario.

Substitute the absolute path of that checkout everywhere `{{TARGET_REPO}}` appears, including the prompt you paste. The rest of the prompt stays as written.

## Sources

| Source | What it is |
|---|---|
| RubyMine MCP | RubyMine's built-in MCP server (Settings, Tools, MCP Server). Rails tools need RubyMine 2025.3 or later. This is not the Claude Code JetBrains plugin's hidden `ide` server. |
| Ruby LSP | Shopify's Ruby LSP, reached from Claude Code by the official `ruby-lsp` plugin, or by Serena. One path per session. Both are this source. |
| CodeGrasp | This product, through `codegrasp serve`. The server the [README](../README.md) describes has three tools: `index`, `search`, and `status`. Search is keyword plus vector, and it returns a path, a line range, and a snippet. Exact search (F-17) and symbol lookup (F-18) are not built. Do not score a tool this repo does not ship. |

CodeGrasp does not claim Rails route or callback facts that only RubyMine can see (F-18). A language server is thinner than RubyMine (risk R6). Syntax chunks miss callbacks and `send` (risk R2). Say so when a result pretends otherwise.

SonarLint is an optional hygiene track in [matrix.md](matrix.md), beside the seven navigation configs, not a fourth way to find a symbol. Cost and self-host notes stay on the research board. They do not belong here, and they do not block the twelve navigation scenarios.

## Configs

Seven configs. The matrix is [matrix.md](matrix.md). Slugs are the filename token.

| Slug | Sources on |
|---|---|
| `baseline` | None of the three |
| `ruby-lsp` | Ruby LSP |
| `jetbrains` | RubyMine MCP |
| `codegrasp` | CodeGrasp |
| `ruby-lsp-codegrasp` | Ruby LSP and CodeGrasp |
| `jetbrains-codegrasp` | RubyMine MCP and CodeGrasp |
| `all` | All three |

## Run a scenario by hand

The steps are [RUNBOOK.md](RUNBOOK.md). Short form:

1. Substitute `{{TARGET_REPO}}`. Run the scenario's pin once. Write the gold into the result file before you open Claude Code.
2. Start a fresh Claude Code session inside that repo, with only the config's MCP servers connected. Paste the scenario's prompt block and nothing else.
3. Time the answer. Write the result file. Do not add the six scores into one number.

Same model, same pins, and the same day for all seven configs of one scenario. A later day needs a new pin note if the tree moved.

## Record a result

One file per run, under [results/](results/README.md):

`evals/results/YYYY-MM-DD-<scenario-id>-<config>.md`

Example: `evals/results/2026-10-23-s01-association-jetbrains.md`.

Score with [rubric.md](rubric.md). Copy the scenario's record block. A missing pin is a skip, not a pass. A run that uses a forbidden tool, edits the repo, or breaks the failure-scenario setup is invalid. Do not score an invalid run.

## Scenarios

| Id | File | Question |
|---|---|---|
| `s01-association` | [scenarios/s01-association.md](scenarios/s01-association.md) | Where an association is declared, and which class it points at |
| `s02-scope-concern` | [scenarios/s02-scope-concern.md](scenarios/s02-scope-concern.md) | Where a scope that lives in a concern is defined |
| `s03-delegate` | [scenarios/s03-delegate.md](scenarios/s03-delegate.md) | Where a delegated method is defined |
| `s04-dynamic-finder` | [scenarios/s04-dynamic-finder.md](scenarios/s04-dynamic-finder.md) | What a `find_by_*` call actually is |
| `s05-route-helper` | [scenarios/s05-route-helper.md](scenarios/s05-route-helper.md) | Where a route helper is declared, and which action it hits |
| `s06-zeitwerk` | [scenarios/s06-zeitwerk.md](scenarios/s06-zeitwerk.md) | Where a constant lives, and whether the path is Zeitwerk's default |
| `s07-authorization` | [scenarios/s07-authorization.md](scenarios/s07-authorization.md) | Where an action is authorized |
| `s08-callers` | [scenarios/s08-callers.md](scenarios/s08-callers.md) | Who calls a service |
| `s09-rename-blast` | [scenarios/s09-rename-blast.md](scenarios/s09-rename-blast.md) | Which files move if a model method is renamed |
| `s10-semantic-file` | [scenarios/s10-semantic-file.md](scenarios/s10-semantic-file.md) | Find the files for a feature described in words |
| `s11-failure-stale` | [scenarios/s11-failure-stale.md](scenarios/s11-failure-stale.md) | Stale index, and RubyMine not running |
| `s12-callback` | [scenarios/s12-callback.md](scenarios/s12-callback.md) | Where a model callback runs |
