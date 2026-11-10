# Phase 1 plan index

**What.** This is the worklist for Phase 1 in [docs/ROADMAP.md](../ROADMAP.md): the context layer on one machine. It lists six plans in build order. Each plan is one branch and one pull request.

**Why.** Phase 1 is too big for one plan. Small plans keep each pull request small enough to review well. The order follows the "Depends on" lines in [docs/EPICS.md](../EPICS.md).

**How.** Work the list from top to bottom. Each plan names its files, its tests, and its done-when checks. The shared decisions below apply to every plan. If a plan and this index disagree, fix one of them in the same commit.

Ids here are the board ids only: F-1 to F-26 ([docs/PRD.md](../PRD.md)), EP-01 to EP-09 ([docs/EPICS.md](../EPICS.md)), and Phase 1 to Phase 3 ([docs/ROADMAP.md](../ROADMAP.md)). The plans add no other ids. A plan names its parts with a board id and a plain title.

---

## Worklist

Gate for every plan, on the exact commit that becomes the pull request head:

1. The local suite passes with no API key and no network: `uv run pytest`.
2. The review gate in [AGENTS.md](../../AGENTS.md): `/ce-code-review`, then `/fit-review`, then `/cubic-loop` in local mode.

- [ ] **F-21 question set.** Draft the Miela questions from merged Miela pull requests, in a session with no MCP servers connected. Commit them on the branch `eval/f21-questions` and open a pull request. David reviews and approves it, but merges it only with the run, so nobody who builds EP-03 to F-18 reads the answer key. No code. It can start now. Put the set at `benchmark/augment/questions.toml`, with the header keys `repo` and `commit`, as the first unit of the F-24 plan says. The F-21 plan still names the old folder and the old keys. Plan: [F-21 plan](2026-09-28-006-feat-f-21-augment-comparison-plan.md), first part.
- [x] **EP-03 The local index (F-6, F-7, F-8).** Owns the Python package, the test run, CI, the walk and its deny list, the chunkers, the SQLite store, the index run, and the `index` and `status` commands. Plan: [EP-03 plan](2026-09-28-001-feat-ep-03-local-index-plan.md). Merged in pull request #15.
- [x] **EP-04 Search (F-9, F-10).** Owns embeddings through OpenRouter, the vectors, keyword search, the merged result, the `search` command, and the refusal to mix models. Needs EP-03. Plan: [EP-04 plan](2026-09-28-002-feat-ep-04-search-plan.md). Merged in pull request #16.
- [x] **EP-05 The agent connection (F-11).** Owns the stdio MCP server with the index, search, and status tools, and the install lines for Claude and Grok. Needs EP-04. Plan: [EP-05 plan](2026-09-28-003-feat-ep-05-mcp-server-plan.md). Merged in pull request #24.
- [x] **F-17 Exact search (EP-07).** Owns the ripgrep lens as a command and as a tool on the same server, and adds ripgrep to CI. Merged in pull request #26. Needs EP-05. Plan: [F-17 plan](2026-09-28-004-feat-f-17-exact-search-plan.md).
- [ ] **F-18 Symbol lookup (EP-07).** Owns the language server lens as a command and as a tool, and the AGENTS.md and PRD change that allows a named server's own folder. Needs F-17, because both change the same command and server files. Plan: [F-18 plan](2026-09-28-005-feat-f-18-symbol-lookup-plan.md).
- [ ] **F-21 run and record.** Ask Augment and Map the same questions over MCP, and commit the question set, the results, and the verdict against the Augment bar. Needs F-18 merged, the approved question set, and the work item "F-24 table, harness, and page" in [the release index](INDEX-release.md). David decided on 2026-11-10 that this run uses the harness of F-24 (the public comparison). Do not build the harness that the F-21 plan describes: the first unit of the F-24 plan amends that plan. Plan: [F-21 plan](2026-09-28-006-feat-f-21-augment-comparison-plan.md), second part.

**Phase 1 is done when** the exit line in docs/ROADMAP.md holds: from MCP, a plain question returns a file and a line range; an exact string search works; with a language server installed, you can ask where a symbol is defined; a one-line edit does not re-embed the rest of the repo; and the F-21 record is committed. Augment stays in use until that record meets the bar in docs/PRD.md.

---

## Decisions made on 2026-09-28

David made these decisions while the plans were written.

1. **Six plans, one pull request each.** F-17 and F-18 are the two halves of EP-07. F-21 has one plan with two parts.
2. **Symbol lookup starts Solargraph by default.** David first chose Ruby LSP. He changed the choice after the F-18 draft found three facts: Ruby LSP's Rails add-on boots a Rails app with `rails runner` and connects to its database, and no setting turns that off; Ruby LSP's symbol search leaves out private methods; and it does not name a method's class. Solargraph does not boot the app, does not touch its database, creates nothing in the repo, names the class, and includes private methods. Like other Ruby tooling, it does evaluate the repo's `Gemfile` and gemspecs in a child Ruby process, and it loads plugins named in the repo's `.solargraph.yml`. So symbol lookup should point only at a repo you trust. Ruby LSP runs only when the person names it with `--lsp-command`. The F-18 pull request changes hard rule 4 in AGENTS.md and constraint 3 in docs/PRD.md to allow a language server's own folder, only when the person named that server.
3. **The F-21 questions come from merged Miela pull requests.** An agent drafts each question from a pull request's goal. The expected files are the main source files that hold the behavior, not every file the pull request changed. David approves the list before any tool runs.

### Decision still open

- **Sending code when OpenRouter cannot promise no data collection.** The EP-04 live check tests OpenRouter's `data_collection: deny` routing for this model. If it works, every request carries it. If it does not, the implementer stops, and David decides before any Miela code is sent.

---

## Facts checked on 2026-09-28

The plans rest on these facts. Each one was checked on this machine or at the source on that date. The validation pass checked the rows marked "run" by running code.

| Fact | What we found | Where it matters |
|---|---|---|
| Embedding model id | OpenRouter serves `voyageai/voyage-code-4`. The docs say `voyage-code-4`, which is the Voyage name, not the OpenRouter id. Released 2026-08-13. Context 32,000 tokens. 1024 dimensions by default (256, 512, and 2048 also). $0.12 per million tokens. | EP-04 |
| Embedding endpoint | `POST https://openrouter.ai/api/v1/embeddings`, OpenAI-compatible: `model`, `input` (a string or a list), `encoding_format`, and `provider` routing, which includes `data_collection`. The response has `data` and `usage`, and `usage` holds `cost` (found by the EP-04 live check on 2026-09-29). | EP-04 |
| Query and document prefix | Voyage documents its `input_type` flag as a fixed prefix: queries get "Represent the query for retrieving supporting documents: " and documents get "Represent the document for retrieval: ". Whether OpenRouter forwards the flag is not settled, so Map adds the prefix itself and never sends the flag. | EP-04 |
| Ruby parser (run) | tree-sitter 0.26.0 with tree-sitter-ruby 0.23.1 parses Ruby 3.4 with no errors, including one-line `def x = y` methods. Node types: `class`, `module`, `method`, `singleton_method`, `singleton_class` (for `class << self`), `call`, and `do_block` (so `included do ... def x ... end end` is `call`, then `do_block`, then `method`). A broken file gives an `ERROR` node, not an exception. | EP-03 |
| Vector search speed (run) | Plain Python scored and ranked 8,000 vectors of 1024 floats in about 0.23 seconds. At 30,000 vectors it is about 0.84 seconds. No numpy needed at Miela's size. | EP-04 |
| Miela size | 1,261 tracked files: 484 Ruby files (about 1,400 methods), 245 Markdown files (about 4,300 headings), 120 ERB views, 60 JavaScript and TypeScript files. That is roughly 8,000 chunks. Miela pins Ruby 3.4.8. | EP-03, EP-04, F-18, F-21 |
| SQLite (run) | Homebrew Python 3.12.13 ships SQLite 3.53.2 with FTS5. `INSERT OR REPLACE` on a parent row with `ON DELETE CASCADE` deletes its child rows, so an upsert must use `ON CONFLICT DO UPDATE`. A read-only (`mode=ro`) open of a WAL index creates the `-wal` and `-shm` files and leaves the main file unchanged. FTS5 with `porter unicode61` splits `compute_total` but keeps `InvoiceTotal` as one token. | EP-03, EP-04 |
| git and ripgrep (run) | `git ls-files --others --exclude-standard` and ripgrep both honor the machine's global excludes file, so untracked files can differ between machines. ripgrep with `--hidden` alone searches `.git/`. It skips a file as binary when its first block holds a NUL. Exit 1 means no match. An unreadable file gives exit 2 while other matches still print. | EP-03, F-17 |
| MCP SDK (run) | `mcp` 2.2.0 (2026-09-07). The server class is `MCPServer`, with a `lifespan` option. `run()` uses stdio. Sync tools run on worker threads. A `ToolError` reaches the client as "Error executing tool <name>: <message>". A dict result is serialized with indentation; an explicit `CallToolResult` passes through unchanged. `ToolAnnotations`, `CallToolResult`, and `TextContent` live in the `mcp_types` package. While serving, fd 1 points at stderr, but a buffered `print` can still reach the wire at shutdown. The in-memory `Client(server)` serves tests. A child server gets a minimal environment plus the `env` you pass. `mcp` pulls in about a dozen packages, including pydantic, starlette, and uvicorn. | EP-05, F-21 |
| MCP clients | Claude Code warns above 10,000 tokens of tool output. Above 25,000 by default, it saves the output to a file and puts a short message in its place. From 2.1.203, it stops a stdio tool call that sends nothing for 30 minutes. `CLAUDE_CODE_MCP_TOOL_IDLE_TIMEOUT` sets that window in milliseconds, and `0` turns it off. `MCP_TOOL_TIMEOUT` is a separate limit of about 28 hours, and a per-server `timeout` is a hard cap on one call (docs checked 2026-10-16). Grok 1.0.41 adds a server with `grok mcp add NAME COMMAND -- ARGS`, at user scope (`~/.grok/config.toml`) by default. Project scope writes a file into the repo in both clients. | EP-04, EP-05 |
| Augment over MCP | auggie 0.36.0 runs as an MCP server with `auggie --mcp`. Its tool is `codebase-retrieval`, with the inputs `information_request` and `directory_path`. The F-21 harness passes `-w <repo>` and `--wait-for-indexing`, and the warm-up confirms them. A call can spend Augment credits. | F-21 |
| Solargraph, the default (run) | 0.60.0 is on the PATH for Ruby 3.4.9. For Ruby 3.4.8 the rbenv shim prints "command not found" and exits with code 127. Workspace symbol search is fuzzy with no cap, names each symbol with its owner (`Invoice#total`), and has no visibility filter. Its default config maps `**/*.rb`, `Gemfile`, `Rakefile`, and `*.gemspec`, and leaves out `spec/`, `test/`, `vendor/`, and `.bundle/`; a repo's `.solargraph.yml` changes that. It maps the workspace in the background and can send progress before its `initialize` reply. It evaluates the repo's `Gemfile` and gemspecs in a child Ruby and loads plugins named in `.solargraph.yml`. Its cache is outside the project. | F-18 |
| Ruby LSP, opt-in | Gem 0.26.10 is installed for Ruby 3.4.9, with no shim on the PATH yet. At start it creates `.ruby-lsp/` in the project and runs `bundle install`. For a Rails app, its `ruby-lsp-rails` add-on boots the app with `rails runner` and connects to its database, and no setting turns that off (Shopify/ruby-lsp-rails issue 382 is open). Its symbol search leaves out private methods and gem code and names no owner. | F-18 |
| Other tools | ripgrep 15.1.0, uv 0.11.21 (`uv init --package` writes the `uv_build` backend), git 2.50.1. | EP-03, F-17 |

---

## Shared decisions

Every plan follows these. A plan may add detail. It may not contradict them without changing this section in the same commit.

### Package and tools

- The package lives in `src/converse_map/`. Tests live in `tests/`. `pyproject.toml` defines the `conv-map` command, and `src/converse_map/__main__.py` makes `python -m converse_map` work. `uv.lock` is committed.
- One module per concern: walk, chunk, store (SQLite, and the files in `.conv-map/`), index (the index run and the status report), embed, search, server, exact, lsp, cli. A plan may merge two modules. A plan may not add a layer that has one user.
- Runtime dependencies: `tree-sitter` and `tree-sitter-ruby` (EP-03, because the standard library cannot parse Ruby) and `mcp` (EP-05, because the standard library has no MCP implementation; the pull request names its transitive packages). Development dependency: `pytest`. Nothing else, unless the pull request says why the standard library cannot do the job. There is no numpy (measured above), no HTTP library (`urllib` is enough), no YAML parser (`tomllib` and `json` are enough), and no command framework (`argparse` is enough).
- CI is one GitHub Actions workflow on `ubuntu-latest` with Python 3.12 and uv. EP-03 adds it. F-17 adds ripgrep to it, in the pull request that first uses ripgrep.
- A deliberate shortcut gets a `# NOTE:` comment that names its limit and the upgrade path. There is no private comment tag.

### Commands

| Command | Added by | Shape | `--limit` |
|---|---|---|---|
| `conv-map index` | EP-03, embeddings in EP-04 | `[--repo PATH] [--rebuild] [--json]` | |
| `conv-map status` | EP-03; `--lsp-command` in F-18 | `[--repo PATH] [--lsp-command CMD] [--json]` | |
| `conv-map search QUESTION` | EP-04 | `[--repo PATH] [--limit N] [--json]` | default 8, allowed 1 to 50 |
| `conv-map serve` | EP-05; `--lsp-command` in F-18 | `[--repo PATH] [--lsp-command CMD]` | |
| `conv-map exact TEXT` | F-17 | `[--repo PATH] [--limit N] [--json]` | default 20, allowed 1 to 200 |
| `conv-map symbol NAME` | F-18 | `[--repo PATH] [--references] [--limit N] [--lsp-command CMD] [--json]` | default 20, allowed 1 to 50 |

- `--repo` defaults to the git top level of the current directory. Outside a git repo, the command exits 2 and says so.
- A limit outside its range is bad use: exit 2, or a tool error.

### MCP tools

- The tools have the same names as the commands: `index`, `search`, `status`, `exact`, `symbol`. Each of `index`, `search`, `exact`, and `status` takes an optional `repo` folder. Omit it and the tool uses the repo the server resolved at start (`--repo`, or the working directory). A relative path is resolved from the server's working directory. No tool argument can name a program to run.
- `serve --repo PATH` with a folder that is not a git repo exits 2. `serve` started without `--repo` in a folder that is not a git repo still starts. A tool call that omits `repo` then returns an error that names the folder. A tool call that passes `repo` uses that folder instead.
- Every tool returns one compact JSON text block, and the same object as `structuredContent`. The model reads the text block. Client code reads `structuredContent`. F-21 counts the text block, so there is no second wording. The MCP spec (2025-11-25) says a tool that returns structured content should also return that JSON as text, and that a failure the model can correct is a result with `isError`, not a protocol error. Anthropic's tool guidance says the text should name the next step and stay small.
- Each tool function is annotated to return `CallToolResult`, so the SDK publishes no output schema. A success and an error are different shapes, and a schema that rejected the error would hide `next`. A test checks that no tool publishes an output schema. A `dict` return annotation would make the SDK publish a schema and validate the result (verified on `mcp` 2.2.0).
- Every tool declares its annotations (read-only, destructive, idempotent, open-world), and a test lists them.
- Every tool description states the default limit and the allowed range, where the tool has a limit.
- The `index` tool builds the first index, resumes a stopped build, and refreshes an index that exists. A rebuild, which deletes the index and re-embeds every chunk, runs only when `rebuild` is true and `confirm` is the exact string `rebuild`. Any other confirm does not start. A stopped build resumes without `rebuild`, so chunks already paid for stay. When the index needs a rebuild, the tool says so and does not start, even when the key is missing. The result, including a run that stops partway, includes `tokens` and `cost` in USD, or the string `unknown` when OpenRouter does not report them. `cost` is the same figure as the CLI summary. While the call runs, the tool sends a progress notification for each step when the client included a progress token. The spec forbids those notifications when the client did not ask.

### Result shape

`search`, `exact`, and `symbol` return the same shape. The CLI prints it with `--json`. The MCP tool returns it as its text block. When no lens answered, the MCP result also has `message` and `next`, and `isError` is true.

```json
{
  "hits": [
    {"path": "app/models/invoice.rb", "start_line": 5, "end_line": 7,
     "snippet": "def total\n  lines.sum(&:amount)\nend",
     "found_by": ["keyword", "vector"]}
  ],
  "lenses": [
    {"name": "keyword", "status": "answered"},
    {"name": "vector", "status": "skipped", "reason": "OPENROUTER_API_KEY is not set in the environment that started Map; export it in your shell and run the command again, or export it in the shell that starts the agent and restart the agent"}
  ]
}
```

- Paths are relative to the repo, with forward slashes. Lines start at 1, and the range includes both ends.
- `found_by` on a hit lists the lenses that found it. The top-level `lenses` list holds one status entry per lens.
- Lens names: `keyword`, `vector`, `exact`, `symbol`. Lens status: `answered`, `skipped`, `timeout`, or `failed`. Every status except `answered` carries a `reason`.
- An `answered` lens may carry a `note`: one plain sentence that says what it left out or what the reader should know, such as "showing the first 20 matches", "left out 2 locations outside the repo", or "an index run stopped early; results may miss files".
- `skipped` appears only inside a multi-lens result (today, the vector lens in `search`). A command whose only lens cannot run exits 2 with no result. Its MCP tool returns an error result with `message` and `next`. `status` shows the lens as unavailable.
- A plan may add fields to a hit (such as `name`, `kind`, `role`, or `truncated`) or to a lens entry. An added field is present on every hit or entry of that lens, and holds false or null when it does not apply. `name` is the most qualified name the lens knows. A plan may not rename or drop the base fields.
- This is the "Place" and "Lenses" part of the packet in [docs/CONTEXT.md](../CONTEXT.md). Phase 1 does not build the one call.

### Status shape

- `state` is one of: `missing` (no index yet), `indexing` (a run holds the lock right now), `incomplete` (an index run stopped early, and no run has finished since), `needs_rebuild` (another schema version, another model, other chunk rules, a model that an index run found returning vectors of another length, a file that is not a readable index, or git tracking files under `.conv-map/`), or `ready`. Every state except `ready` carries a `reason` that names the next step.
- `lenses` holds one entry per lens: `name`, `available` (true or false), and a `reason` when false. `available` means the lens can be asked; `status` started nothing and called nothing to find out. An entry may add a `command` (the program the lens would run) or a `note`.
- `status` runs the same schema and model check that `search` runs. With `missing` or `needs_rebuild`, the `keyword` and `vector` entries are unavailable with that reason. With `indexing` or `incomplete`, they stay available, and `search` adds a `note`.
- `status` never starts a tool, never calls the network, and never changes the index.
- The MCP `status` tool, when `state` is `missing`, adds `estimate`: `files`, `bytes`, `unreadable`, `tokens` (`unknown`), `cost` (`unknown`), and `note`. `conv-map status --json` does not add it. The estimate is a size, not a price.

### Text output

Every command prints plain text by default, with no color and no layout that depends on the terminal width.

- For `search`, `exact`, and `symbol`, problems come first: each lens that did not answer prints one line, `<lens> <status>: <reason>`, and each `note` prints one line, `<lens>: <note>`.
- Then each hit prints a `path:start-end` line (a one-line hit prints `path:line`), then its snippet indented by two spaces. A lens may add one short label after the location, in parentheses, such as `(definition)` or `(reference)`. A cut snippet ends with the line `(snippet cut; the hit covers lines A to B)`, or `(snippet cut; the hit is line A)` for a one-line hit.
- No hits prints `no hits`.
- `index` and `status` print one fact per line, as `label: value`. A problem or a needed step prints first.
- On exit 2, stderr ends with the line `conv-map: <message>`. `index` may print progress lines before that line: one before the first embedding request, one after each request, and one before the check request of a `--rebuild`. The other exception is argparse's own usage errors (no subcommand, an unknown flag), which print argparse's usage line and error to stderr, also with exit 2.

### Exit codes and errors

| Code | Meaning in Phase 1 | Examples |
|---|---|---|
| 0 | The command ran. At least one lens answered. Hits can be empty. | Search with no key: the vector lens is `skipped`, the keyword lens answers. |
| 1 | The command started and could not finish. For a lens command, no lens answered because one failed or timed out. | The embedding API still fails after retries. The language server crashes or times out. |
| 2 | Bad use or bad setup. Nothing ran, or the only lens cannot run. An index run that already did work still uses this code when the key is rejected or the vector length changes. The message then says what that run spent. | Not a git repo. No index yet. A model mismatch. No key for `index`. No ripgrep for `exact`. No language server for `symbol`. A limit out of range. |

- `status` exits 0 in every state. "No index yet" is a state it reports. Bad setup (a folder outside a git repo, a `.conv-map` that is a link, an index file it cannot open) is not a state, and it exits 2 as for any command.
- On exit 2 the message goes to stderr, and stdout stays empty. Two `index` stops are different, because the run has already done work: a key that OpenRouter rejects during the run, and a model that starts to return vectors of another length. The message then says the run stopped partway, and it names the changed files finished, the chunks embedded, the tokens, and the cost. The message can end with `; the log of this run is at <path>`; the run log bullet below says when. With `--json`, stdout holds the partial summary. A parser still reads the last stderr line as the message.
- On exit 1, a lens command still prints its result, so the failed lens and its reason are visible. `index` writes the reason and how far it got to stderr, and with `--json` it also prints the partial summary on stdout. The `index` message can end with `; the log of this run is at <path>`; the next bullet says when.
- `index` writes its own log once it holds the run lock (issue #22). The path is `.conv-map/logs/<UTC start time>.log`, for example `2026-10-16T19-05-12Z.log`. Sometimes that name is not later than the newest log's name. This happens for a second run in one second, or after the clock moved back. Then the log takes one second after the newest log's time, so names always sort in run order. The first line holds the time and the run's options as a `conv-map index` command. To resume a stopped run, even a stopped `--rebuild`, run plain `conv-map index`. Then come the progress lines that the run prints after the lock, each with a UTC time. A line printed before the lock, such as the `--rebuild` key check, is not in the log. Last come how the run ended and the run's report as JSON, when it has one. A run refused after the lock writes its own log too. A run that finds another run going makes none. When a run makes its log, it removes the oldest run logs, so the newest 10 stay. It removes only names of that form. Writing and removing logs is best effort: a log that cannot be written never changes how a run ends. A stop message names the run's own log only when three things hold. The run did work, the log says how the run ended, and the path still holds this run's log. So a message never names another run's log. A retry cannot remove that log: it goes only when 10 newer logs exist. When the index is `incomplete`, the reason of `status` names the latest run log. That is the newest log that is a file and not a symbolic link. No link is followed. A link or a file at `.conv-map/logs` is removed, and a folder is made. The folder is opened without following a link. A new log is created at a name that nothing holds. The removal of an old log removes a link, never its target. So unlike the other files in `.conv-map/`, a linked log never makes a command refuse the folder. A log never holds the key: an unexpected error is logged by its type only. `search` and `status` never write a log.
- Messages name the next step. For example: "no index yet: run `conv-map index` in a terminal, or ask the person before an agent calls the index tool (it uploads the code to OpenRouter and costs money)".
- Over MCP, where the command would exit 2, the tool returns a result with `isError` true. Its JSON has `message` (the command's message, word for word) and `next` (the exact next call). The CLI adds "conv-map: ". Tests compare `message` with the command's message, without that prefix.
- Over MCP, where a lens command would exit 1, the tool returns the full result marked as an error (`isError` true), so the hits and the lens reasons stay visible, and it adds `message` and `next`.
- Over MCP, where `index` would exit 1, or exit 2 after work has started, the tool returns that same message, plus `next`, plus `report`. `report` holds the partial summary, with `tokens` and `cost` as the CLI summary shows them.
- A skip is never a pass. A missing tool, a timeout, and a failed child each get their own status and reason.

### The index and the target repo

- The index is `<repo>/.conv-map/index.sqlite`. Map also writes `<repo>/.conv-map/.gitignore` with the single line `*`, so git ignores the folder without a change to the repo's own `.gitignore`.
- Map writes nothing outside `.conv-map/`. Inside it live the index, its `.gitignore`, the run lock, and the run logs in `logs/`. SQLite's `-wal` and `-shm` files are there too.
- The default language server, Solargraph, creates nothing in the target repo. A server the person names with `--lsp-command` may create its own folder (Ruby LSP creates `.ruby-lsp/`, which ignores itself).
- The index is a cache. A schema change or a model change needs `conv-map index --rebuild`. There are no migrations. `search` and `status` never change the index. Their read-only open may create SQLite's `-wal` and `-shm` files.
- One deny list lives in the walk module. The index, exact search, and symbol lookup all use it. A file on the deny list is never opened by any lens, and its contents never appear in any output. The index report counts denied files by category. Matching ignores letter case. The README table "What Map never reads" is the exact statement of the list.

### Secrets and money

- `OPENROUTER_API_KEY` comes from the environment only. It is never printed, logged, stored in the index, or written to a config file. Error messages name the variable, never the value.
- No child process receives the key: not git, not ripgrep, not a language server. Only the embedding client reads it.
- Indexing sends the text of every file it indexes to OpenRouter, which passes it to Voyage AI. A search sends only the question. The README says so.
- The default suite runs with no key and no network.
- A real index of Miela costs cents on OpenRouter. An Augment call can spend credits. Only F-21 calls Augment.

### Tests

- pytest. A change in behavior ships with its test in the same commit.
- One fixture repo lives in `tests/fixtures/sample_repo/`. The test helper copies it to a temporary folder and makes it a git repo there. The helper also writes the secret-shaped files (`.env`, `config/master.key`), the binary file, and the symlink at run time, because a secret-shaped file must never be committed. A plan adds the extra files it needs into the temporary copy at test time.
- EP-03 owns the guards: every test runs with the key removed, socket connects blocked, and name lookups (`getaddrinfo`) blocked. Later plans reuse them.
- Embeddings have one test seam: the fake OpenRouter transport, which replaces the one `urlopen` call in the embed module. A fixture sets a dummy key and installs it. The fake removes Voyage's two fixed prefixes, then builds stable vectors from the words in the text, so similar text gets similar vectors. There is no embedder parameter in the product code.
- Child processes in tests are fixtures with a known exit code, such as a fake language server script. A real tool (ripgrep, Solargraph, Ruby LSP) runs in a test only when it is installed, and the skip names the missing tool. A live test that can take minutes or needs the network is also opt-in behind an environment variable (F-18 uses `CONV_MAP_LIVE_LSP=1`), and its skip names the variable.
- A test that only asserts `True` is not a test. Each lens has a test that proves its failure can fail the command.

### Docs and writing

- Docs change in the same commit as the code that changes them.
- The README sections, in order: What and why; Status; Install; First index; Search; Exact search; Symbol lookup; Use from an agent; Commands and exit codes; What Map never reads and what the index skips; What leaves the machine; Docs; Roadmap. Each plan adds its section in that place. The release track adds four sections: Quickstart, Run in Docker, How Map compares, and Releases. Shared decision 12 in docs/plans/INDEX-release.md names the place and the owner of each.
- Plans and docs use plain English, short sentences, and no em-dashes. An id always comes with a plain name.
- STATUS.md gets the three-line handoff at the end of each session that changes the plan or the code.

---

## Doc fixes the plans carry

| Plan | Doc change |
|---|---|
| EP-03 | docs/EPICS.md: EP-03 depends on nothing and creates the package. The first EP-01 story no longer creates the package. README: Install, First index, the `index` and `status` commands, and "What Map never reads and what the index skips". |
| EP-04 | AGENTS.md hard rule 6, docs/PRD.md F-9 (with a changelog line), docs/EPICS.md EP-04, and the README stack table name the model id `voyageai/voyage-code-4`. README: Search, the status fields, the cost, and "What leaves the machine". |
| EP-05 | README "Use from an agent": install lines for Claude and Grok at user scope, or at Claude Code's local scope for a per-project entry (it lives in `~/.claude.json`, not in the repo). Never project scope. The key comes from the shell and is never pasted into a config file. The last step asks the agent to call `status`. |
| F-17 | README "Exact search": the command, what it reads, and what it skips. |
| F-18 | AGENTS.md hard rule 4 and docs/PRD.md constraint 3 allow a language server's own folder, only when the person named that server. README "Symbol lookup": Solargraph as the default, what it runs from the repo, Ruby LSP as an opt-in with its side effects, the install hint, how to add `--lsp-command` to an existing agent entry, and what the lens cannot see. Those facts stay with RubyMine. |
| F-21 | The question set, the results, and the record with its verdict first. docs/PRD.md F-21 and STATUS.md link to the record. The README and AGENTS.md doc tables gain a row for it, and hard rule 7 links it. |

---

## Validation

**All six plans are ready to implement.** They were validated on 2026-09-28, the findings were folded in, and a re-check on a different model found every P1 and P2 finding resolved.

How the plans were checked:

1. **Four intent-engineering lenses** (`/ie-validate-plan`): predictability, simplicity, convention, and experience. Each lens scored each plan from 0 to 10 and raised 82 findings in all.
2. **A cross-model review** (Fable 5.1). It checked technical correctness and requirement coverage and ran code to verify its claims: the MCP SDK, SQLite, ripgrep, tree-sitter, and the Solargraph source. It raised 36 findings. Every EP story, done-when line, F acceptance line, Phase 1 exit clause, and hard rule 4 to 9 maps to a unit and a test.
3. **The fold-in.** The shared decisions above and all six plans were revised. The biggest changes:
   - one embedding test seam;
   - Voyage's prefix always added;
   - vectors stored on the chunk row;
   - run states in `status`;
   - an anchored deny list;
   - `found_by` on hits and `available` in `status`;
   - one text layout;
   - the MCP error and first-build rules;
   - a fresh language server per symbol call;
   - symmetric failure rules and a fixed hit depth in F-21.
4. **A re-check** on a different model. It confirmed every P1 and P2 finding resolved and spot-checked 28 P3 findings. It found three new P2 items and seven P3 items, all fixed the same day.

| Plan | Lowest lens scores before the fold-in | After the re-check |
|---|---|---|
| EP-03 The local index | 6/10 (representation fidelity, information architecture) | Ready to implement |
| EP-04 Search | 5/10 (look and feel, representation fidelity) | Ready to implement |
| EP-05 The agent connection | 5/10 (name and behavior fidelity) | Ready to implement |
| F-17 Exact search | 5/10 (look and feel) | Ready to implement |
| F-18 Symbol lookup | 5/10 (interaction states, failure transparency, representation fidelity, essential complexity) | Ready to implement |
| F-21 The Augment comparison | 3/10 (information architecture: the verdict came last) | Ready to implement |

The full reports were removed from the repo on 2026-11-10, because review reports now stay local. Git history keeps them: run `git show 7890501:docs/intent-engineering/20260928-144936-validate-plan-phase-1.md` to read the scores, every finding, and its resolution. The same folder held the cross-model review and the re-check. List every removed report with `git ls-tree -r --name-only 7890501 docs/intent-engineering docs/reviews`. The deep reviews and test audits of EP-03 and EP-04 were in `docs/reviews/`, and git history keeps them too.

One decision stays open for David. It is listed under "Decision still open" above.
