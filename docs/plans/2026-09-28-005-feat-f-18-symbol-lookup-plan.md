---
title: F-18 Symbol lookup - Plan
type: feat
date: 2026-09-28
origin: docs/PRD.md
artifact_contract: ce-unified-plan/v1
artifact_readiness: implementation-ready
product_contract_source: legacy-requirements
execution: code
---

# F-18 Symbol lookup - Plan

## Goal Capsule

- **Objective.** An agent asks CodeGrasp, by name, where a Ruby symbol is defined and, on request, where it is used. CodeGrasp asks a language server and returns repo paths and line ranges in the shared result shape. This is F-18 (symbol lookup), the second half of EP-07 (exact text and symbols). Solargraph is the default server. Ruby LSP runs only when the person names it.
- **Authority, highest first.** AGENTS.md; then docs/PRD.md and docs/EPICS.md; then the shared decisions in docs/plans/INDEX-phase-1.md; then this plan.
- **Execution profile.** One branch and one pull request into `main`. It starts after F-17 (exact search) has merged, because both plans change `src/codegrasp/cli.py` and `src/codegrasp/server.py`. The units land in order: the client, the name lookup, the command and status, then the Miela start-time measurement, then the MCP tool, then the docs. Gate: `uv run pytest` with no API key and no network, then the review gate in AGENTS.md.
- **Stop conditions.** Stop and ask David if the work needs a new runtime dependency. Stop if CodeGrasp itself would write anything in the target repo outside `.codegrasp/`. Stop if the default server would write anything in the target repo, which the Miela check would show. Stop if an INDEX shared decision must change. Stop if the live Solargraph test shows that workspace symbol search or references do not behave as the Sources section says.
- **Tail ownership.** The implementer runs the gate and opens the pull request. David merges.

---

## Product Contract

### Summary

CodeGrasp gains a symbol lens. `codegrasp symbol NAME` and the MCP tool `symbol` start a language server in the target repo, ask it where NAME is defined and, when asked, where it is referenced, and stop it again. Solargraph is the default for a Ruby repo. Ruby LSP, or any other server, runs only when the person names it with `--lsp-command`. With no server, the command cannot run and says why. A crash and a hang each get their own status.

Solargraph does not boot the app, does not touch its database, and creates nothing in the repo. It does evaluate the repo's `Gemfile` and gemspecs in a child Ruby process, and it loads plugins named in the repo's `.solargraph.yml`. So symbol lookup should point only at a repo you trust. The same pull request changes hard rule 4 in AGENTS.md and constraint 3 in docs/PRD.md: a server the person names may write its own folder in the target repo, as Ruby LSP writes `.ruby-lsp/`.

### Problem Frame

Meaning search is weak at a precise name. An editor answers "where is this defined" through a language service, and an agent should get that answer without opening IntelliJ (EP-07, exact text and symbols). The Phase 1 exit line in docs/ROADMAP.md says: "If a language server is installed, you can ask where a symbol is defined." A language server is thinner than RubyMine (risk R6 in docs/PRD.md). Rails magic such as callbacks and `send` is invisible to it, as it is to the index's syntax chunks (risk R2). The lens must name what it cannot see instead of guessing.

### Requirements

**Lookup (F-18, EP-07)**

- Given a symbol name, return where it is defined, as repo path, start line, end line, and snippet. F-18 acceptance: "A fixture with a language server returns the definition line."
- On request, also return where it is referenced. EP-07 story: "Ask a language server for a definition and for references."
- Accept the name forms an agent types: `Foo::Bar` (a class, module, or constant), `Foo#bar` or `Foo.bar` (a method with its owner), and a bare `bar` or `Bar`. Reject any other form with a message that lists these.

**When the lens cannot run, fails, or hangs (F-18, goal G2, hard rule 8)**

- F-18 acceptance: "With no language server, the tool is skipped and the report says so." EP-07 story: "With no language server, skip and say so." Symbol lookup is a single-lens command, so under the INDEX this means: the command cannot run and exits 2 with the reason on stderr, the MCP tool raises a tool error with that reason, and `status` shows the lens as unavailable. The status name `skipped` appears only inside a result where another lens answered, so this plan never uses it.
- A server that crashes gives `failed`. A server that hangs gives `timeout`. Hard rule 8: "A missing tool, a timeout, and a failed child each have their own report line."
- Exit codes follow the INDEX: `answered` is exit 0, `failed` and `timeout` are exit 1, and a lens that cannot run is exit 2.

**Limits (F-18, risks R2 and R6)**

- CodeGrasp does not claim Rails route or callback facts that only RubyMine can see (F-18 acceptance). The docs name what the lens misses and say RubyMine remains the deeper tool. EP-07 story: "Document that Rails-only facts stay with RubyMine."
- Symbol lookup never blocks the index. R6: "Do not block the index on it."

**One answer in two places (EP-07, F-11)**

- The command and the MCP tool return the same result. EP-07 "Done when": "One MCP session can answer a meaning question, an exact string, and, when a language server is present, a definition."

**Writes and trust in the target repo (hard rule 4, PRD constraint 3, INDEX decision 2)**

- CodeGrasp itself writes nothing in the target repo outside `.codegrasp/`. The default server, Solargraph, creates nothing there: its cache lives outside the project. A server the person names with `--lsp-command` may create its own folder. For Ruby LSP that folder is `.ruby-lsp/`, which it ignores in git itself. AGENTS.md hard rule 4 and PRD constraint 3 say so in the same pull request.
- Solargraph runs some Ruby from the repo (the `Gemfile`, the gemspecs, and plugins named in `.solargraph.yml`). The README says so, and says to point symbol lookup only at a repo you trust.

**Tests (AGENTS.md)**

- The default suite passes with no network and no API key. A fake language server with known exit codes stands in for the real one. A test against the real Solargraph runs only on request.

### Acceptance Examples

| Situation | Symbol lens | `codegrasp symbol` | MCP `symbol` tool |
|---|---|---|---|
| Server found, and the name is defined | `answered`, with hits | exit 0, result on stdout | result |
| Server found, and no definition matches | `answered`, no hits | exit 0 | result |
| `--references`, and no definition of the name is in the repo | `answered`, no hits, with the note "no definition of NAME in the repo, so references were not asked; exact search finds text uses" | exit 0 | result |
| No `Gemfile` at the repo root, and no `--lsp-command` | cannot run (no result): "no Gemfile at the repo root, so no default server; pass --lsp-command to name one" | exit 2, message on stderr, stdout empty | tool error with that message |
| A `Gemfile`, but `solargraph` is not found | cannot run (no result): solargraph not found, with the install hint and `--lsp-command` | exit 2 | tool error |
| `--lsp-command` names a program that is not found | cannot run (no result): command not found | exit 2 | tool error |
| The server exits with code 127 before it answers `initialize`, for example an rbenv shim whose Ruby lacks the gem | cannot run (no result): the server's last stderr line, then the install hint | exit 2 | tool error |
| `--lsp-command` names Ruby LSP (any word with the base name `ruby-lsp`) | the Ruby LSP notice on stderr on every start, then one of the other rows | as that row | as that row; `serve` prints the notice once at start, and the tool description names the side effect |
| The server exits during the start or during a request, with any other outcome | `failed`, with the exit code and the last stderr line | exit 1, result on stdout | the full result, marked as an error (`isError` true) |
| The server does not answer in time | `timeout`, naming the step that timed out | exit 1, result on stdout | the full result, marked as an error |
| The name is empty, holds a line break, or still holds a space or a parenthesis after normalizing | bad use; the message lists the accepted forms | exit 2 | tool error |
| `--limit` is outside 1 to 50 | bad use | exit 2 | tool error |

In every "cannot run" row except the exit-127 row, `codegrasp status` shows the symbol lens as unavailable with the same reason. `status` cannot see the exit-127 case without starting the server, so for that row it shows the lens available with the shim note. On exit 2 the command prints no JSON: the INDEX says the message goes to stderr, and stdout stays empty.

### Scope Boundaries

Out of scope (the EP-07 "Out of scope" line and "Not in these phases" in docs/ROADMAP.md):

- Rebuilding or embedding IntelliJ, and IDE-grade facts beyond a language server.
- Rename, code actions, formatting, diagnostics, and any other request that edits code or reports on its quality.
- Rails route, callback, and `send` facts.

### Deferred to Follow-Up Work

- **Keeping one language server alive across MCP calls.** That means reuse, a restart when a Ruby file changes (a fingerprint of the `.rb` files), one symbol request at a time, a background start, and a stop hook through the SDK's lifespan. Trigger: the Miela start time measured in this pull request is over 10 seconds, or over the MCP client's tool timeout. When the trigger is met, the pull request names the GitHub issue that tracks this work.
- A second workspace symbol search that checks a method's owner, for a server that names no owner. Add it if Ruby LSP by flag sees real use.
- Telling a running server which files changed (`workspace/didChangeWatchedFiles`). It only matters once a server stays alive.
- Definitions inside gems, reported with a clearly named field. Add it when a feature id asks for facts outside the repo.
- Opening a file (`textDocument/didOpen`) before a references request. Neither Solargraph nor Ruby LSP needs it. Add it when a server that needs it is named.
- A flag for the start and request timeouts. Add it when a real repo needs more than the built-in limits.
- Ruby LSP indexing options, for example skipping gems, to speed up its start when a person names it.
- A setting that stops `ruby-lsp-rails` from booting the app, if Shopify/ruby-lsp-rails issue 382 ever ships one.

### Dependencies

- **EP-03 (the local index):** the package, the CLI, the status report in `src/codegrasp/index.py`, the walk module (its deny matcher and its list of listed paths), and the test helper that copies the shared `sample_repo` fixture, makes it a git repo, and writes the secret-shaped files at run time.
- **EP-04 (search):** the snippet cut helper in `search.py`, and the text printer for hits and lens lines in `cli.py`.
- **EP-05 (the agent connection):** `build_server(repo)`, its way to register a tool, and its explicit-result helper that returns one compact JSON text block and marks an error result. Sync tools run on worker threads, so a slow start blocks only its own call.
- **F-17 (exact search):** merges first. Both plans change the same command and server files, and F-17's one-session test is the base for the EP-07 done-when test here.

### Sources

- docs/PRD.md: F-18, goal G2, risks R2 and R6, constraint 3. docs/EPICS.md: EP-07. docs/ROADMAP.md: the Phase 1 exit line. AGENTS.md: hard rules 1, 4, 5, 8, 9, and 11, and the Tests section. docs/CONTEXT.md: the "Structure" lens.
- docs/plans/INDEX-phase-1.md: decision 2 (Solargraph by default; Ruby LSP only when the person names it), the commands, the MCP tools, the result shape, the status shape, the text output rule, the exit codes, and the facts table.
- The Solargraph gem 0.60.0, read on 2026-09-28. The validation pass checked these in the source:
  - `workspace/symbol` returns each symbol's `name` as its pin path, such as `Invoice#total` and `Invoice.overdue`, and `containerName` as its namespace.
  - The search is fuzzy (a substring or a close spelling match) and has no result cap, so CodeGrasp's exact filter is required, and a short bare name can return a long list.
  - It searches the document symbols of the workspace's mapped files, not gems. `document_symbols` applies no visibility filter, so private methods are expected. The live test confirms this.
  - Its default config maps `**/*.rb`, `Gemfile`, `Rakefile`, and `*.gemspec`, and leaves out `spec/`, `test/`, `vendor/`, and `.bundle/`. So `.rake` files and ERB views are not mapped. It does not read `.gitignore`, so ignored `.rb` files such as `tmp/**/*.rb` are mapped when present, and it maps at most 5,000 files. A repo's `.solargraph.yml` changes all of this.
  - The `initialize` handler starts mapping the workspace before it sends its reply. The mapping thread sends `window/workDoneProgress/create` and the `$/progress` begin ("Mapping workspace") without waiting, and only when the client declared `window.workDoneProgress`. So progress can arrive before the `initialize` reply.
  - `textDocument/references` is position-based, and it reads workspace files without `didOpen`.
  - It advertises `utf-32` positions only when the client offers them, and its source carries a FIXME that its positions may differ from UTF-16 ones. For ASCII identifiers the two agree.
  - It runs Ruby from the repo: it `require`s each plugin named under `plugins:` in `.solargraph.yml` while it handles `initialize`; it runs `ruby -e` with `Bundler.definition` in the repo folder, which evaluates the `Gemfile`; and it evaluates each `*.gemspec` in a child Ruby. It runs `solargraph cache` and `yard` as subprocesses, which write under its cache folder and inside gem folders, not in the repo.
  - Its cache lives in `SOLARGRAPH_CACHE`, the XDG cache folder, or the home folder, never in the repo.
- The Ruby LSP gem 0.26.10, the opt-in server, read on 2026-09-28:
  - The launcher sets up its bundle from its working directory. It writes `.ruby-lsp/` with a `.gitignore` of `*`, and it runs `bundle install`. For a Rails app it adds the `ruby-lsp-rails` add-on to that bundle. A `Gemfile` without a `Gemfile.lock` makes it exit with code 78 and a message on stderr.
  - Log text goes to stderr. Protocol messages go to stdout.
  - It reports indexing progress only when the client declares `window.workDoneProgress`, right after its reply to `initialize`. Indexing runs in the background after `initialized`.
  - Workspace symbol search is fuzzy. It leaves out symbols in gems and private symbols. A method symbol carries the method name only, with an empty container.
  - References for a method match by method name only, in `.rb` files under the repo. A position on the `class` keyword does not resolve to the class, so the position must be on the name.
  - It has no switch that turns off all add-ons. It accepts per-add-on settings under `addonSettings`.
- The Ruby LSP Rails add-on docs (shopify.github.io/ruby-lsp/rails-add-on.html) and Shopify/ruby-lsp-rails issue 382, read on 2026-09-28: the add-on spawns `rails runner`, which boots the app and reaches its database. No setting turns the add-on or its runner off, and issue 382 asking for one is open.
- This machine on 2026-09-28: `solargraph` 0.60.0 is on the PATH for rbenv Ruby 3.4.9. For Ruby 3.4.8 the rbenv shim prints "rbenv: solargraph: command not found" and exits with code 127. `ruby-lsp` 0.26.10 is installed for Ruby 3.4.9, with no shim on the PATH. Miela pins Ruby 3.4.8, which has neither server. Miela has a `Gemfile.lock` and no `.ruby-lsp/` folder.

---

## Planning Contract

### Key Technical Decisions

- **A standard library client in `src/codegrasp/lsp.py`, driven by one loop.** The protocol is JSON behind a `Content-Length` header over stdio. `subprocess`, `selectors`, `os`, and `json` cover it. There is no reader thread, no stderr thread, and no write lock, because requests are strictly one at a time. After each send, one pump loop waits on the server's stdout and stderr with `selectors`, reads with unbuffered `os.read`, parses frames from a byte buffer, answers server requests and tracks progress inline, keeps the stderr tail, and returns when the awaited reply arrives or the deadline passes. The end of stdout plus the process's exit code gives the crash outcome. `selectors` on pipes works on macOS and Linux, the same platforms as EP-03's run lock. There is no new dependency.
- **Server choice follows one order.** An explicit `--lsp-command` wins. Its first word must be on the PATH, or a path to a program. Without it, Solargraph runs as `solargraph stdio` when the repo root has a `Gemfile` and `solargraph` is on the PATH. Without a `Gemfile`, the command cannot run, with the message "no Gemfile at the repo root, so no default server; pass --lsp-command to name one". Without `solargraph`, the message gives the install hint and names `--lsp-command`. This follows David's decision 2. Solargraph boots nothing and creates nothing in the repo, though it does evaluate the repo's `Gemfile`, gemspecs, and `.solargraph.yml` plugins. Ruby LSP runs only when the person names it, which is an explicit opt-in to its side effects. A repo that does not look like Ruby never starts a Ruby tool.
- **Two trust boundaries.** First, only a person sets the server command. `--lsp-command` exists on `codegrasp symbol`, `codegrasp status`, and `codegrasp serve`. The MCP tool takes no command argument, so an agent can never make CodeGrasp run a program. The string is split with `shlex` and run without a shell. Second, the repo itself: its `Gemfile`, its gemspecs, and its `.solargraph.yml` are Ruby that the default server evaluates. So symbol lookup points only at a repo the person trusts, and the README says so.
- **The server starts in the repo root, without the API key.** A server builds its view of the project from its working directory, and Ruby LSP also builds its bundle there. The server inherits the rest of the environment, because Ruby needs `PATH`, `HOME`, and the rbenv variables. It does not need `OPENROUTER_API_KEY`, so the child never gets it, and neither do the subprocesses Solargraph starts.
- **Every request from the server gets a reply.** These get an empty result: `window/workDoneProgress/create`, `client/registerCapability`, `client/unregisterCapability`, the `workspace/.../refresh` requests, and `window/showMessageRequest`. `workspace/configuration` gets one empty item per item asked. Any other request gets a "method not found" error. The server never waits on CodeGrasp.
- **Wait for indexing to end before asking.** CodeGrasp declares `window.workDoneProgress`. It tracks progress from the first byte, because Solargraph can open its progress before its `initialize` reply. After `initialized`, it allows a settle time of about one second for a progress begin, then waits while any progress token is open. Ruby LSP reports its indexing the same way and answers with partial results before it ends. An early question would miss symbols in either server. When no progress arrived at all, the answered lens adds the note "the server sent no indexing progress; results may be partial". The whole start, from launch to the end of indexing, shares one time budget.
- **Stderr is read in the same loop, and the last lines are kept.** A full stderr pipe would block the server, for example during Ruby LSP's `bundle install`. The last lines become the reason for a `failed` status.
- **Exit code 127 before the handshake means "not installed".** Code 127 is the standard "command not found" code, and the rbenv shim uses it when the repo's Ruby lacks the gem. When the process exits with 127 before the `initialize` reply, the command cannot run (exit 2), with the shim's stderr line and the install hint. No rbenv message is parsed. A 127 after the handshake is `failed`, because the server did start.
- **Timeouts are named constants.** The start gets 300 seconds. That covers Solargraph mapping a large workspace and, for Ruby LSP by flag, a first `bundle install` plus indexing. Each request gets 30 seconds. Stopping gets a short grace period, then terminate, then kill. Tests shrink the constants. There is no user flag in this plan.
- **Names are normalized, then matched exactly, per form.** CodeGrasp strips surrounding whitespace, one leading `::`, and one trailing `()`. A name that is then empty, or still holds a line break, a space, or a parenthesis, is bad use, and the message lists the accepted forms: `Foo::Bar`, `Foo#bar`, `Foo.bar`, `bar`.

  | Name, after normalizing | Form | Query sent to the server | A symbol matches when |
  |---|---|---|---|
  | holds `#` or `.`, such as `Foo#bar` or `Billing::Invoice.overdue` | a method with its owner | the part after the last `#` or `.` | it is a method with that short name, and, when the server names an owner, the owner matches the part before the separator by the constant-path rule |
  | otherwise starts with an uppercase letter, such as `Foo::Bar` or `Bar` | constant path | the name | its full name equals the name, or ends with `::` plus the name |
  | anything else, such as `bar`, `paid?`, or `[]` | short name | the name | its short name equals the name |

  Matching is case-sensitive. `#` and `.` match alike, and the snippet shows `def self.bar` for a class method. Treating the two separators alike is a deliberate shortcut: the code marks it with a `# NOTE:` comment that names the upgrade path, which is to split them when an agent needs the difference.
- **The owner comes from the server, or the note says it was not checked.** Solargraph, the default, names the owner in `name` and `containerName`, so one search is enough. When a server names no owner, as Ruby LSP by flag does, `Foo#bar` matches on the short name, every match comes back, and the note says "this server does not name method owners, so the owner was not checked".
- **References are asked at the name, on the definition's first line.** CodeGrasp reads that line from the repo and finds the short name after the keyword. It converts the column to UTF-16 units, the protocol default, and it never offers `utf-32`. For ASCII identifiers, Solargraph's positions agree either way. If the name is not on that line, it uses the start of the range. It asks with `includeDeclaration: false` and also drops any location equal to the definition. When several definitions match, it asks at the first one, by path and then line, and the note says so.
- **References need a definition in the repo.** With `--references` and no matching definition in the repo, CodeGrasp asks no references request. The lens is `answered` with no hits and the note "no definition of NAME in the repo, so references were not asked; exact search finds text uses".
- **Locations outside the repo, or ignored, are left out and counted.** The INDEX says paths are relative to the repo, and a gem path would leak local machine paths into agent context. For this lens, "ignored" means a path the walk's deny matcher denies, or a path that is not in the walk's listing. That covers gitignored `.rb` files that Solargraph maps anyway. CodeGrasp never reads an outside or ignored file, not even for a snippet.
- **Snippets come from the repo files and follow the search cut rule.** A definition hit covers the whole definition range, and its snippet is cut by EP-04's helper. A reference hit covers one line.
- **Every hit carries the same fields.** The base fields, with `found_by` set to `["symbol"]`, plus `name`, `kind`, `role`, and `truncated` on every hit. `name` is the most qualified name the server gives. `kind` comes from the protocol's symbol kind table, such as `class`, `module`, `method`, or `constant`. `role` is `definition` or `reference`. A reference hit carries its target's `name` and `kind`, and `truncated` false.
- **Hits are sorted, then cut by one limit.** Definitions come first, sorted by path and then line. References follow, sorted the same way, with duplicates removed. Then `--limit` cuts the list. The default is 20, and the allowed range is 1 to 50. Anything cut is counted in the note. There is no separate limit flag on the lens entry.
- **An answered lens says what the reader should know in one `note`.** The INDEX allows one optional sentence on an answered lens. This lens joins its facts into that sentence: locations left out as outside the repo or ignored, hits cut by the limit, the owner not checked, no indexing progress, references asked at the first of several definitions, and, when Solargraph runs and the repo has no `.solargraph.yml`, "tests under spec/ and test/ were not searched" on a references answer.
- **Every call starts a fresh server.** The command and the MCP tool take the same path: start the server, ask, and stop it. The MCP server holds no server between calls. Right after the command unit, the implementer measures the start time on Miela and records it in the pull request. The tool description states that time. Reuse across calls is deferred, with the trigger in Deferred to Follow-Up Work.
- **`status` never starts a server.** `codegrasp status` takes `--lsp-command` too, with the same choice rule as `symbol` and `serve`. Its symbol entry follows the INDEX status shape: `available`, `command` (the server command it would run, or null when none was chosen), and a `reason` when unavailable. `available` means the lens can be asked: a server command was chosen, by `--lsp-command` or by default when the repo root has a `Gemfile`, and its program was found. `status` started nothing to find out. When the found program lives in a version-manager shims folder, which is a folder named `shims` (rbenv, asdf, and mise all use one), the entry adds the note "found a version-manager shim; the repo's Ruby may not have the gem; run codegrasp symbol to check".
- **Notices go to stderr, never to stdout.** CodeGrasp treats the command as Ruby LSP when any word of the split command has the base name `ruby-lsp`, as in `ruby-lsp` or `bundle exec ruby-lsp`. The command then prints the Ruby LSP notice on every start. The notice says that Ruby LSP creates `.ruby-lsp/` in the repo and runs `bundle install`, that for a Rails app its `ruby-lsp-rails` add-on boots the app with `rails runner` in development mode and connects to its database, that no setting turns this off (Shopify/ruby-lsp-rails issue 382 is open), and that the first start can take minutes. `serve` prints the notice once when it starts. For the Solargraph default, when the start takes more than a few seconds, one line says the workspace is being mapped and that Solargraph may build gem caches in the home folder.

### High-Level Technical Design

The session with the server, for one call:

```mermaid
sequenceDiagram
  participant C as CodeGrasp
  participant S as Language server
  C->>S: start in the repo root, API key removed from the environment
  C->>S: initialize (rootUri, workspaceFolders, window.workDoneProgress)
  S->>C: window/workDoneProgress/create (Solargraph can send it before its reply)
  C-->>S: empty result
  S-->>C: $/progress begin
  S-->>C: initialize result
  C->>S: initialized
  Note over S: maps or indexes the repo
  S-->>C: $/progress end
  C->>S: workspace/symbol (the name, or the method's short name)
  S-->>C: symbols
  opt references were asked and a definition matched
    C->>S: textDocument/references (at the name, includeDeclaration false)
    S-->>C: locations
  end
  C->>S: shutdown
  S-->>C: empty result
  C->>S: exit
```

How a call ends:

```mermaid
flowchart TB
  A[symbol NAME] --> V{name valid after normalizing?}
  V -->|no| X0[bad use, exit 2]
  V -->|yes| B{--lsp-command given?}
  B -->|yes| C{program found?}
  C -->|no| X3[cannot run: command not found, exit 2]
  C -->|yes| N{any word is ruby-lsp?}
  N -->|yes| F[print the Ruby LSP notice]
  N -->|no| G[start and handshake]
  F --> G
  B -->|no| D{Gemfile at the repo root?}
  D -->|no| X1[cannot run: no Gemfile, so no default server, exit 2]
  D -->|yes| E{solargraph on the PATH?}
  E -->|no| X2[cannot run: solargraph not found, exit 2]
  E -->|yes| G
  G -->|exit code 127 before the initialize reply| X6[cannot run: not installed for this Ruby, exit 2]
  G -->|process exits with any other outcome| X4[failed, exit 1]
  G -->|no reply in time| X5[timeout, exit 1]
  G -->|ready| H[ask, filter, sort, cut, build hits]
  H --> Y[answered, exit 0]
  Y --> Z[stop the server]
  X4 --> Z
  X5 --> Z
```

### Assumptions

- EP-03's walk module exposes its deny matcher and the set of paths it listed. The symbol lens uses both to decide "ignored".
- EP-04 exposes its snippet cut helper in `search.py` and the text printer for hits and lens lines in `cli.py`.
- EP-05 exposes `build_server(repo)`, its tool registration, and its explicit-result helper, and the SDK runs sync tools on worker threads.
- EP-03's test helper copies the shared `sample_repo` fixture, which holds a `Gemfile`, `app/models/invoice.rb` (`Billing::Invoice` with `total`, `self.overdue`, and a private `secret_helper`), `spec/models/invoice_spec.rb`, and `vendor/bundle/ruby/gem.rb`. It writes `.env` with the fake secret, and a `.gitignore` that ignores `ignored_dir/`, into the temporary copy.
- Solargraph maps Miela's workspace within the 300-second start budget. The Miela check measures it.

### Alternatives Considered

- **Ruby LSP by default.** David first chose it (decision 2). The Ruby LSP gem source and the Rails add-on docs then showed three things. On a Rails app, the add-on boots the app and connects to its database, and no switch stops it. Its symbol search leaves out private methods. It names no method owner. David moved the default to Solargraph on 2026-09-28. Ruby LSP stays one flag away.
- **Keep one server alive across MCP calls.** It saves the start time on every call after the first, but it needs reuse, a restart on Ruby file changes, a lock, a background start, and a stop hook, all resting on a start time nobody has measured yet. Deferred, with a measured trigger.
- **A second workspace symbol search for the owner, when the server names none.** Its only user is the opt-in Ruby LSP. The note that the owner was not checked is honest and costs nothing.
- **Reader and stderr threads with a write lock.** Requests are strictly one at a time, so one pump loop is enough, and it is easier to reason about in tests.
- **Document symbols for the owner and the name position.** `textDocument/documentSymbol` gives a tree and exact name ranges. It costs one more request per candidate file and a tree walk. The server's own owner name and the first-line name search are smaller and cover normal Ruby.

### Risks & Dependencies

| Risk | What we do |
|---|---|
| Ruby LSP by flag, on a Rails app: its `ruby-lsp-rails` add-on boots the app with `rails runner` and connects to its database. No setting turns this off (Shopify/ruby-lsp-rails issue 382). | Ruby LSP runs only when the person names it. The notice prints on every start, `serve` prints it at start, the tool description names it, and the README says so. The default, Solargraph, boots nothing. |
| Solargraph runs Ruby from the repo: the `Gemfile`, the gemspecs, and plugins named in `.solargraph.yml`. | The README names this second trust boundary and says to point symbol lookup only at a trusted repo. The key never reaches the server or its subprocesses. The Miela check confirms Miela's `Gemfile` has no `plugin` lines. |
| The repo's Ruby has no server. Miela pins Ruby 3.4.8, which has neither `solargraph` nor `ruby-lsp`. With rbenv, a shim can be on the PATH while the repo's Ruby lacks the gem. | Exit code 127 before the handshake makes the command unable to run (exit 2), with the shim's line and the install hint. `status` notes a version-manager shim. The README says to install `solargraph` for the repo's Ruby and then run `rbenv rehash`. |
| Every call starts a server, and the first start of Solargraph may build gem caches. Ruby LSP by flag runs `bundle install`, which can need the network. | The 300-second start budget, the slow-start line or the notice, and the measured Miela time in the tool description. Reuse is deferred with a measured trigger. The default suite never runs a real server. |
| The MCP client's tool timeout ends a call while the server is still starting. | The call's own start budget still bounds the child, and the child is always stopped when the call ends. The README says to raise the client's tool timeout (`MCP_TOOL_TIMEOUT` in Claude Code). |
| Solargraph's default config leaves out `spec/`, `test/`, `vendor/`, and `.bundle/`, maps no `.rake` or ERB files, and does not see Rails-generated methods such as associations and attribute methods. | Named in the README and in the tool description. A references answer notes that tests were not searched. RubyMine remains the deeper tool, and exact search (F-17) finds text uses. |
| Private methods are expected from Solargraph, because no visibility filter applies. That is read from the source, not run. | The opt-in live test checks that a private method is found. If it is not, the README says so. |
| With Ruby LSP by flag, private methods and gem code are not found, method symbols name no owner, and method references match by name only and only in `.rb` files. | Named in the README. The owner note appears on every answer where it applies. |
| A short bare name matches many symbols, because the server's search is fuzzy with no cap. | CodeGrasp's exact filter, the sort, and the limit keep the answer small, and the note counts what was cut. |
| Two symbol calls at once, or the command and the MCP server at once, start two servers in the same repo. | Low risk: agents call tools one at a time. Not handled in this plan. |

### Open Questions

- **Settled on 2026-09-28: a shim with no gem behind it.** The shim exits with code 127 before the handshake, so the command cannot run (exit 2), with the shim's stderr line and the install hint. This matches the INDEX rule that a missing tool gets its own reason. No rbenv message is parsed.
- **Settled in the INDEX on 2026-09-28: the role in text output.** A lens may add one short label after the location, so each hit line ends with `(definition)` or `(reference)`. `--json` always carries `role`.

### System-Wide Impact

- **The target repo.** With the default, Solargraph, neither CodeGrasp nor the server creates anything in the target repo, but Solargraph evaluates the repo's `Gemfile`, gemspecs, and `.solargraph.yml` plugins. When the person names Ruby LSP, it creates `.ruby-lsp/`, which ignores itself in git, and for a Rails app its add-on boots the app in development mode and connects to its database. CodeGrasp itself still writes only `.codegrasp/`.
- **The home folder.** Solargraph may write gem caches under `SOLARGRAPH_CACHE`, the XDG cache folder, or the home folder, and its `solargraph cache` and `yard` subprocesses write inside gem folders.
- **Processes.** Each `codegrasp symbol` call and each MCP `symbol` call starts and stops one server. The MCP server holds none between calls.
- **CI.** No change. The default suite uses the fake server, and the live tests are off by default.

---

## Implementation Units

### Language server client (F-18)

- **Goal.** Talk to any stdio language server: start it, finish the handshake, ask, and stop it. Report a crash as `failed`, a hang as `timeout`, and a command that is not installed as its own outcome.
- **Requirements.** F-18 lookup needs a working session. Hard rule 8 needs a separate report line for a failed child and for a timeout.
- **Dependencies.** None inside this plan.
- **Files.** `src/codegrasp/lsp.py` (create), `tests/fixtures/fake_lsp.py` (create), `tests/test_lsp.py` (create).
- **Approach.**
  - Start the command from an argument list in the repo root. Use pipes for stdin, stdout, and stderr, and pass the environment from EP-03's child-environment helper, which removes `OPENROUTER_API_KEY`.
  - One pump loop does the reading, as the Key Technical Decisions say. It parses frames: headers up to a blank line, a required `Content-Length`, then exactly that many bytes of UTF-8 JSON.
  - While it waits, the loop answers server requests at once, with the replies listed in the Key Technical Decisions. It tracks open progress tokens from `$/progress` begin and end, from the first byte on. It adds `window/logMessage` and `window/showMessage` text to the tail. It ignores other notifications. It records whether any progress arrived, so the lookup can add the no-progress note.
  - The start sends `initialize`, waits for its reply, sends `initialized`, allows the settle time, and waits while progress is open, all within the start budget. A request waits for its reply up to its own timeout.
  - Stopping sends `shutdown`, waits briefly, sends `exit`, and then terminates and kills the process if it is still alive. Every call stops its server, whatever its outcome.
  - Each step ends in one of four outcomes: ready; not installed, when the process exits with code 127 before the `initialize` reply; `failed`, with the exit code and the last stderr or log line; or `timeout`, naming the step (start, indexing, or the request's method).
- **Patterns to follow.** The lens statuses and reasons in the INDEX. The timeouts as constants in one place.
- **Test scenarios** (`tests/test_lsp.py`, driving `tests/fixtures/fake_lsp.py`; the fake takes a mode, an answer style, and a log file path in the test's temp folder, and builds its locations from its working directory):
  - Framing: two frames in one read, one frame split across reads, and a body with a multi-byte character, where `Content-Length` counts bytes. All three parse into the right messages.
  - Normal mode: start, ask `workspace/symbol` for `Invoice`, stop. The fake's log shows `initialize`, `initialized`, `workspace/symbol`, `shutdown`, and `exit`, in that order, and the process has ended.
  - Working directory: the fake logs its working directory, and it equals the resolved repo root.
  - Environment: with `OPENROUTER_API_KEY=sk-test-sentinel` set in the test, the fake logs whether the variable reached it. It did not.
  - Chatty mode: before it answers `initialize`, the fake sends `workspace/configuration` with two items, `client/registerCapability`, and an unknown request `x/custom`. It waits for all three replies. The start succeeds. The log shows two empty items, an empty result, and a "method not found" error.
  - Progress mode: the fake opens a progress titled "Mapping workspace" after its `initialize` reply and ends it 300 milliseconds after `initialized`. The log shows that `workspace/symbol` arrived after the progress end.
  - Early progress (required, because Solargraph does this): the fake sends `window/workDoneProgress/create` and opens its progress before it answers `initialize`, then ends it 300 milliseconds after `initialized`. The log again shows `workspace/symbol` after the progress end.
  - No progress: the fake never reports progress. The start succeeds after the settle time, and the client reports that no progress arrived.
  - Crash mode: the fake prints "fake-lsp: boom" to stderr and exits with code 3 before it reads anything. The outcome is `failed`, and its reason holds "exit code 3" and "fake-lsp: boom".
  - Not-installed mode: the fake prints "rbenv: solargraph: command not found" to stderr and exits with code 127 before it reads anything. The outcome is not installed, not `failed`, and it carries that stderr line.
  - Late 127: the fake answers `initialize`, then exits with code 127. The outcome is `failed`, because the server did start.
  - Hang mode: the fake reads `initialize` and never answers. With the start timeout shrunk to 1 second, the outcome is `timeout`, naming the start. The fake process is gone afterward.
  - Request hang: the fake finishes the handshake but never answers `workspace/symbol`. With the request timeout shrunk, the outcome is `timeout`, naming `workspace/symbol`.
  - Large stderr: the fake writes 1 MB to stderr during the start and then works normally. The start succeeds, which proves the loop drains stderr.
- **Verification.** Every scenario passes with no network. No child process outlives its test.

### Name lookup and the symbol result (F-18)

- **Goal.** Turn a typed name into definition hits, and on request reference hits, in the INDEX result shape, using a ready client.
- **Requirements.** F-18 acceptance for the definition line. The EP-07 story for definitions and references. The INDEX result shape. Hard rule 4, and the INDEX rule that no lens opens a denied file.
- **Dependencies.** Language server client. EP-03's walk module and fixture helper. EP-04's snippet cut helper.
- **Files.** `src/codegrasp/lsp.py` (modify), `tests/test_lsp.py` (modify). No new committed fixture: the tests use EP-03's `sample_repo` and write the extra files into the temporary copy at test time: `app/models/report.rb` (a `Report` class with its own `total`), `app/services/billing.rb` (a call to `invoice.total`), and `spec/services/billing_spec.rb` (a spec caller of `total`).
- **Approach.**
  - Normalize the name and pick its form and match rule from the Key Technical Decisions table. A name that fails normalizing is bad use.
  - Filter the server's symbols by the match rule. For a method with an owner, take the owner from the server's `name` or `containerName`, as Solargraph gives them. When the server names none, keep every method with the short name and add the owner note.
  - Convert each location: turn the URI into a path, resolve symlinks on both the path and the repo root, and keep the location only if it is inside the repo, not denied, and in the walk's listing. Count what is left out.
  - Build definition hits with the full definition range, a snippet cut by EP-04's helper, and every hit field. Sort by path, then line, and remove duplicates.
  - For references: with no matching definition, ask nothing and add the no-definition note. Otherwise take the first definition, find the name's column on its first line in UTF-16 units, ask with `includeDeclaration: false`, drop the definition itself, make one-line hits, sort them by path and then line, and remove duplicates.
  - Apply `limit` to all hits, definitions first. Join every fact the reader should know into one `note`.
  - Return `{"hits": [...], "lenses": [{"name": "symbol", "status": "answered"}]}`, with the `note` on the lens entry when there is one.
- **Patterns to follow.** The hit and lens shape from the INDEX. EP-04's snippet helper. The walk module's deny matcher, which is the same list exact search uses.
- **Test scenarios** (`tests/test_lsp.py`; the fake answers in two styles: Solargraph style, the default, where names read `Billing::Invoice#total` with a `containerName`; and Ruby LSP style, where a method symbol has no owner):
  - `Invoice`: one hit at `app/models/invoice.rb`, with the class's first and last lines, `kind` `class`, `role` `definition`, `found_by` `["symbol"]`, and `truncated` false. This covers the F-18 acceptance line.
  - `Invoice#total`, Solargraph style: the fake has `total` in `Invoice` and in `Report`. Only the `Invoice` method comes back, taken from the server's owner. The log shows one search.
  - `Invoice#total`, Ruby LSP style: both `total` methods come back, and the note says the owner was not checked. The log shows one search.
  - `Invoice.overdue` matches `def self.overdue`, and its snippet shows `def self.overdue`.
  - `Invoice#secret_helper`, a private method the fake lists in Solargraph style, comes back as a definition. CodeGrasp applies no visibility filter of its own.
  - Bare `total`: both methods come back, sorted by path.
  - `Billing::Invoice` matches the class the server names `Billing::Invoice`. Bare `Invoice` also matches it, through the `::` suffix rule. `Voice` does not match `Invoice`.
  - The near matches the fake adds, `Invoices` and `invoice_total`, never come back.
  - A name with no match returns no hits, and the lens is `answered`.
  - Normalizing: `  Invoice  `, `::Billing::Invoice`, `total()`, and `Invoice#total()` each give the same hits as the plain form. `total(x)` and `Invoice total` are bad use, and the message lists `Foo::Bar`, `Foo#bar`, `Foo.bar`, and `bar`.
  - References for `Invoice#total`: the fake returns the definition itself, a call in `app/services/billing.rb`, a call in `vendor/bundle/ruby/gem.rb` (denied), a call in `ignored_dir/x.rb` (gitignored, so not in the walk's listing), and a location in a temp folder outside the repo. The result holds one reference hit, at `app/services/billing.rb`, with that line as its snippet. The note says 3 locations were left out and that tests under `spec/` and `test/` were not searched. The log shows the references position on the `total` name, not on `def`.
  - With a `.solargraph.yml` written into the temp copy, the same references answer carries no note about tests.
  - References out of order: the fake returns the same locations in reverse order, with one duplicate. The hits come back sorted by path and then line, with no duplicate.
  - `--references` for `Invoice#lines`, which the fake does not define: no hits, the no-definition note, and no references request in the log.
  - Several definitions: bare `total` with references asks at the `app/models/invoice.rb` definition, and the note says references were asked at the first of 2 definitions.
  - A class reference is asked at the class name's column, not at the `class` keyword.
  - A definition range of 400 lines gives a cut snippet with `truncated` true, and the hit keeps the full line range.
  - The fake returns a location in `.env`, which EP-03's helper wrote with the fake secret. It is left out, and the fake secret appears nowhere in the output.
  - `--limit 2` on a name with 3 definitions returns 2 hits, and the note says 1 was cut by the limit.
  - A fake that sends no progress gives the no-progress note on the answered lens.
  - Every hit in every scenario above has `found_by`, `name`, `kind`, `role`, and `truncated`.
- **Verification.** Every name form in the Key Technical Decisions table has a passing scenario. No output holds a path outside the repo.

### The symbol command, server choice, and status (F-18, EP-07)

- **Goal.** Ship `codegrasp symbol NAME [--repo PATH] [--references] [--limit N] [--lsp-command CMD] [--json]` and `codegrasp status --lsp-command CMD`. Choose the server by the one order, map each outcome to its exit code, print text by the INDEX rule, and add the symbol entry to `status`. Then measure the start time on Miela.
- **Requirements.** The F-18 skip acceptance, read through the INDEX as "cannot run". The EP-07 story "With no language server, skip and say so." The INDEX commands, exit codes, status shape, and text output rule. Hard rule 9: `status` never writes.
- **Dependencies.** Name lookup and the symbol result. EP-03's CLI and the status report in `src/codegrasp/index.py`. EP-04's text printer.
- **Files.** `src/codegrasp/cli.py` (modify), `src/codegrasp/lsp.py` (modify: server choice and the notices), `src/codegrasp/index.py` (modify: the symbol entry in the status report), `tests/test_symbol_command.py` (create), `tests/test_lsp.py` (modify: the opt-in live tests).
- **Approach.**
  - Server choice follows the Key Technical Decisions. Each "cannot run" message says what to do.
  - Print the Ruby LSP notice on every start when any word of the command has the base name `ruby-lsp`. Print the Solargraph slow-start line when the start passes a few seconds.
  - Cannot run and bad use exit 2, with the message on stderr and nothing on stdout. `failed` and `timeout` exit 1 and still print the result. `answered` exits 0.
  - Text output follows the INDEX rule: a failed or timed-out lens line first (`symbol failed: <reason>`), then the note line (`symbol: <note>`), then each hit as `path:start-end (definition)` or `path:line (reference)` with its snippet indented by two spaces and the cut marker when cut, or `no hits`. `--json` prints the one result object.
  - `status --lsp-command` uses the same choice rule. The symbol entry has `available`, `command`, and a `reason` when unavailable, plus the shim note when the program sits in a folder named `shims`. `status` starts nothing.
  - The live tests run only when `CODEGRASP_LIVE_LSP=1` is set. They live in `tests/test_lsp.py` as opt-in tests, not in a script like EP-04's live check, because they reuse the fixture helper and the same assertions as the fake-server tests, and they need no key and spend no money. The Solargraph test runs when `solargraph` is on the PATH. In a copy of the fixture, it asks for a public method and for a private method and expects both definition lines, and it expects the spec caller not to come back. A second, optional test runs the same lookup with `--lsp-command ruby-lsp` when `ruby-lsp` is on the PATH. Otherwise each skip names the missing condition.
  - Last, the Miela start-time measurement from the Verification Contract. It runs before the MCP unit starts, and its result goes in the pull request.
- **Patterns to follow.** EP-03's command layout and its message style for exit 2. The INDEX exit code table and text output rule.
- **Test scenarios** (`tests/test_symbol_command.py`; a copy of `sample_repo` made into a git repo by EP-03's helper; for the default path, a temp `bin/` folder with an executable named `solargraph` that runs the fake, placed first on the PATH):
  - A `Gemfile` and the fake `solargraph` on the PATH: `symbol Invoice --json` exits 0, and the hit points at the class line. The fake's log shows it was started with the `stdio` argument.
  - The default path prints no Ruby LSP notice, and no `.ruby-lsp/` folder appears in the repo.
  - `--lsp-command ruby-lsp`, with a fake named `ruby-lsp` first on the PATH: stderr holds the notice, which names `.ruby-lsp/`, `bundle install`, `rails runner`, and the database. With a `.ruby-lsp/` folder already in the repo, the notice still prints.
  - `--lsp-command "bundle exec ruby-lsp"`, with a fake `bundle` that runs its remaining arguments and a fake `ruby-lsp`: the notice prints.
  - A `Gemfile` and a PATH with no `solargraph`: exit 2. Stderr names `solargraph`, the install hint, and `--lsp-command`. Stdout is empty.
  - No `Gemfile` and no flag: exit 2, and stderr says "no Gemfile at the repo root, so no default server; pass --lsp-command to name one".
  - `--lsp-command "no-such-server --stdio"`: exit 2, and stderr names `no-such-server`.
  - A fake `solargraph` in not-installed mode: exit 2, stderr holds "rbenv: solargraph: command not found" and the install hint, and stdout is empty.
  - `--lsp-command` with the fake in crash mode: exit 1. With `--json`, stdout holds the result with the `failed` lens, and its reason holds "fake-lsp: boom". In text mode, the first line is `symbol failed:` with that reason, then `no hits`. This proves the lens can fail the command.
  - `--lsp-command` with the fake in hang mode, with shrunk timeouts: exit 1, with the `timeout` lens, and the text's first line names the timeout.
  - `--lsp-command` wins over a `Gemfile` and a `solargraph` on the PATH: the log shows that the flag's fake ran.
  - `--references` and `--limit` reach the lookup: reference hits and the note appear in the output.
  - `--limit 0` and `--limit 51` each exit 2. An empty name exits 2.
  - Text output of a references answer: the note line comes first, then the definition's `path:start-end (definition)` line with its indented snippet, then the reference's `path:line (reference)` line. A cut definition ends with the cut marker line.
  - `status --json` with the fake `solargraph` on the PATH: the symbol entry is available, with `command` `solargraph stdio`. The fake's log file does not exist afterward, which proves no server started.
  - `status` with no `solargraph` on the PATH: the symbol entry is unavailable, with the same reason as the command, and `status` exits 0.
  - `status` with the fake `solargraph` in a temp folder named `shims`: the entry is available, with the shim note.
  - `status --lsp-command "<fake> --stdio" --json`: the entry's `command` is that string.
- **Verification.** Every row of the Acceptance Examples table has a passing scenario. The default suite starts no real language server. The pull request records the Miela start time.

### The symbol tool on the MCP server (F-18, EP-07)

- **Goal.** Add the MCP tool `symbol` with the arguments `name`, `references` (default false), and `limit` (default 20). Each call starts a fresh server, asks, and stops it. Add `--lsp-command` to `codegrasp serve`.
- **Requirements.** EP-07 "Done when": one MCP session answers a meaning question, an exact string, and a definition. F-11: the tools match the command. The INDEX MCP rules: explicit results, annotations, tool errors for exit 2, and error results for exit 1.
- **Dependencies.** The symbol command, server choice, and status, including the measured Miela start time. EP-05's server and its explicit-result helper. F-17's exact tool and its one-session test.
- **Files.** `src/codegrasp/server.py` (modify: the symbol tool, and the status tool's server choice), `src/codegrasp/cli.py` (modify: `serve --lsp-command`), `tests/test_symbol_command.py` (modify).
- **Approach.**
  - Register `symbol` through EP-05's helper, with these annotations: not read-only (a server may write caches outside the repo, and Ruby LSP by flag writes `.ruby-lsp/`), not destructive, idempotent, and not open-world.
  - The description says what the tool does and returns, in plain words. It states the default limit 20 and the allowed range 1 to 50. It says each call starts the language server, which maps the repo first, and it gives the measured Miela time. It says a client timeout means raising the client's tool timeout (`MCP_TOOL_TIMEOUT` in Claude Code). It names the default's limits: no Rails-generated methods such as associations and attribute methods, no Rails callbacks named by symbol, no `send`, no dynamic methods, no routes, and no files under `spec/` or `test/`, unless the repo has a `.solargraph.yml`. It says a server named with `--lsp-command` can see less, as the README lists, and that when several definitions match, references are asked at the first. When `serve --lsp-command` names Ruby LSP, the description adds one sentence: the configured server boots a Rails app and connects to its database.
  - `serve --lsp-command` passes the command to the symbol tool and to the status tool. When it names Ruby LSP, `serve` prints the notice to stderr once, at start.
  - Where the command would exit 2, the tool raises a tool error with the core message. Where it would exit 1, the tool returns the full result marked as an error. Otherwise it returns the result.
- **Patterns to follow.** EP-05's tool registration and explicit-result helper. F-17's exact tool as the nearest sibling.
- **Test scenarios** (`tests/test_symbol_command.py`, with the in-memory MCP client and the fake server in Solargraph style unless a scenario says otherwise):
  - Parity: the `symbol` tool and `codegrasp symbol --json` give the same result for `Invoice#total` with references.
  - Fresh start per call: two `symbol` calls in one session. The fake's log shows two `initialize` messages, each followed by `shutdown` and `exit`, and no fake process remains after each call.
  - Failure: with the fake in crash mode, the call returns the full result with `isError` true and the `failed` lens. It raises no tool error.
  - No server: with no `solargraph` on the PATH and no flag, the tool raises a tool error. With the SDK's "Error executing tool symbol: " prefix removed, its text equals the command's stderr message with "codegrasp: " removed.
  - `list_tools` shows `symbol` as not read-only, not destructive, idempotent, and not open-world, and its description states the default 20 and the range 1 to 50.
  - `serve --lsp-command ruby-lsp`, with the fake `ruby-lsp`: the symbol tool description holds the Ruby LSP sentence, and the server's stderr shows the notice once.
  - Status parity: the status tool of a server built with `--lsp-command "<fake> --stdio"` equals `codegrasp status --lsp-command "<fake> --stdio" --json`.
  - EP-07 "Done when", in one session: `search` answers a plain question over an index built through the fake OpenRouter transport, `exact` finds a known string (the test skips with a named reason when ripgrep is not installed), and `symbol` returns the definition line from the fake server.
- **Verification.** The session scenarios pass with no network. No language server process outlives a call.

### Docs and the hard rule change (F-18)

- **Goal.** Change the rule against writes in the target repo so it allows a named language server's own folder. Document the `symbol` command, the server choice, the trust boundary, the side effects, and the limits.
- **Requirements.** Hard rule 4. PRD constraint 3. EP-07 story: "Document that Rails-only facts stay with RubyMine." Code and docs agree in the same commit (PRD constraint 8).
- **Dependencies.** The other units, so the docs describe what shipped.
- **Files.** `AGENTS.md` (modify), `docs/PRD.md` (modify), `README.md` (modify).
- **Approach.**
  - AGENTS.md hard rule 4 names three allowed writes in the target repo: `.codegrasp/`; a config file, only when the task asked for one; and a language server's own folder, only when the person named that server with `--lsp-command`. Ruby LSP creates `.ruby-lsp/`, which ignores itself in git. The default server, Solargraph, creates nothing in the repo.
  - docs/PRD.md constraint 3 says the same, and the PRD changelog gains a line for the change.
  - The README gains its "Symbol lookup" section, in the place the INDEX README order gives, with these parts:
    - the command and the MCP tool, with the default limit and range;
    - the server choice: Solargraph by default, and `--lsp-command` on `symbol`, `status`, and `serve` to name another server;
    - what Solargraph runs from the repo: it evaluates the `Gemfile` and the gemspecs, and it loads plugins named in `.solargraph.yml`, so point symbol lookup only at a repo you trust; it boots no app, touches no database, and creates nothing in the repo;
    - Ruby LSP as the opt-in (`--lsp-command ruby-lsp`) and what it does in the repo: it creates `.ruby-lsp/`, runs `bundle install`, and for a Rails app its `ruby-lsp-rails` add-on boots the app with `rails runner` in development mode and connects to its database, with no setting to turn that off (Shopify/ruby-lsp-rails issue 382). Its first start can take minutes;
    - the install hint: the server must be installed for the repo's Ruby version. Miela pins Ruby 3.4.8, which has neither server, so run `gem install solargraph` under that Ruby, then `rbenv rehash`;
    - how to add `--lsp-command` to an existing agent entry: remove the entry and add it again with the flag (`claude mcp remove codegrasp`, then the EP-05 add line with `serve --lsp-command ...`; Grok's `mcp add` updates an entry in place);
    - that each call starts the server, the measured Miela start time, and raising the client's tool timeout when a call times out;
    - what the default lens cannot see: files under `spec/`, `test/`, `vendor/`, and `.bundle/`, `.rake` files, and ERB views (a repo `.solargraph.yml` changes the first four), plus Rails-generated methods such as associations and attribute methods, Rails callbacks named by symbol, `send`, dynamic methods, and routes. RubyMine remains the deeper tool, and exact search finds text uses;
    - what it also cannot see when Ruby LSP is named: private methods, gem code, and a method's owner, and method references match by name only, in `.rb` files only.
- **Patterns to follow.** The plain style of the existing docs. No em-dashes.
- **Test scenarios.** Test expectation: none, because this unit changes docs only. The review gate reads them.
- **Verification.** AGENTS.md, docs/PRD.md, and the README agree with the code on where writes happen and on what the default server runs. The README lists every limit in the Risks table.

---

## Verification Contract

| Gate | Command or check | When |
|---|---|---|
| Default suite | `uv run pytest`, with no `OPENROUTER_API_KEY` and no network | Every commit, and on the pull request head |
| Live Solargraph (opt-in) | `CODEGRASP_LIVE_LSP=1 uv run pytest tests/test_lsp.py`, with `solargraph` on the PATH | Once before the pull request. The pull request notes the result, including whether the private method was found and the spec caller was left out |
| Live Ruby LSP (optional) | The same command, with `ruby-lsp` also on the PATH | When `ruby-lsp` is installed. The pull request notes the result or the skip |
| Miela check and start time (manual) | Install `solargraph` for Miela's Ruby 3.4.8 (`gem install solargraph` under that Ruby, then `rbenv rehash`). Confirm Miela's `Gemfile` has no `plugin` lines. Save `git status --porcelain --ignored` in Miela. Run `codegrasp symbol` with a class name you know from Miela against the Miela checkout, and time it. Run `git status --porcelain --ignored` again | After the command unit and before the MCP unit. Expect the definition line and the same `git status --porcelain --ignored` output before and after. Record the start time in the pull request. If it is over 10 seconds, or over the MCP client's tool timeout, file a GitHub issue for keeping one server alive and name it in the pull request |
| Review gate | `/ce-code-review`, then `/ie-review`, then `/cubic-loop` in local mode, per AGENTS.md | On the exact commit that becomes the pull request head |

---

## Definition of Done

- The default suite passes with no network and no API key, and it starts no real language server.
- Every row of the Acceptance Examples table has a passing test.
- `codegrasp symbol` and the MCP `symbol` tool return the same result. One MCP session answers a meaning question, an exact string, and a definition.
- Solargraph is the default. Ruby LSP runs only when the person names it, and its notice prints on every start.
- The command and the MCP tool start and stop a server on every call. The pull request records the measured Miela start time, and names a GitHub issue for reuse if the trigger is met.
- CodeGrasp itself writes nothing in the target repo outside `.codegrasp/`, and the default server creates nothing there. AGENTS.md hard rule 4, docs/PRD.md constraint 3, and the README say what a named server, such as Ruby LSP, may write, and what Solargraph runs from the repo.
- No new runtime dependency.
- The code follows the INDEX on the commands, the MCP tools, the result shape, the status shape, the text output rule, and the exit codes.
- The pull request notes the live test results.
- No code from abandoned attempts remains in the diff.

| Unit | Done when |
|---|---|
| Language server client | A crash, a hang, a missing program, a chatty server, a large stderr, and progress in either order or not at all each end in the right outcome, and no process is left behind. |
| Name lookup and the symbol result | Every name form matches exact symbols only. Outside and ignored locations are left out and counted. Hits are sorted, cut, and carry every field. |
| The symbol command, server choice, and status | Solargraph is chosen by default, Ruby LSP only by name, every "cannot run" message tells the reader what to do, `status` starts nothing, and the Miela start time is recorded. |
| The symbol tool on the MCP server | Each call starts and stops its own server, errors map to tool errors and error results as the INDEX says, and the annotations and description are tested. |
| Docs and the hard rule change | The three docs agree with the code on writes, trust, and limits. |
