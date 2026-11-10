---
title: EP-05 The agent connection - Plan
type: feat
date: 2026-09-28
origin: docs/PRD.md
artifact_contract: ce-unified-plan/v1
artifact_readiness: implementation-ready
product_contract_source: legacy-requirements
execution: code
---

# EP-05 The agent connection - Plan

## Superseded on 2026-10-23

David reversed three decisions below. Where this plan disagrees with them, the current contract wins: the MCP tools section of `docs/plans/INDEX-phase-1.md`, and the README section "Use from an agent".

- Each of `index`, `search`, and `status` takes an optional `repo` folder. Omit it and the tool uses the repo resolved at startup. One running server can serve any git repo on the machine. The home-folder refusal, the deny list, and the run lock still apply. The key is never stored or printed.
- The `index` tool may run a first build and may resume a stopped build. A rebuild runs only when `rebuild` is true and `confirm` is the exact string `rebuild`. A wrong confirm does not start. A stopped build resumes without `rebuild`, so chunks already paid for are not deleted. David confirmed this rule on 2026-11-10 (decision 5 in `docs/plans/INDEX-release.md`). An agent starts a first build or a rebuild only when the person asks for it in that session.
- A tool result is one compact JSON text block and the same object as `structuredContent`. A failure sets `isError` and includes `message` (the command's message) and `next` (the exact next call). An index result, including a stopped run, includes tokens and cost in USD, or `unknown` when OpenRouter does not report them. During `index`, the server sends progress notifications when the client included a progress token.

## Goal Capsule

- **Objective.** Ship `conv-map serve`: a local stdio MCP server whose `index`, `search`, and `status` tools give an agent the same results as the commands. This is F-11 (the MCP server feature) in EP-05 (the agent connection epic).
- **Authority.** AGENTS.md first. Then docs/PRD.md and docs/EPICS.md. Then the shared decisions in docs/plans/INDEX-phase-1.md. Then this plan. When two disagree, the higher one wins, and the lower one changes in the same commit.
- **Execution profile.** One branch and one pull request into `main`. Start after the EP-04 (search) pull request merges. Three units, in the order below.
- **Stop and ask David when:** the EP-03 (local index) or EP-04 core functions do not return the INDEX result shape or status shape; the `mcp` 2.x API differs from the facts under Sources; the work needs a change to the INDEX shared decisions; or a test would need a real API key or the network.
- **Tail.** The review gate in AGENTS.md runs on the pull request head. David merges.

---

## Product Contract

### Summary

Add a `serve` command that runs a stdio MCP server for one repo. The server has three tools: `index`, `search`, and `status`. Each tool calls the same core function as its command and returns the same JSON, as one compact text block. A setup error becomes a tool error that carries the command's message. The `index` tool refreshes an index that exists, and it refuses a first build, because a first build sends the repo's code to OpenRouter and a person should start it. The README gains the steps to use Map from Claude Code and Grok.

### Problem Frame

After EP-04, David can ask the command where code lives. The agents that plan, change, and review code cannot, unless a person copies results into the chat (EP-05 "Why"). The F-11 story says it plainly: an agent should call search instead of guessing which file to open. The server is also the surface that F-21 (the Augment comparison) measures, because goal G1 in docs/PRD.md replaces Augment "through MCP".

### Requirements

**Serving**

- **Serve over stdio (F-11; EP-05 story "Serve index, search, and status over stdio MCP").** `conv-map serve` exposes `index`, `search`, and `status` as MCP tools over standard input and output.
- **One repo per server.** The server serves the repo it resolved at start: `--repo`, or the git top level of its working directory. No tool takes a repo argument.
- **A server outside a repo still answers.** Started without `--repo` in a folder that is not a git repo, the server starts, and every tool raises a tool error that names the folder. With `--repo` pointing at a folder that is not a git repo, `serve` exits 2 (INDEX, MCP tools).
- **Clean protocol channel.** While the server runs, only protocol messages reach stdout. Everything else goes to stderr.

**Parity with the commands**

- **Same results (F-11 acceptance: "The tools match the command").** Each tool returns the same JSON that its command prints with `--json`, as one compact JSON text block with no structured content (INDEX, MCP tools).
- **Same failures.** Where the command exits 2, the tool raises a tool error. Its text contains the command's message word for word. Where a lens command exits 1, the tool returns the full result marked as an error. A skipped lens stays a lens status inside a normal result (AGENTS.md hard rule 8: a skip is not a pass).
- **Two named differences.** The `index` tool has no rebuild switch, and it refuses to start a first build. Both protect the same thing: a run that re-embeds a whole repo costs money and sends code to OpenRouter, so a person starts it in a terminal (INDEX, MCP tools).
- **Status facts (F-11 acceptance).** The status tool reports the model name and the time of the last index, in the INDEX status shape.
- **Search does not write (AGENTS.md hard rule 9).** The server marks `search` and `status` as read-only tools.

**Install and secrets**

- **Install lines (EP-05 story "Document the install line for Claude and for Grok").** The README shows how to add the server to Claude Code and to Grok at user scope.
- **The key stays in the environment (AGENTS.md hard rule 5).** `OPENROUTER_API_KEY` reaches the server from the client's environment. No install line puts the key in a config file. No install line uses project scope, because project scope writes a file into the repo (AGENTS.md hard rule 4).

**Proof**

- **Done when (EP-05).** A test client calls search and gets the same hits as the command.
- **No key, no network.** The default suite passes with neither (AGENTS.md "Tests").

### Scope Boundaries

- **Out of scope (EP-05).** A remote server. Accounts.
- **Other plans.** The `exact` and `symbol` tools come with F-17 (exact search) and F-18 (symbol lookup), on this same server. The one context call in docs/CONTEXT.md is not built in Phase 1. A shared index is F-19, in Phase 3.

#### Deferred to Follow-Up Work

These three items shipped on 2026-10-23. The superseded section at the top is the contract. The bullets stay as the record of what this plan deferred.

- Progress messages during a long `index` call. Add them when agents need to refresh large repos through MCP.
- Finding the project through MCP roots or `CLAUDE_PROJECT_DIR`. Add it only if the manual client check fails and per-project registration proves clumsy.
- Structured content with an output schema, for clients that want typed results. Add it when a client needs it. Today the model reads one copy of the JSON, and F-21 counts exactly that.

### Sources

- docs/PRD.md: F-9, F-11, goal G1, the Augment bar. docs/EPICS.md: EP-05. AGENTS.md: hard rules 4, 5, 7, 8, and 9, and "Tests". docs/plans/INDEX-phase-1.md: commands, MCP tools, result shape, status shape, exit codes, secrets, and tests.
- MCP Python SDK `mcp` 2.2.0, checked on 2026-09-28 by running it (the validation pass):
  - `MCPServer` (in `mcp.server.mcpserver`) builds the server, and `run()` uses stdio. It also takes a `lifespan` option, which Phase 1 does not use.
  - A tool that returns a dict gets a text block serialized with indentation. A tool that returns an explicit `CallToolResult` passes through unchanged. `ToolAnnotations`, `CallToolResult`, and `TextContent` live in the `mcp_types` package, which `mcp` depends on.
  - `ToolError` (in `mcp.server.mcpserver.exceptions`) reaches the client as a result with `is_error` set and the text "Error executing tool <name>: <message>". Any other exception shows the model only "Error executing tool <name>", with a traceback on the server's stderr.
  - `Client.call_tool` returns a result in every case. It does not raise on a tool error.
  - Sync tool functions run on worker threads.
  - While it serves, the SDK points fd 1 at stderr and keeps a private copy for the protocol. A plain `print` is still block-buffered, and Python flushes it after the SDK restores fd 1 at shutdown, so the client gets a line it cannot parse. Line buffering on `sys.stdout` fixes that.
  - Tests use the in-memory `Client(server)` with `pytest.mark.anyio`. A script starts a child server with `Client(StdioServerParameters(command, args, env, cwd))`. The child gets a minimal default environment (`HOME`, `LOGNAME`, `PATH`, `SHELL`, `TERM`, `USER`) plus `env`. With stdin closed and no messages, the server exits 0 with empty stdout.
  - `mcp` 2.2.0 depends on mcp-types, httpx2, starlette, uvicorn, sse-starlette, pyjwt, opentelemetry-api, jsonschema, python-multipart, pydantic, and anyio.
- Claude Code MCP documentation (code.claude.com/docs/en/mcp), checked 2026-09-28: `claude mcp add [options] <name> -- <command> [args...]`. Claude Code sets `CLAUDE_PROJECT_DIR` in the server's environment. `MCP_TOOL_TIMEOUT` and a per-server `timeout` entry set the tool timeout. Claude Code warns above 10,000 tokens of tool output and limits it to 25,000 tokens by default.
- Grok CLI 1.0.41 help, checked on this machine: `grok mcp add NAME COMMAND -- ARGS`. The default scope is user (`~/.grok/config.toml`). Project scope writes `./.grok/config.toml`. `grok mcp doctor` checks a server's connection.

---

## Planning Contract

### Key Technical Decisions

- **A factory builds the server.** A function `build_server(repo)` in `src/converse_map/server.py` returns an `MCPServer` whose tools are bound to one repo. It takes no embedder: the core builds the OpenRouter client from the environment at call time (EP-04), and tests replace the one `urlopen` call through EP-04's `fake_openrouter` fixture. There is no module-level server and no test-only switch. F-18 later adds an `lsp_command` argument.
- **Tools stay thin.** Each tool calls the core function that its command calls. The server adds four things only: it turns the core's outcome into a result or a tool error, it refuses a first build in the `index` tool, it raises the repo-resolution error when `serve` resolved no repo, and it asks for a client restart when Map changed on disk (issue #13). Its MCP instructions name the served repo, or the resolution error. The core owns limits and messages, so a command and its tool cannot drift.
- **One helper builds every result.** Every tool returns an explicit `CallToolResult` with one compact JSON text block (no indentation) and no structured content. One helper in `server.py` builds it from the core's dict, with an error flag. The SDK would indent a dict result, and the explicit result passes through unchanged. Each tool function is annotated to return `CallToolResult`, so the SDK publishes no output schema. A `dict` return annotation would make the SDK publish a schema, validate the missing structured content against it, and fail every call with "Error executing tool <name>" (verified on `mcp` 2.2.0). The model reads one copy, and F-21 counts exactly that copy.
- **The core's error carries its exit code.** EP-03 defines one error type with a message and an exit code. The server branches on the code, not on the type. Exit 2 becomes a `ToolError` with the core's message. Where `index` exits 1, the tool raises a `ToolError` that says how far the run got (EP-04's error carries files done and files left) and that the next run resumes. Unexpected exceptions are left alone, because they are bugs.
- **The tool error text contains the message.** The SDK adds "Error executing tool <name>: ", and the CLI adds "conv-map: ". So the contract is that both surfaces carry the core message word for word. Tests strip the two prefixes and compare the rest. A stop message that names its run's log ends with that run's own path, so the stopped-run test compares the text before "; the log of this run is at " and checks that each path is the newest log of its own repo.
- **A lens result where no lens answered is marked as an error.** When search returns a result in which no lens answered (the command would exit 1), the tool returns that full result with the error flag set, so the hits and the lens reasons stay visible. When at least one lens answered, the result is a normal result.
- **The `index` tool refuses a first build.** Before it calls the core, the tool checks the status state. With `missing` (no index file), it raises a `ToolError`: "no index yet: a person builds the first index in a terminal with `conv-map index` (it sends this repo's code to OpenRouter)". It creates no `.conv-map/`. This check comes before the key check, because a first build is a person's decision whether or not a key is set. A first build or a rebuild that stopped early, with no finished run, is refused the same way. The run checks both again under the run lock (added in the pull request #24 review). In that race, the run has already made `.conv-map/`, its lock file, and its own run log (a run refused after the lock writes a log, issue #22), and it still refuses.
- **A server whose code changed on disk asks for a restart.** A newer Map may chunk, deny, or embed in another way. The running server would then call the index it built one that needs a rebuild, and a rebuild would not help. So each tool first compares the Map source and the installed parser with what the server loaded, and asks for a client restart when they differ (issue #13, added in the pull request #24 review).
- **The index tool has no rebuild switch.** A rebuild deletes the index and re-embeds the whole repo. It costs money and minutes, so a person starts it. The tool description and the model-mismatch error both name `conv-map index --rebuild`, for a person to run.
- **Tool calls may overlap.** The SDK runs sync tools on worker threads. Each call opens and closes its own index connection through the core. A call that the client stops waiting for keeps running on its thread. A second `index` call during a run gets the core's busy error as a tool error, and `status` shows the state `indexing` until the run ends.
- **The server starts without a key.** Only the index and search paths build the embedding client, and only when they need it. So `status` and keyword search work in a client that has no key.
- **Line-buffered stdout, then the SDK takes over.** One function, `run_stdio(server)`, holds the serve setup. It sets `sys.stdout` to line buffering, writes the one startup line to stderr, and runs the server. The SDK already sends fd 1 to stderr while it serves. Line buffering makes a stray `print` flush at once, onto stderr, instead of at shutdown onto the protocol channel. The smoke test proves it.
- **Resolve the repo once, at start.** With `--repo`, a folder that is not a git repo exits 2. Without `--repo`, a working directory outside any git repo still starts the server, because a user-scope client entry often starts it in a home folder. Every tool then raises a tool error with the resolution message, which names the folder and says to start the client inside a repo or register the server with `--repo`.
- **Annotations say what writes.** `status`: read-only, idempotent, not open-world. `search`: read-only, idempotent, open-world, because it sends the question to OpenRouter. `index`: not read-only, not destructive, idempotent, open-world, because it sends changed chunks to OpenRouter.
- **Descriptions state limits and stay neutral.** Each description says what the tool does and returns. The search description states the default limit 8 and the range 1 to 50. The index description says it refreshes an index that exists, refuses a first build, and has no rebuild switch. No description claims to replace Augment (AGENTS.md hard rule 7).
- **`mcp` is the one new dependency.** Pin `mcp>=2.2,<3`. The standard library has no MCP implementation, and the SDK owns protocol negotiation and schemas. The pull request says so, and it names the packages `mcp` pulls in (Sources), as AGENTS.md "Conventions" asks.

### High-Level Technical Design

One core, two front doors:

```mermaid
flowchart TB
  Person[Person in a terminal] --> CLI[conv-map index, search, status]
  Agent[Agent in Claude Code or Grok] -->|stdio| Serve[conv-map serve]
  Serve --> Server[Server factory with index, search, status tools]
  CLI --> Core[Core functions from EP-03 and EP-04]
  Server --> Core
  Core --> Store[(.conv-map/index.sqlite)]
  Core --> Embed[OpenRouter client, or the fake transport in tests]
```

How one core outcome reaches each door:

| Core outcome | Command | MCP tool |
|---|---|---|
| At least one lens answered | Exit 0. JSON on stdout with `--json`. | Normal result: one compact JSON text block. |
| One lens skipped, timed out, or failed, and another answered | Exit 0. The lens status says why. | Normal result with the same lens statuses. |
| No lens answered, because one failed or timed out | Exit 1. The result still prints on stdout. | The full result, marked as an error (`isError` true). |
| Setup or usage error: no index, a bad limit, a model mismatch, no key for `index`, a busy index | Exit 2. Message on stderr. Stdout empty. | `ToolError`. Its text contains the message. |
| No repo resolved (`serve` started outside a git repo, without `--repo`) | Not reachable: every command resolves its repo first and exits 2. | `ToolError` that names the folder, from every tool. |
| `index` with no index yet | The command builds the first index. | `ToolError`: a person builds the first index in a terminal. |
| `index` could not finish: the API still fails after retries | Exit 1. The reason and how far it got go to stderr. | `ToolError` that says how far the run got and that the next run resumes. |

The life of one server process:

```mermaid
sequenceDiagram
  participant C as Client
  participant S as conv-map serve
  participant K as Core functions
  C->>S: Start the process with a command, args, and env
  S->>S: Resolve the repo. With --repo, exit 2 if it is not a git repo.
  S->>S: Line-buffer stdout. Write one line to stderr. The SDK takes stdin and stdout.
  C->>S: initialize, then tools/list
  C->>S: tools/call search
  S->>K: search(repo, question, limit)
  K-->>S: A result dict, or an error with its exit code
  S-->>C: One compact JSON text block (marked as an error when no lens answered), or a tool error
  C->>S: Close stdin
  S-->>C: Exit 0
```

### Assumptions

- EP-03 and EP-04 expose core functions for index, search, and status. Each takes the repo root, returns a plain dict, and opens its own index connection. The index and search functions build the OpenRouter client from the environment when they need it.
- EP-03 defines one error type that carries a message and an exit code, and `src/converse_map/__main__.py`, so `python -m converse_map` works.
- EP-03's status function returns the INDEX status shape: `state` (`missing`, `indexing`, `incomplete`, `needs_rebuild`, or `ready`) and a `lenses` list with `available` entries. EP-04 adds the model and the `keyword` and `vector` entries.
- A second index run that starts while one is running gets EP-03's busy error (exit 2). This plan relies on its wording, which suits both a person and an agent: "an index run is still going in this repo (it may be an earlier call that timed out); call status to see when it ends". If EP-03 words it differently, EP-03's message changes to this one.
- EP-04's exit-1 error from `index` carries the number of files done and the number left.
- EP-04's `fake_openrouter` fixture sets a dummy key and replaces the one `urlopen` call. It can fail a chosen request, and it can hold a request until the test releases it. Every parity test in this plan uses it on both sides.
- The model is a constant in the code, and a mismatch is EP-04's exit-2 error, so `serve` needs no model flag.
- The `status` result names the repo root. If EP-03 left it out, this plan adds it.
- EP-03's fixture-repo helper is a pytest fixture that this plan reuses.

### Risks and Dependencies

| Risk | Mitigation |
|---|---|
| `mcp` 2.x is new, and minor releases may shift the API. | Pin `<3` and commit `uv.lock`. The smoke tests fail on a breaking upgrade. |
| A client starts the server outside the project. | The server still starts and names the folder in every tool error. The install unit checks each client. The README keeps a per-project fallback. |
| A client does not pass the shell environment to the server. | The vector lens reports `skipped`, and its reason says to set the key in the shell that starts the client. The README records which clients pass it. The key never goes into a config file. |
| A long refresh outlasts the client's timeout. | The run keeps going on its thread, and `status` shows `indexing`. A second call gets the busy error. The core commits file by file, so the index stays consistent. A first build never runs through MCP. |
| Tool output passes Claude Code's 10,000-token warning. | EP-04 caps hits and snippets. The text block is compact JSON, with no second structured copy. F-21 measures the tokens. |

Depends on EP-03 and EP-04 being merged. Unblocks F-17, F-18, and the F-21 run.

### System-Wide Impact

- **Agent parity.** After this plan, an agent can run every lookup a person can run. F-17 and F-18 keep that: each adds its command and its tool in the same pull request, through the same result helper.
- **Token budget.** F-21 counts the tool's text block. A change to snippet size or to the JSON shape changes the Augment comparison.
- **Writes.** The server writes only through the core, and only into `.conv-map/`.

---

## Implementation Units

### The serve command and the status tool (F-11)

- **Goal.** `conv-map serve` starts a stdio MCP server for one repo, with a working `status` tool.
- **Requirements.** Serve over stdio. One repo per server. A server outside a repo still answers. Clean protocol channel. Status facts.
- **Dependencies.** EP-04 merged.
- **Files.** `pyproject.toml`, `uv.lock`, `src/converse_map/server.py` (new), `src/converse_map/cli.py`, `tests/test_server.py` (new), `tests/fixtures/serve_with_print.py` (new, a test helper script).
- **Approach.** Add `mcp` to the runtime dependencies. Add the server factory, the result helper, and the `status` tool. Add `run_stdio(server)` with the line-buffering setup. Add a `serve` subcommand. It resolves the repo the way every command does. With `--repo`, a folder that is not a git repo exits 2. Without `--repo`, a failed resolution is kept, and every tool raises it as a tool error. It writes one line to stderr that names the repo, or names the folder and says the tools will return an error. Then it runs the server on stdio. The server needs no index and no key to start. The status tool calls EP-03's status function and returns the INDEX status shape.
- **Execution note.** Start with the child-process smoke test. It proves the package, the dependency, and the stdio path before the tools grow.
- **Patterns to follow.** Repo resolution and exit-2 handling from the EP-03 CLI. The in-memory client from the SDK testing docs, with an `anyio_backend` fixture that returns `"asyncio"`.
- **Test scenarios** (all in `tests/test_server.py`):
  - Happy path. Through the in-memory client, `status` on an indexed fixture repo returns a text block that parses to the same object as `conv-map status --json`. The object has the model name, the time of the last index, `state` `ready`, and `lenses` entries with `available`. The text block has no indentation.
  - Happy path. `status` on a fixture repo with no index returns a normal result with `state` `missing` and a reason that names `conv-map index`.
  - Integration. A child process, started as `python -m converse_map serve --repo <fixture>` with an environment that has no `OPENROUTER_API_KEY`, answers `status` through the SDK stdio client. The test fails after 30 seconds instead of hanging.
  - Integration. The same child process, with stdin closed at once and no client messages, writes nothing to stdout and exits 0.
  - Integration. `tests/fixtures/serve_with_print.py` builds the server with `build_server`, adds one tool that calls a plain `print("stray")`, and starts it with `run_stdio`. The test drives it through a subprocess pipe with raw JSON-RPC lines (initialize, the initialized notice, a call to that tool), then closes stdin. Every line on the child's stdout parses as a JSON-RPC message, and "stray" appears on the child's stderr. Without line buffering, this test fails.
  - Error path. `conv-map serve --repo <a folder that is not a git repo>` exits 2, names the problem on stderr, and writes nothing to stdout.
  - Error path. A child process started without `--repo`, with its working directory in a temporary folder that is not a git repo, starts. Its `status` call returns `is_error` true, and the text, after the SDK prefix, names that folder.
  - Edge. `list_tools` shows `status` with no arguments, read-only, idempotent, and not open-world.
- **Verification.** The suite passes with no key. A person can run `conv-map serve --repo .` and see the one line on stderr.

### The index and search tools match the commands (F-11, EP-05)

- **Goal.** Add `index` and `search` tools that return the commands' JSON and map every failure to the INDEX contract.
- **Requirements.** Same results. Same failures. Two named differences. Search does not write. The EP-05 "Done when" line.
- **Dependencies.** The serve command and the status tool.
- **Files.** `src/converse_map/server.py`, `tests/test_server.py`.
- **Approach.** `search` takes `question` and an optional `limit`. `index` takes no arguments. The `index` tool first checks the status state and refuses a first build. Then it runs the incremental index. Both tools call the core and return its dict through the result helper. An exit-2 error becomes a `ToolError` with the core's message. An exit-1 error from `index` becomes a `ToolError` that says how far the run got and that the next run resumes. A search result where no lens answered goes back through the helper with the error flag set. The search description says it returns paths, line ranges, snippets, and lens statuses, that it never updates the index, and that the limit defaults to 8 and allows 1 to 50. The index description says it refreshes an index that exists, sends changed chunks to the paid embedding API, refuses a first build, and has no rebuild switch. Set the annotations from the decisions above.
- **Test scenarios** (all in `tests/test_server.py`). Every test that embeds uses EP-04's `fake_openrouter` fixture. Error-text tests strip "Error executing tool <name>: " from the tool text and "conv-map: " from the command's stderr, then compare what is left. The stopped-run test also splits off each message's own log path and checks that it is that repo's newest log.
  - Happy path. Covers the EP-05 "Done when" line. With `fake_openrouter` in place on both sides, the fixture is indexed through the core, and `search` through the client returns a text block that parses to the same hits, in the same order, as `conv-map search "<fixture question>" --json`.
  - Happy path. The text block of a search result has no indentation, and the result has no structured content.
  - Happy path. After a one-line edit to one fixture file, the `index` tool reports one changed file, and the next `search` finds the edited line.
  - Integration. After an edit, an index run outside the server (the core, as the terminal runs it) is visible to the next `search` through the server. The server keeps no stale copy.
  - Edge. With an index present and no key in the environment, the server returns a normal search result. The keyword lens is `answered`. The vector lens is `skipped`, and its reason names `OPENROUTER_API_KEY`.
  - Error path. With no key and the keyword lens failing (made to fail the way EP-04's test does it), `search` returns `is_error` true. The text block still parses to the full result, with the keyword lens `failed` and the vector lens `skipped`, each with its reason.
  - Error path. `index` on a fixture repo with no index, with `fake_openrouter` in place (so a key is set), returns `is_error` true with the first-build message, and no `.conv-map/` folder appears.
  - Error path. `index` on a repo that already has an index, with no key in the environment, returns a tool error that names `OPENROUTER_API_KEY`, and the index file is unchanged.
  - Error path. `index` on an indexed repo, after an edit to two files, with the fake transport failing every attempt on the second request, returns a tool error that says how many files were done and that the next run resumes.
  - Error path. `index` on an indexed repo after an edit, with the fake transport holding its first request. The test starts that `index` call in a background task, because the in-memory client does not cancel a running sync tool on a timeout (verified: the SDK shields the request). On the same session, while the first call waits, `status` shows `indexing`, and a second `index` call returns a tool error with the busy message. The test then releases the transport, awaits the first call, and `status` shows `ready`. A real client's timeout leaves the run going in the same way; the Risks table covers it.
  - Error path. `search` before any index returns a tool error. After the prefixes are stripped, its text equals the stderr message of `conv-map search` on the same repo.
  - Error path. `search` with limit 0, and with limit 51, returns a tool error whose message matches the command's message the same way.
  - Error path. `search` against an index recorded with another model returns a tool error that names `conv-map index --rebuild`.
  - Edge. `list_tools` shows `search` read-only, idempotent, and open-world; `index` not read-only, not destructive, idempotent, and open-world. No tool takes a repo argument. `index` takes no rebuild argument. The search description names the default 8 and the range 1 to 50. No tool publishes an output schema.
- **Verification.** Every exit-2 case of `index` and `search`, the exit-1 case of `index`, the first-build refusal, and the no-lens-answered search each have a test. The suite passes with no key and no network.

### Install lines for Claude Code and Grok (EP-05)

- **Goal.** A person can connect Claude Code or Grok to Map by following the README, and the key stays out of every file.
- **Requirements.** Install lines. The key stays in the environment.
- **Dependencies.** The index and search tools match the commands.
- **Files.** `README.md`.
- **Approach.** Add the section "Use from an agent", in the place the INDEX README order gives it (after "Symbol lookup", before "Commands and exit codes"; while those later sections do not exist yet, after "Search"). It covers these steps in order:
  - Put the command on the PATH with `uv tool install --editable <path to code_grasp>`, unless the "Install" section already covers it.
  - Build the first index in a terminal with `conv-map index`. The `index` tool refuses a first build.
  - Export `OPENROUTER_API_KEY` in the shell that starts the client.
  - Add the server at user scope: `claude mcp add --scope user conv-map -- conv-map serve` for Claude Code, and `grok mcp add conv-map conv-map -- serve` for Grok.
  - Do not pass the key with `--env` or `-e`, because the client stores it in plain text in its config. Do not use project scope, because it writes a file into the repo.
  - If a client starts the server outside the project, register it per project instead. For Claude Code, run `claude mcp add --scope local conv-map -- conv-map serve --repo "$PWD"` inside the repo. Local scope lives in `~/.claude.json`, not in the repo. For Grok, add one user-scope entry per repo with `--repo`.
  - For a long refresh through MCP, follow the README: Claude Code's idle window is `CLAUDE_CODE_MCP_TOOL_IDLE_TIMEOUT`, and raising `MCP_TOOL_TIMEOUT` does not change it.
  - Last, ask the agent to call `status`. Confirm the served repo, the model name, and the `keyword` and `vector` lens entries before relying on the connection.
- **Manual check** (before the pull request opens). For each client, on Miela or the fixture repo, with the key exported: start the client in a subfolder of the repo. Call `status`, and confirm the served repo is the repo root and the vector lens is available. Call `search` once. Record the working directory each client used and whether it passed the environment. If a client fails a check, make the per-project line its main line in the README, and say why.
- **Test expectation.** None in the suite. This unit changes docs only, and the manual check is its proof.
- **Verification.** The README lines work as written on this machine for both clients. The recorded check results sit next to them.

---

## Verification Contract

| Gate | How | When |
|---|---|---|
| Suite with no key and no network | `uv run pytest` | After each unit, and on the pull request head |
| Stdio smoke tests | The child-process tests in `tests/test_server.py`, inside the suite | Every suite run |
| Client check | Manual, for Claude Code and Grok. Results go into the README. | Before the pull request opens |
| Review gate | `/ce-code-review`, then `/ie-review`, then `/cubic-loop` in local mode | On the pull request head commit |
| CI | The GitHub Actions workflow from EP-03 | On every push |

---

## Definition of Done

- `conv-map serve` runs a stdio MCP server with the `index`, `search`, and `status` tools.
- Through the in-memory client, `search` returns the same hits as the command (EP-05 "Done when").
- Every tool returns one compact JSON text block and no structured content, through the one result helper.
- Every exit-2 case of `index` and `search`, the exit-1 case of `index`, the first-build refusal, and the no-lens-answered search have tests, and the error-text tests compare the message without the SDK and CLI prefixes (and, for the exit-1 case, without each run's own log path).
- The child-process smoke tests pass. `status` answers over real stdio. With no client, stdout stays empty and the process exits 0. A stray `print` does not reach stdout.
- A server started outside a git repo, without `--repo`, answers every tool with a tool error that names the folder.
- The annotations, the search limit text, and the absence of any output schema are asserted by a `list_tools` test.
- The README has the install lines, the key warning, the per-project fallback, the final `status` check, and the recorded client check.
- `mcp` is the only new runtime dependency. It is pinned below 3, and the pull request says why and names its transitive packages.
- No test uses a real key or the network. The diff holds no debug code and no abandoned attempts.
- The review gate passed on the pull request head. If the result differs from F-11 in docs/PRD.md or EP-05 in docs/EPICS.md, those docs change in the same commit.

---

## Open Questions

- **Settled by the INDEX on 2026-09-28: how a tool reports a run that could not finish.** Where `index` exits 1, the tool raises a `ToolError` that says how far the run got and that the next run resumes. Where a lens command exits 1, the tool returns the full result marked as an error, so the hits and the lens reasons stay visible.
- **Deferred: should `serve` read `CLAUDE_PROJECT_DIR`?** Claude Code sets it for servers that need the project root. Recommended: no. `serve` stays independent of any one client, and the per-project line is the fallback. Revisit if the manual check fails and that fallback proves clumsy.
