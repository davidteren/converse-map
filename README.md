# CodeGrasp

**What.** CodeGrasp gives a coding agent one call for the context of a repo. The call should return the place in the code, who uses it, what else moves, and the requirement when one was provided. The first build answers by meaning, by exact text, and, when a language server is installed, by symbol. The full picture is [docs/CONTEXT.md](docs/CONTEXT.md).

**Why.** The miss is cheaper to catch in an early stage than on the pull request. The lifecycle may be Compound Engineering, spec-driven development, or another agentic lifecycle. CodeGrasp is the piece that should replace Augment for "where is this handled," but only after the same questions show it is equal or better on hits, speed, and tokens. The skills of that lifecycle stay outside this repo.

**Where it sits.** The agent already has an internal harness. That harness can change when the model changes. CodeGrasp serves the external harness a team writes: a few skills, each pointed at one input. One example is Ablefy's spec-driven set: brainstorm, spec, implement epic, verify epic, and init docs. Many checks run under those names. The engineer recalls the names and the next step.

**How.** A local MCP server indexes the code and the docs in one checkout. Exact search uses ripgrep. Symbol lookup uses a language server, not IntelliJ. A team can later host that index on a stronger machine and refresh it when a branch is merged.

## Status

Phase 1 is in progress. The `codegrasp index`, `codegrasp status`, and `codegrasp search` commands run, and `codegrasp serve` exposes index, search, status, map and read to an agent. Exact search and symbol lookup are not built yet. The build order is in [docs/plans/INDEX-phase-1.md](docs/plans/INDEX-phase-1.md).

The 2025 attempt is not this product. It tried to run a large embedding model on the Mac, then stopped. That history is on the branch `archive/2025-qodo-local-model`. Do not build on that code. The lesson is in the product requirements: use an embedding API, and split code by syntax.

The GitHub repo is private. The intended license, when David opens it, is MIT.

## Install

CodeGrasp needs git and uv. uv finds or downloads Python 3.12. From a checkout of this repo:

```sh
uv tool install --editable .
```

uv puts the `codegrasp` command in its tool folder, usually `~/.local/bin`. If the shell cannot find the command, run `uv tool update-shell` and open a new terminal.

## First index

A person builds the first index in a terminal. `index` needs an OpenRouter key in the environment, because it embeds each chunk through OpenRouter:

```sh
export OPENROUTER_API_KEY=...   # your own key; CodeGrasp never prints or stores it
cd path/to/your/repo
codegrasp index
codegrasp status
```

With no key, `index` exits 2 and writes nothing, not even the `.codegrasp/` folder. A first build costs cents: on 2026-09-29, Miela, a Rails app of 7,384 chunks, took 106 seconds and 2.4 million tokens, for $0.29. The summary shows the real tokens and cost, or "unknown" when the API does not report them. A `--rebuild` first sends one tiny check request, which the summary does not count. Progress lines go to stderr, and stdout holds only the summary.

The index is one SQLite file, `.codegrasp/index.sqlite`, at the top of the repo. The folder holds a `.gitignore` of `*`, so git ignores it (CodeGrasp restores that file when it is missing or changed). It also holds `logs/`, with one log for each index run that took the run lock; the newest 10 stay. CodeGrasp writes nothing else in the repo. A later run splits only new and changed files again, and it drops files that are gone. To start from scratch, delete the `.codegrasp/` folder and run `codegrasp index` again.

A later run embeds only the chunks of new and changed files, so a one-line edit re-embeds that one file. If a run stops early, for example on a rate limit, the files it finished stay in the index, and the next `codegrasp index` embeds only what is left. If the key is rejected during the run, or the model starts to return vectors of another length, the run stops with exit 2. The message says the run stopped partway, and it names the files finished, the chunks embedded, the tokens, and the cost.

Each index run that takes the run lock writes its own log in `.codegrasp/logs/`. To find the log of a stopped run, read the end of its message. A run can stop partway: exit 1, or the partway exit 2 above. Then its message ends with the path of its own log. It names the log only while that path still holds it. A run that cannot write its log names none. When the index is `incomplete`, `status` names the latest run log. That is the newest log that is a file and not a symbolic link. Among the dated names in the folder, the last one is the newest log. To resume a stopped run, even a stopped `--rebuild`, run `codegrasp index`.

A log is named by the run's UTC start time, for example `2026-10-16T19-05-12Z.log`. Sometimes that name is not later than the newest log's name. This happens for a second run in the same second, or after the clock moved back. Then the log takes one second after the newest log's time, so the names always sort in run order. The first line of the log holds the real start time and the run's options as a `codegrasp index` command. Then come the progress lines after the lock, each with its time. The `--rebuild` key check comes before the lock, so it is not in the log. Last come how the run ended and the run's report, when it has one. A run cut short by Ctrl-C or an unexpected error logs only how it stopped. The log of a killed run just stops. A run refused after the lock writes its own log too. An example is a run that finds that the index needs a rebuild. So a retry never replaces the log of the run before. A run refused before the lock writes no log: no key, a failed `--rebuild` key check, or another run going. When a run makes its log, it removes the oldest logs, so the newest 10 stay. It removes only names of that form, so a file that you save there under another name stays.

## Search

```sh
codegrasp search "where are invoices totalled"
codegrasp search where are invoices totalled --limit 3 --json
```

`search` answers a plain question with places in the repo: a path, a line range, and a snippet. Two lenses look, and their hits are merged into one list:

- `keyword` finds chunks that share words with the question, through SQLite's full-text index. It leaves out question words such as "where", "is", and "the", and its note names the words it left out. A question of only such words leaves it nothing to search, so it is `skipped`.
- `vector` finds chunks whose meaning is close to the question. It sends the question, and only the question, to OpenRouter.

When a code file and a Markdown note or test file match about equally well, the code file ranks first. A note or test that matches clearly better still wins. A test file here is a Ruby or Python test (`_test.rb`, `_spec.rb`, `_test.py`, `test_*.py`) or any file under a top-level `test`, `tests`, or `spec` folder. Outside those folders, test files in other languages, such as `foo.test.ts`, keep their full score.

A file on the deny list never comes back as a hit. This holds even when the deny list grew after the last index run. Quote the question, or put `--` before it, when a word in it starts with `-`.

`--limit N` sets the most hits, from 1 to 50 (default 8). Each hit carries `path`, `start_line`, `end_line`, `snippet`, `found_by` (the lenses that found it), `kind`, `name` (the symbol or heading, or null), and `truncated`. A snippet holds at most 30 lines and 2,000 characters; when it is cut, `truncated` is true, and the line range still covers the whole chunk.

Each lens reports a status:

| Status | Meaning |
|---|---|
| `answered` | The lens ran. A `note` says what it left out, or that an index run stopped early or is still running, so results may miss files. |
| `skipped` | The lens did not run. The vector lens has no `OPENROUTER_API_KEY`, or the question left the keyword lens no search words. The reason says which. The other lens still answers. |
| `timeout` | OpenRouter did not answer in time (15 seconds, two attempts). |
| `failed` | The lens could not run. The reason says why. |

Search exits 0 when at least one lens answered, 1 when none did, and 2 for bad use or bad setup, such as no index, an index that needs a rebuild, or a limit out of range. It never changes the index. If the model starts to return vectors of another length, and search meets that change first, only the vector lens fails, and it says to rebuild. Keyword hits still come back. Search never writes, so `status` keeps saying `ready` until an index run embeds a changed file and meets the new length.

## Map a research or documentation checkout locally

The explicit local mode builds the same keyword index without an API key or a network call. It works on a Git checkout of notes as well as code. The default embedding workflow above is unchanged.

```sh
codegrasp index --repo /path/to/research --keyword-only --json
codegrasp map --repo /path/to/research --limit 20 --json
codegrasp map --repo /path/to/research --path planning-methods --json
codegrasp search "breadboard affordances" --repo /path/to/research --keyword-only --profile documents --path planning-methods --limit 5 --json
codegrasp read planning-methods/example/START.md --repo /path/to/research --start-line 1 --end-line 80 --json
```

Replace the example read path with an indexed path returned by the map or search. `--path` accepts a relative file or directory; it is applied before ranking. `--profile documents` gives notes the same weight as code. `--keyword-only` guarantees that index and search do not call the embedding service, even when a key is present.

The map uses actual directory names and Markdown headings. These are observed labels, not inferred topics. It reports indexed, skipped, denied and unindexed counts. It returns immediate children, with `pagination.next_offset` for the next page. A map describes the index snapshot; it does not claim that all current content is fresh or understood.

Read checks the current source hash before returning text. Changed files require an explicit refresh. Reads default to 80 lines and 12,000 characters, with maximums of 200 lines and 20,000 characters. Follow `next_start_line` for more. If a character limit cuts a line, the next request repeats that line; increase `--max-chars` when necessary. Search snippets carry `source_sha256`, the indexed source hash, and can be stale until a refresh. Deep reads refuse stale content.

Local indexes store absent vectors as missing values. Status reports embedded and unembedded chunk counts. A later ordinary terminal `codegrasp index` backfills missing vectors and **uploads those chunks to OpenRouter**. Do that only when you intend to enable embeddings. A local first build does not authorize paid backfill through MCP.

Index writes upgrade schema 2 to schema 3 transactionally. Existing vectors and keyword rows are retained. Older CodeGrasp versions cannot read schema 3; update all clients before writing with this version. Map, read, status and search do not migrate the index.

A first local build on David's research checkout on 29 October 2026 took 13.54 seconds. Git listed 11,622 files; 1,702 files produced 6,688 chunks. The remaining 9,920 were skipped: 9,760 had long generated lines, 123 were binary, 36 exceeded the size cap and one was minified. This is preparation time on one machine, not proof of retrieval accuracy or complete semantic coverage. No model tokens or provider cost were incurred.

## Use from an agent

An agent calls CodeGrasp through the local MCP server. The server has five tools: `index`, `search`, `status`, `map`, and `read`. Each one returns the same JSON as its command when the command finishes. When `index` stops partway, the tool returns the command's error sentence. That sentence says how far the run got and that the next run resumes. With `--json`, the command also prints the partial summary. The tool returns only the sentence, not that summary.

1. Install the command, as in the Install section.
2. Export `OPENROUTER_API_KEY` in your terminal and in the shell that starts the client. The key stays in that environment. Do not put it in a config file.
3. Build the first index in a terminal with `codegrasp index`. The `index` tool will not do that first build. It also will not finish a first build or a `--rebuild` that stopped early, because each sends the repo's code to OpenRouter. When the index needs a rebuild, the `index` tool says so and does not start, even when the key is missing. A person runs `codegrasp index --rebuild` in a terminal.
4. Add the server at user scope, so the client does not write a file into the repo. These commands pass no `--repo`. They work when the client starts inside the repo. If the client starts outside the repo, use the `--repo` commands below. After you connect, `status` must name the repo you indexed. A different repo means you register that repo again with `--repo`.

Claude Code:

```sh
claude mcp add --scope user codegrasp -- codegrasp serve
```

Grok:

```sh
grok mcp add codegrasp codegrasp -- serve
```

Do not pass the key with `--env` or `-e`. The client would store it in plain text. Do not use project scope. Project scope writes a file into the repo.

If a client starts the server outside the project, register that repo on its own. For Claude Code, run this inside the repo. Local scope lives in `~/.claude.json`, not in the repo.

```sh
claude mcp add --scope local codegrasp -- codegrasp serve --repo "$PWD"
```

For Grok, add one user-scope entry for that repo. Grok keeps one entry per name. A second repo needs its own name, or the user-scope command that passes no `--repo`, while the client is inside that repo.

```sh
grok mcp add codegrasp codegrasp -- serve --repo "$PWD"
```

5. Ask the agent to call `status`. Check the served repo, the model name, and the `keyword` and `vector` entries before you rely on the connection.

A long refresh can outlast the client's wait. Call `status` after the client stops waiting. While a run still holds the lock, status says `indexing`.

Claude Code aborts a stdio tool that sends no progress for 30 minutes. That window is `CLAUDE_CODE_MCP_TOOL_IDLE_TIMEOUT`, in milliseconds. Set it to `0` to turn the check off. `MCP_TOOL_TIMEOUT` is a separate limit. Its default is about 28 hours, so raising it does not change the idle window. A per-server `timeout`, in milliseconds, is a hard cap on one call. On Claude Code 2.1.203 or later, a value of at least 1000 also keeps the idle check from ending the call sooner than that cap. This server sends no progress.

Grok's `tool_timeout_sec` for that server defaults to 6000 seconds. Set it on the server entry in `~/.grok/config.toml`.

After you upgrade CodeGrasp, or change the checkout you installed it from (a pull, a branch switch, or an edit under `src/codegrasp/`), restart the client. Until then, every tool returns an error that asks for the restart, because the running server still holds the old code.

The server exits 0 when the client closes it. If an `index` call is still running, the process ends after that call. `serve --repo` on a folder that is not a git repo exits 2. Without `--repo`, outside a git repo, the server still starts, and every tool returns an error that names the folder. Any other failure to resolve the current folder is kept word for word in that tool error. Stdout carries only the protocol.

## Commands and exit codes

| Command | What it does |
|---|---|
| `codegrasp index [--repo PATH] [--rebuild] [--json]` | Builds the index, or brings it up to date. `--rebuild` first sends one tiny request, so a bad key, no credits, or no network deletes nothing. Then it deletes the index, builds it again, and re-embeds every chunk. |
| `codegrasp search QUESTION [--repo PATH] [--limit N] [--json]` | Finds the places that answer a question, from the keyword and vector lenses. It never changes the index. |
| `codegrasp status [--repo PATH] [--json]` | Reports the state of the index. It never changes the index. SQLite may add its `-wal` and `-shm` side files. |
| `codegrasp serve [--repo PATH]` | Runs the local MCP server for one repo. Stdout carries only the protocol. |

`--repo` takes any folder inside the repo. For `index`, `search`, and `status`, the default is the current folder. `--json` prints one JSON object for those three commands. Without `--json`, each of them prints one fact per line, as `label: value`. `serve` has no `--json` flag. Its stdout carries only the protocol.

`status` reports one state. Each state except `ready` has a reason that names the next step.

| State | Meaning |
|---|---|
| `missing` | There is no index yet. |
| `indexing` | An index run is in progress. |
| `incomplete` | An index run stopped early, and no run has finished since. The reason names the cause when a run recorded one, such as a rejected key. |
| `needs_rebuild` | The index needs a rebuild when: it was built with another schema version, another embedding model, or other chunk rules; an index run found that the model now returns vectors of another length; it is not a readable index; or git tracks files under `.codegrasp/`. The reason names the cause and the next step. For a model, chunk-rule, or vector-length change, it also gives the size of the rebuild. A model change always needs `codegrasp index --rebuild`: CodeGrasp never mixes two models in one index. |
| `ready` | The index is complete: the last index run that changed it finished. A later run that stopped before it changed anything leaves `ready`. If that run took the run lock, its own log says that it stopped. |

`status` also names the embedding model and the vector length of the index, and gives one entry per lens, `keyword` and `vector`, each with `available` true or false and a reason when false. With `missing` or `needs_rebuild`, no lens can be asked, and neither can one while a run holds the lock before there is a readable index. `vector` is unavailable when `OPENROUTER_API_KEY` is not set. `status` finds all this out without a network call.

| Exit code | Meaning |
|---|---|
| 0 | The command ran. `status` exits 0 in each of its five states, `needs_rebuild` included. |
| 1 | The command started and could not finish. For `index`, the run stopped, for example because OpenRouter kept failing or the disk is full. The message says how far the run got, as "stopped after 40 of 120 changed files", and can name the run log, and the next `codegrasp index` finishes the work. With `--json`, stdout also holds the counts so far. For `search`, no lens answered; the result still prints, with each lens's reason. |
| 2 | Bad use or bad setup. For `index`, `search`, and `status`: a folder that is not in a git repo, a home folder, a `.codegrasp` that is a link or that git tracks, an index file that cannot be opened, or an index that needs a rebuild. For `serve`, `--repo` exits 2 when the folder cannot be resolved. That includes a folder that is not a git repo, the home folder, and a folder git cannot use. Without `--repo`, `serve` still starts and exits 0 when the client closes it, and every tool returns that failure. When the folder is not a git repo, the tool error names the folder. For `index`: no `OPENROUTER_API_KEY`, a key with a space or a line break in it, a key that OpenRouter rejects or a request that it refuses (HTTP 401 or 403), a `--rebuild` whose first check request fails (it deletes nothing), a SQLite older than 3.42 or without FTS5, a checkout that CodeGrasp cannot write to, or another index run in progress. For `search`: an empty question, a `--limit` outside 1 to 50, no index yet, or a run that has not made the index file yet. For `search`, a key that cannot be used fails only the vector lens. A question vector whose length does not match the index also fails only the vector lens, and the keyword hits still come back. `status` exits 2 only for bad setup, never for a state. Stderr ends with `codegrasp: <message>` (`index` may print its progress lines before it). Stdout is empty, also with `--json`, except when `index` stops after it has already done work because the key was rejected or the vector length changed. That message says the run stopped partway and what it spent, and can name the run log, and with `--json` stdout holds the partial summary. A usage error prints the usage line instead. |

## What CodeGrasp never reads and what the index skips

CodeGrasp lists a repo's files with git: tracked files, plus untracked files that the repo's `.gitignore` does not exclude. Untracked files also follow the machine's global git excludes file, so they can differ between machines. Tracked files are the same everywhere.

### Never read

No lens opens these files, and their contents never appear in any output. The index report only counts them. The patterns follow gitignore rules: a leading `**/` matches at any depth; otherwise a leading slash, or a slash inside a pattern, anchors it at the repo root; a trailing slash means a folder at any depth; any other pattern matches a file or folder name at any depth, and a matching folder covers everything below it. Matching ignores letter case, so `.ENV` counts as `.env`.

| Category | Patterns |
|---|---|
| Secret | `.env*`, `*.env`, `*.pem`, `*.key`, `*.p12`, `*.pfx`, `*.p8`, `*.ppk`, `id_rsa*`, `id_ed25519*`, `id_ecdsa*`, `id_dsa*`, `.npmrc`, `.netrc`, `.pgpass`, `.git-credentials`, `.pypirc`, `*.yml.enc`, `database.yml`, `application.yml`, `secrets.yml`, `secrets.yaml`, `secrets.json`, `.htpasswd`, `*.jks`, `*.keystore`, `*.tfvars`, `*.tfvars.json`, `*.tfstate*`, `*credentials*.json`, `*service-account*.json`, `*firebase-adminsdk*.json`, `.dockercfg`, `.aws/`, `.ssh/`, `.docker/`, `.kube/`, `.bundle/`, `**/.kamal/secrets*` |
| Dependency or build output | `/vendor/`, `/tmp/`, `/log/`, `/coverage/`, `/build/`, `/dist/`, `/public/assets/`, `/public/packs/`, `node_modules/` |
| Tool folder | `.git/`, `.codegrasp/`, `.ruby-lsp/` |

`*.key` covers Rails `config/master.key` and `config/credentials/*.key`. `*.yml.enc` covers Rails encrypted credentials. `database.yml` and `application.yml` are on the list at any depth, because many apps, engines, and monorepo apps keep passwords in them, and a later embedding step will send indexed file text to a service. `**/.kamal/secrets*` covers Kamal's secrets files at any depth, which may hold passwords when they do not use a secrets helper. The root folders carry a leading slash, so source folders such as `app/models/log/` stay visible.

### Skipped by the index

The index does not split these files into chunks. They are not secret. These name rules also ignore letter case.

- Lockfiles: `Gemfile.lock`, `package-lock.json`, `yarn.lock`, `pnpm-lock.yaml`, `uv.lock`, `poetry.lock`, `Cargo.lock`, `composer.lock`.
- Minified files and source maps (`*.min.js`, `*.min.css`, `*.map`), and SVG images (`*.svg`).
- Files over 1 MB, binary files (a NUL byte in the first 8 KB), and files that are not UTF-8.
- Files with a line longer than 6,000 characters. Such a file is almost always minified or generated, and that line would not fit in one chunk.
- Files whose name is not valid UTF-8, which Linux allows. The report counts them, but the index cannot store them.
- Symlinks, paths that go through a symlinked folder, submodules, nested git repos, and anything else that is not a regular file inside the repo. CodeGrasp follows no link when it reads a file.
- Files the operating system does not let CodeGrasp read.

Markdown splits on ATX headings (`#` to `######`) only. A setext heading, a line underlined with `===` or `---`, stays inside the section above it.

## What leaves the machine

`--keyword-only` index/search and the map/read commands make no API request. Their MCP equivalents use `keyword_only: true`. Local files remain in the ignored `.codegrasp` cache. The defaults below still apply when embeddings are enabled.

- The default `codegrasp index`, and the default `index` tool, send the text of every file they index to OpenRouter, which passes it to Voyage AI to make the vectors. Each chunk goes with its path and its symbol or heading.
- Files on the deny list above never leave the machine: CodeGrasp never opens them.
- The deny list works on file names. A secret written into an ordinary source file, such as an initializer, is indexed and sent like any other text.
- The default `codegrasp search`, and the default `search` tool, send only the question to OpenRouter, to embed it. It sends no file text.
- Every request asks OpenRouter to route only to providers that do not keep their inputs (`provider.data_collection = deny`). The live check on 2026-09-29 showed that this routing works for `voyageai/voyage-code-4`.
- CodeGrasp adds Voyage's documented query and document prefixes itself and never sends Voyage's `input_type` flag. The live check found the same vectors either way.
- `scripts/openrouter_live_check.py` reruns that check. It sends only made-up text, never your code, and costs well under one cent. It exits 1 when OpenRouter refuses the no-collection routing. Run it again whenever the model changes.

## Stack

| Piece | Choice |
|---|---|
| Form | A local MCP server, plus a command. Later, the same server on a team machine |
| Language | Python 3.12 or newer, with SQLite 3.42 or newer (FTS5 and its secure-delete option) |
| Index store | One SQLite file in the target repo, gitignored |
| Embeddings | OpenRouter, model `voyageai/voyage-code-4`, recorded in the index |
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

Install CodeGrasp and build a first index of a repo you know (see "First index"). Phase 1 is the context layer. Do not start with the check runner.
