# Cross-model review of the six Phase 1 plans

Reviewer: Claude (Fable 5.1), a different model from the plan author. Date: 2026-09-28.
Scope: docs/plans/INDEX-phase-1.md and the six plans under docs/plans/. No file in the repo was changed. All empirical checks ran in the scratch folder `scratchpad/xreview` (a `uv` venv with `mcp==2.2.0`, `tree-sitter 0.26.0`, `tree-sitter-ruby 0.23.1`; a throwaway git repo; ripgrep 15.1.0; Python 3.12.13 with SQLite 3.53.2; the Solargraph 0.60.0 gem source already on this machine). No call went to OpenRouter, Augment, or auggie.

Each finding is marked VERIFIED (I ran it or read the source) or REASONED (from reading the plans).

---

## 1. Verdict per plan

| Plan | Verdict | Blocking items (fix before implementation starts) |
|---|---|---|
| EP-03 The local index | **Revise first** | Finding 1 (the Ruby chunk rules have no row for `class << self` and no rule for a `def` inside a block; the plan's own invariant test fails on its own fixture). Finding 6 (`INSERT OR REPLACE` on `files` cascades and deletes the chunks just written). Finding 12 (the fixture helper must take a folder name, because F-18 needs it on a second fixture). |
| EP-04 Search | **Ready**, with two edits | Finding 5 (state when a file that spans two embedding requests commits). Finding 15 (define "word" for the FTS query as a run of letters and digits). Neither changes the design. |
| EP-05 The agent connection | **Revise first** | Finding 2 (the SDK prefixes every tool error with `Error executing tool <name>: `, so every "same message" test in EP-05, F-17, and F-18 fails as written). Finding 3 (the text block is indented unless the tool returns an explicit `CallToolResult`; structured content needs a `-> dict[str, Any]` return annotation, which no plan says). Finding 7 (a buffered `print` still reaches the wire at shutdown). |
| F-17 Exact search | **Ready** | Only wording and fixture notes (findings 17, 18, 24). It inherits finding 2. |
| F-18 Symbol lookup | **Revise first** | Finding 4 (Solargraph does run code from the target repo: it evaluates the Gemfile and gemspecs in a child Ruby and `require`s plugins named in the repo's `.solargraph.yml`; the "no side effect in the target repo" and "no tool argument can name a program" statements need to change, and so does INDEX decision 2). Finding 13 (the default Solargraph config maps only `**/*.rb`, `Gemfile`, `Rakefile`, `*.gemspec` and excludes `spec/`, `test/`, `vendor/`, `.bundle/`; the README limits list must say so). |
| F-21 The Augment comparison | **Ready**, with two edits | Finding 8 (the token rule counts the text block only; CodeGrasp also returns structured content, so record both). Finding 9 (committing the question set before any code exists lets the EP-03 and EP-04 implementers read it; the only guard is a sentence). |

The INDEX itself needs three edits: decision 2 and the Solargraph fact row (finding 4), the "same message" sentence under Exit codes and errors (finding 2), and the shared fixture-helper sentence under Tests (finding 12).

---

## 2. Findings, ranked

No finding is P0. Nothing in the six plans would leak a secret, write into a target repo's source, or produce a wrong F-21 verdict without being noticed. The P1 items are design statements that are false or incomplete and would cost a rework mid-implementation.

### P1

**1. EP-03, "High-Level Technical Design > Ruby chunk rules" and "Ruby chunks (F-7) > Test scenarios". Two constructs in the plan's own fixture have no rule.** VERIFIED.
- `class << self` parses as a `singleton_class` node with its own `body_statement` (tree-sitter-ruby 0.23.1, checked on the sample in `ts_check.py`). The rules table lists `method`, `singleton_method`, `class`, `module`, `call` with a block, and "other statements". `singleton_class` is none of these. If it falls under "other statements", the whole `class << self ... end` block becomes one `code` chunk and `Billing::Invoice.build_from` is not its own chunk, which contradicts the expected chunk list. If the implementer descends into it, the `class << self` line and its `end` land in no chunk, and the invariant test ("every non-blank line other than lone `end` lines, visibility keyword lines, and the `module Billing` line lies in exactly one chunk") fails on the `class << self` line.
- A `def` inside a block parses as `call > do_block > body_statement > method` (the `included do ... def helper ... end end` sample). Rule "a multi-line statement with a block is its own `code` chunk" and rule "`method` nodes become method chunks wherever they sit in a body" both claim the `def helper` lines. One line in two chunks breaks the invariant. Rails concerns (`included do`, `class_methods do`) and RSpec files make this common in Miela.
- Fix: add a `singleton_class` row (methods inside become `Owner.name`; the opening line and its `end` fall outside every chunk, and the invariant test lists them). Decide the block rule in one sentence, for example: "a `method` node whose parent chain up to the nearest class, module, or singleton body holds no block is a method chunk; a `method` inside a block stays inside that block's `code` chunk, and the oversize descent applies the same rule to the block's children". Add `app/models/concern_like.rb` to the fixture with an `included do` block and assert the chunk list.

**2. EP-05, "Key Technical Decisions > Exit-2 errors become ToolError", and the error-path test scenarios in "The index and search tools match the commands"; F-17 "The exact MCP tool > Bad arguments"; F-18 "Acceptance Examples" ("tool error, same message"); INDEX "Exit codes and errors" ("An MCP tool raises a tool error, with the same message").** VERIFIED with `mcp` 2.2.0 (`live_mcp.py`). `raise ToolError("--limit must be between 1 and 50")` reaches the client as `is_error=True` with the text `Error executing tool search: --limit must be between 1 and 50`. The SDK adds the prefix in `mcp/server/mcpserver/server.py` (`_handle_call_tool`). The CLI prints `codegrasp: <message>` (EP-03, "The package, the command skeleton, and CI"). So "returns a tool error whose text equals the stderr message of `codegrasp search`" is false on both ends. Also, `Client.call_tool` does not raise on a tool error; it returns a result with `is_error=True`, so the tests must read `result.is_error` and `result.content[0].text`.
- Fix: define the contract once in the INDEX: "the tool error text contains the command's message verbatim; the SDK adds `Error executing tool <name>: ` and the CLI adds `codegrasp: `". Have the parity tests compare the core error's message against both surfaces after stripping those two prefixes. F-17 and F-18 inherit the rule.

**3. EP-05, "Key Technical Decisions > The text block is compact JSON" and "The index and search tools match the commands > Approach" (the "if the SDK indents it" contingency).** VERIFIED. A tool that returns a dict gets its text block from `pydantic_core.to_json(result, fallback=str, indent=2)` (`mcp/server/mcpserver/utilities/func_metadata.py`, line 653). The text is indented. The contingency works: returning `mcp_types.CallToolResult(content=[TextContent(type="text", text=<compact json>)], structured_content=data)` passes through unchanged (`convert_result`, line 204) and the tool keeps its published `outputSchema`. Two facts no plan states: (a) structured content exists only when the function has a return annotation the SDK can turn into a schema; a tool with no annotation produced text only and `structured_content=None` in my run; (b) `ToolAnnotations`, `CallToolResult`, and `TextContent` live in the separate `mcp_types` package (`mcp_types/_types.py`), which `mcp` 2.2.0 depends on.
- Fix: make the explicit `CallToolResult` return the design (one helper in `server.py` used by every tool), annotate every tool `-> dict[str, Any]`, and add a test that each tool's `structured_content` is not None. F-21's harness reads `hits[].path` from structured content, so without the annotation the harness would see nothing.
- **Later: do not follow this fix.** A `dict` annotation makes every tool call fail SDK validation (verified on `mcp` 2.2.0 by the re-check). The EP-05 plan annotates each tool `-> CallToolResult` and publishes no output schema; see "One helper builds every result" there.

**4. F-18, "Summary", "Key Technical Decisions > Server choice follows one order" ("Solargraph writes nothing in the repo and boots nothing, so the default has no side effect in the target repo"), "Key Technical Decisions > Only a person sets the server command" ("an agent can never make CodeGrasp run a program"), "System-Wide Impact", "Docs and the hard rule change"; INDEX "Decisions made > 2" and the Solargraph fact row.** VERIFIED by reading `solargraph-0.60.0/lib`:
- `Workspace#initialize` calls `require_plugins`, which does `require plugin` for each entry under `plugins:` in the repo's `.solargraph.yml` (`workspace.rb`, lines 38 and 225 to 231). `Host#prepare` builds the Workspace while handling `initialize`. So a file in the target repo can make the default server load arbitrary Ruby before the first question.
- `DocMap#gemspecs_required_from_external_bundle` and `Workspace::Gemspecs#query_external_bundle` run `ruby -e "require 'bundler'; require 'json'; Dir.chdir('<repo>') { ... Bundler.definition ... }"` through `Open3.capture3` (`doc_map.rb` lines 404 to 420, `gemspecs.rb` lines 203 to 216). `Bundler.definition` evaluates the repo's `Gemfile`, which is Ruby. This is the path taken when Solargraph runs outside the repo's own bundle, which is exactly how CodeGrasp starts it (`solargraph stdio` from the PATH, no `bundle exec`).
- `Workspace::RequirePaths#require_path_from_gemspec_file` runs `ruby -e "... eval(File.read('<gemspec>'), TOPLEVEL_BINDING ...)"` for each `*.gemspec` in the workspace (`require_paths.rb` lines 68 to 80). The source comment says it "violates the goal of not running workspace code".
- `Library` and `Yardoc` run `solargraph cache <gem> <version>` and `yard` as subprocesses (`library.rb` line 614, `yardoc.rb` line 37). Those write under the cache dir (`SOLARGRAPH_CACHE`, or `$XDG_CACHE_HOME/solargraph`, or `~/.cache/solargraph`; `pin_cache.rb` lines 17 to 19) and inside gem dirs, not in the repo.
- What stays true: Solargraph does not boot the Rails app, does not touch its database, and creates no folder in the repo. What is false: "no side effect" and "boots nothing" in the sense of running nothing from the repo. The `--lsp-command` trust boundary is one boundary; the repo's `Gemfile`, gemspecs, and `.solargraph.yml` are another, and the plan does not name it.
- Fix: reword INDEX decision 2, the F-18 Summary, Key Technical Decisions, System-Wide Impact, and the README section to: "Solargraph writes nothing in the repo and does not boot the app. It does evaluate the repo's `Gemfile` and any `*.gemspec` in a child Ruby process, and it loads any plugin named in the repo's `.solargraph.yml`. Point the symbol lens only at a repo you trust." Keep the key out of the child environment (already planned; those subprocesses inherit it otherwise). In the manual Miela check, also confirm the Gemfile has no `plugin` lines (Bundler plugins install under `.bundle/plugin` when a Gemfile names them; REASONED).

### P2

**5. EP-04, "Key Technical Decisions > Files commit whole" and "Index with embeddings (F-9) > Approach".** REASONED. Requests group about 64 chunks or 100,000 characters across files, then "commit each file of the group". A file with more chunks than one group holds (`db/schema.rb` with the cap patched small, a long Markdown file, a large spec) spans two requests. Committing it after the first group moves its hash forward before all its vectors exist, which breaks the plan's own rule ("a file's hash only moves forward when its vectors exist") and the resume story. Fix: one sentence, "a file commits only after the request that carries its last chunk; if that request fails, the file keeps its old rows", plus a test: a fixture file larger than one group, the second request fails, the file is absent, the rerun embeds it.

**6. EP-03, "The SQLite store (F-8) > Approach" ("Replace one file: in one transaction, delete its chunks, insert the new chunks, and upsert its `files` row").** VERIFIED in `sqlite_checks.py`. With `PRAGMA foreign_keys=ON` and `chunks.path REFERENCES files(path) ON DELETE CASCADE`, `INSERT OR REPLACE INTO files` deletes the old `files` row first, and the cascade deletes the chunks just inserted (the chunk count dropped to 0 in my run). Fix: name the statement, `INSERT INTO files ... ON CONFLICT(path) DO UPDATE SET ...`, and fix the order: upsert the `files` row, delete the old chunks, insert the new ones. The existing test "replacing one file's chunks twice leaves only the second set" catches this only if it also asserts the count is not zero; say so.

**7. EP-05, "Key Technical Decisions > The SDK guards stdout" ("a stray print or a child process cannot corrupt the protocol ... There is no custom guard").** VERIFIED in `live_stdio.py` and `live_stdio2.py`. While serving, the SDK duplicates fd 1 to a private descriptor for the wire and points fd 1 at stderr (`mcp/server/stdio.py`, `_claim_fd`). `os.write(1, ...)` and child processes are diverted, as the plan says (`os.fstat(1).st_ino == os.fstat(2).st_ino` was true inside a tool). But Python's `sys.stdout` is block-buffered on a pipe. A stray `print("...")` stays in that buffer, and the interpreter flushes it after the SDK restores fd 1 at shutdown. The client then logged `Failed to parse JSONRPC message from server ... input_value='BUFFERED PRINT'`. A `print(..., flush=True)` went to stderr as expected. Fix: in `serve`, call `sys.stdout.reconfigure(line_buffering=True)` before `server.run()`; `sys.stdout` stays backed by fd 1, so the SDK's claim still works, and every newline-terminated print flushes while the diversion is in place. Add a tool that prints to the child-process smoke test.

**8. F-21, "Key Technical Decisions > Count what an agent reads" and "Assumptions".** REASONED. CodeGrasp's tool result carries the compact text block and the same data again as `structuredContent`. The harness counts the text only. If the agent client shows the model both (or the structured block), CodeGrasp's real token cost is up to twice the counted number, and the token rule is scored on the wrong basis. I could not check what Claude Code shows. Fix: record `text_chars` and `structured_chars` per CodeGrasp call, apply the rule to the text (the plan's choice) but print both in the record and name the assumption; or have EP-05 pass `structured_output=False` for `search` and let the harness parse the compact text.

**9. INDEX "Worklist" (F-21 question set first) and F-21 "Draft the question set".** REASONED. The PRD asks for the answer key to be written before either tool runs, not before any code exists. The worklist merges the set into `main` before EP-03 starts, so the agents that implement EP-03 and EP-04 (chunk caps, header words, the fake embedder's synonym map, the knobs) can read the thirty questions and expected files. The only guard is "Nobody tunes the knobs on the F-21 questions". Fix: approve the set in a pull request that David merges after EP-04 merges (or keep it on a branch until then), and make the record name the EP-04 merge commit and the set's merge commit so a reader can see the order.

**10. EP-03, "Walk and ignore (F-6) > Approach" (the deny list).** REASONED. Common secret carriers not in the list: `config/database.yml` (passwords in many Rails apps), `config/secrets.yml` (Rails 4 and 5), `.htpasswd`, `*.jks`, `*.keystore`, `*.tfvars`, `service-account*.json` and `*credentials*.json`, `.aws/`, `.docker/`. Whether `config/database.yml` should be denied is David's call (it also answers "which adapter" questions); the rest are safe to add. Fix: add them, or list the omission in the README's "What CodeGrasp never reads" so it is a decision and not a gap.

**11. EP-03 "The package, the command skeleton, and CI" and INDEX "Tests" (the network guard), plus every plan that reuses it.** VERIFIED in `guard_check.py`. A guard that patches `socket.socket.connect` blocks `urllib` (good) and does not break anyio or asyncio event loops, `anyio.to_thread`, memory streams, or subprocess pipes, so EP-05's in-memory and stdio tests run under it. But DNS still resolves: the blocked connect reported `('104.18.3.115', 443)`, which means `getaddrinfo` reached the network first. Fix: also patch `socket.getaddrinfo` (or patch `socket.create_connection`), and say in the plan that the guard covers name lookup.

**12. EP-03 "Interfaces Later Plans Use > Tests" and INDEX "Tests"; F-17 "Assumptions"; F-18 "Name lookup and the symbol result > Files".** REASONED. EP-03 describes one helper that copies `tests/fixtures/sample_repo/`. F-18 needs the same helper on `tests/fixtures/symbol_repo/`, with the run-time secret files written there too. F-17 describes the helper as copying `tests/fixtures/`. Fix: the helper takes the fixture folder name (default `sample_repo`) and always writes the run-time files; the INDEX sentence says so.

**13. F-18 "Docs and the hard rule change" (what the default lens cannot see) and "Risks & Dependencies".** VERIFIED in `workspace/config.rb` (`default_config`): Solargraph maps `Rakefile`, `Gemfile`, `*.gemspec`, and `./**/*.rb`, and excludes `spec/**/*`, `test/**/*`, `vendor/**/*`, `.bundle/**/*`. It does not read `.gitignore`, so `tmp/**/*.rb` or `node_modules/**/*.rb` are mapped when present, and `max_files` (5,000) counts them. Consequences the plan attributes to Ruby LSP alone also hold for the default: no `.rake` files, no ERB, and, for Solargraph, no definitions or references in `spec/` or `test/`. Fix: add these to the README limits list and to the tool description, and note that a repo `.solargraph.yml` changes them.

**14. F-18 "Key Technical Decisions > Locations outside the repo, or in ignored paths" and EP-03 "Interfaces Later Plans Use > Walk".** REASONED. F-18 needs "is this path ignored". EP-03 exposes the deny matcher and the listing, not a membership check. A location in a gitignored `.rb` file outside the deny list (a scratch folder the developer ignores) passes the deny matcher. Fix: define "ignored" for F-18 as "denied, or not in the walk listing", and have EP-03 expose the listed paths as a set (F-18 computes it for its fingerprint anyway).

### P3

**15. EP-04 "Key Technical Decisions > Keyword queries cannot break".** VERIFIED in `sqlite_checks.py`. The plan's test string `"foo" AND (bar OR baz*) NEAR/2 -qux: ^` sent raw is an FTS5 syntax error (`near "NEAR"`). Quoting each run of letters and digits (`"foo" OR "AND" OR "bar" ...`) parses and matches. Whitespace splitting would quote `"foo"` as `""foo""`, which parsed in my run but with unclear meaning. Fix: say "words are runs of letters and digits". Also VERIFIED: `porter unicode61` splits `compute_total` into `comput` and `total` (underscore is a separator) but keeps `InvoiceTotal` as the single token `invoicetot`, so the split-words header line is needed exactly as planned; porter stems both the index and the query.

**16. EP-04 "Open Questions > 2" (read-only open and WAL) is settled.** VERIFIED. A `mode=ro` connection to a WAL index with no `-wal` and `-shm` present opens, reads `PRAGMA user_version` and the tables, and refuses a write ("attempt to write a readonly database"). SQLite creates `index.sqlite-wal` and `index.sqlite-shm` next to the file even from that read-only connection and leaves them after close; the main file's bytes are unchanged. So the "hash and size unchanged" test holds, and `.codegrasp/` may gain two files after a `status` or a `search`. Write that down so no test asserts an unchanged directory listing.

**17. F-17 "The exact command and the status line > README" ("what it never searches ... binary files").** VERIFIED. During directory traversal ripgrep skips a file whose first buffer holds a NUL (a match after a leading NUL was not printed), but a file given explicitly is searched in full, and a late NUL still lets earlier matches print. Say "files ripgrep detects as binary" and keep the deny list as the secrecy guard, not binary detection.

**18. F-17 "Assumptions" and the parity test.** EP-03's fixture has no oversized file (EP-03 patches the size limit instead). The allowed differences in the parity test are the binary file, the Latin-1 file, `Gemfile.lock`, and tracked-but-gitignored files. VERIFIED that `rg --files` lists the binary and Latin-1 files and skips a tracked file that `.gitignore` matches, while `git ls-files --cached` lists it.

**19. EP-03 "Key Technical Decisions > List files with git".** VERIFIED. `--exclude-standard` honors the machine's global excludes file. David's `~/.gitignore_global` hides `node_modules/`, `.idea`, and `.DS_Store` (not `.env`), and ripgrep honors the same file, so F-17 parity holds. The set of untracked files that reach the index differs per machine. Only untracked files are affected, and F-21's fresh clone has none. Fix: document it, or run `git -c core.excludesFile=/dev/null ls-files ...` and `rg --no-ignore-global` together for a deterministic list.

**20. EP-03 "Output Structure" and EP-05 "Assumptions" (`__main__.py`).** EP-05's child test runs `python -m codegrasp serve`; EP-03 does not create `src/codegrasp/__main__.py`. Two lines; add them in EP-03.

**21. EP-04 "Output Structure" lists `tests/test_status.py` as "changed".** EP-03 never creates it (its status tests live in `tests/test_index.py`). Mark it new, or extend `test_index.py`.

**22. EP-04 "High-Level Technical Design" ER diagram.** It redraws EP-03's `files` table as `{path, hash}`; EP-03 defines `{path, sha256, size, skip_reason}`. Do not redefine a table another plan owns.

**23. EP-04 "Embedding client (F-9) > Approach" (`Retry-After`).** REASONED. The header may be an HTTP-date, not seconds. Parse an integer; otherwise fall back to the backoff; cap at 30 seconds as planned.

**24. EP-04 F-9 "Chat completions are never used to embed".** The tests check the body and the model id; none asserts the URL. Add one assertion that the fake transport saw `https://openrouter.ai/api/v1/embeddings`.

**25. EP-04 "Status: model, vectors, and key".** A stored model id or input mode that differs from the code should make `state` `outdated` with the reason "model mismatch; run `codegrasp index --rebuild`". The unit lists the new fields but not this state.

**26. EP-04 exit-1 error and EP-05 "An unfinished `index` run is a `ToolError` too".** EP-05 needs the exit-1 error to carry "files done, files left" for its message; EP-04 says only that committed files stay. Put the counts on the error type in EP-04.

**27. EP-05 "`mcp` is the one new dependency".** VERIFIED from `mcp-2.2.0.dist-info/METADATA`: it requires `mcp-types`, `httpx2`, `starlette`, `uvicorn`, `sse-starlette`, `pyjwt[crypto]`, `opentelemetry-api`, `jsonschema`, `python-multipart`, `pydantic`, `anyio`. True at the top level, heavy underneath. Say so in the pull request, as AGENTS.md asks.

**28. F-18 "Name lookup and the symbol result > Approach" (result shape).** The INDEX says every hit carries `lenses`; the F-18 return shape shows the lens list but not `"lenses": ["symbol"]` on each hit. Add it.

**29. F-18 "Key Technical Decisions > References are asked at the name" (UTF-16 columns).** VERIFIED in `language_server/message/initialize.rb` lines 28 to 30: Solargraph advertises `utf-32` only if the client offers it and carries a FIXME that its positions may differ from UTF-16. For ASCII identifiers the two agree. Note it; do not offer `utf-32`.

**30. F-18 "Key Technical Decisions > Wait for indexing to end before asking".** VERIFIED in `host.rb` and `progress.rb`: the `initialize` handler calls `prepare` (which starts the mapping thread) before it sends the `initialize` result, and the thread sends `window/workDoneProgress/create` and the `$/progress` `begin` at once without waiting for the client's reply. So both can arrive before the `initialize` result. The plan's "a token opened before `initialized`" handling is required, not optional; keep the "Early progress" test. Also VERIFIED: `workspace/symbol` uses `Pin::Search`, which matches by substring or Jaro-Winkler similarity above 0.7 with no result cap, so CodeGrasp's exact filter is necessary, and a bare short name can return a long list. `document_symbols` applies no visibility filter (`source_map.rb` lines 93 to 97), which confirms the private-method claim from the source. `references_from` reads workspace files without `didOpen` (`library.rb` lines 248 to 262 and 558 to 562), which confirms that claim.

**31. EP-03 "High-Level Technical Design > Markdown chunk rules".** Setext headings (`Title` underlined with `===` or `---`) are not headings under the ATX-only rule. Say so, or handle them; older READMEs use them.

**32. F-21 "Key Technical Decisions > A binary verdict".** REASONED. With thirty questions, "CodeGrasp count at least Augment count" flips on one question, and the plan applies no margin. The PRD sets that rule, so keep it, but say what happens on equal counts (pass) and keep the per-question table in the record so David can judge a one-question difference.

**33. F-17 "The ripgrep lens > Approach".** ripgrep inherits the whole environment, including `OPENROUTER_API_KEY`. Strip it as F-18 does for the language server; the INDEX rule ("a language server never receives it") should read "no child process receives it".

**34. EP-03 "High-Level Technical Design" flow order.** `.codegrasp/` is created before the lock and before the schema check. EP-04 then requires "no `.codegrasp/` without a key" and moves the key check ahead. Put every "can this run start" check before the mkdir in EP-03, so EP-04 only inserts one more check.

**35. F-18 "Key Technical Decisions > Only a person sets the server command" ("its first word must be on the PATH").** `shutil.which` also accepts a path with a slash. Say "on the PATH, or a path to a program".

**36. EP-03 "Ruby chunks (F-7) > Approach" ("Only a parser exception falls back to line windows").** VERIFIED: tree-sitter did not raise on garbage bytes and on an unclosed `def`; it returned an `ERROR` root with `method` children that the rules can walk. The exception path is rare; the "non-empty file yields no chunk" fallback in Risks is the one that matters. Keep both, but the test that patches the parser to raise is the only way to reach the first.

---

## 3. Requirement coverage

Legend: OK = a named unit and a named test prove it. WEAK = covered, but the proof is thin or the wording needs a fix named in section 2. MISSING = no unit or test.

### EP-03 The local index

| Requirement | Plan / unit | Test that proves it | Status |
|---|---|---|---|
| Story: walk the repo with the ignore list, including `.env` and `.codegrasp/` | EP-03, Walk and ignore | `test_walk.py`: `.env`, `.envrc`, `config/master.key` denied with a read spy; `.codegrasp/` never listed | OK |
| Story: split Markdown on headings and keep the heading path | EP-03, Markdown and plain-text chunks | `test_chunk.py`: four chunks, `Guide > Setup > Install`, fences, preamble | OK (setext headings not handled, finding 31) |
| Story: split code on the syntax tree, with path and symbol name in the chunk | EP-03, Ruby chunks | `test_chunk_ruby.py`: one chunk per method with qualified names; situated text builder test in `test_chunk.py` | WEAK until finding 1 is fixed (rules table incomplete; invariant test fails on the fixture) |
| Story: store chunks and file hashes in SQLite under `.codegrasp/` | EP-03, The SQLite store | `test_store.py`: first open creates only `.codegrasp/index.sqlite` and `.gitignore` | OK (finding 6 on the upsert statement) |
| Story: a second run rewrites only files whose hash changed | EP-03, The index and status commands | `test_index.py`: second run 0 changed, ids unchanged; one-line edit reports 1 changed | OK |
| Done when: one chunk per method and per Markdown section; a one-line edit does not rebuild the other files | EP-03, The index and status commands | `test_index.py`, the two named tests | OK |
| Package, test run, CI (first EP-01 story moved here) | EP-03, The package, the command skeleton, and CI | `test_cli.py` smoke tests; CI workflow | OK |

### EP-04 Search

| Requirement | Plan / unit | Test that proves it | Status |
|---|---|---|---|
| Story: embed chunks through OpenRouter; tests stub the HTTP call | EP-04, Embedding client | `test_embed.py`: batching, order, retries, redaction; guard test proves one patched seam | OK |
| Story: record the model name and refuse to mix two models in one file | EP-04, Schema 2 | `test_store.py`: model id and input mode mismatch raise and name `--rebuild` | OK |
| Story: missing key exits 2 and leaves no half-written index | EP-04, Index with embeddings | `test_index_embed.py`: no key, no `.codegrasp/`, stderr names the variable; `--rebuild` with no key leaves the old index byte-for-byte | OK |
| Story: keyword search over the same SQLite file | EP-04, Hybrid search | `test_search.py`: keyword lens answers with no key; operator string is safe | OK (finding 15 on the word rule) |
| Story: merge keyword hits and vector hits; return path, lines, snippet | EP-04, Hybrid search | `test_search.py`: fusion unit test; keyword-only and vector-only hits | OK |
| Story: run the same questions against Augment and CodeGrasp (F-21) | F-21 plan | F-21 harness tests and the run | OK (see F-21 rows) |
| Done when: a stubbed test returns a known fixture line for a plain question; a missing key does not create the index | EP-04, Hybrid search and Index with embeddings | `test_search.py` first hit; `test_index_embed.py` no key | OK |

### EP-05 The agent connection

| Requirement | Plan / unit | Test that proves it | Status |
|---|---|---|---|
| Story: serve index, search, and status over stdio MCP | EP-05, both server units | `test_server.py`: in-memory client; child process over real stdio; stdin EOF exits 0 (VERIFIED the SDK exits 0 with empty stdout) | OK |
| Story: document the install line for Claude and for Grok | EP-05, Install lines | Manual check recorded in the README; no suite test | OK (docs) |
| Done when: a test client calls search and gets the same hits as the command | EP-05, The index and search tools match the commands | `test_server.py` parity through the fake transport | OK (finding 3: annotate returns and return compact text explicitly) |

### EP-07 Exact text and symbols

| Requirement | Plan / unit | Test that proves it | Status |
|---|---|---|---|
| Story: exact search over a fixture repo, returning file and line | F-17, The ripgrep lens | `test_exact.py`: `lib/rates.rb` line 2 | OK |
| Story: a missing ripgrep is a skip, not a crash and not an empty success | F-17, The exact command and the status line | `test_exact.py`: lookup patched, exit 2, stderr names ripgrep; status `unavailable` | OK |
| Story: ask a language server for a definition and for references | F-18, Name lookup and the symbol result | `test_lsp.py`: `Invoice` definition; references for `Invoice#total` with outside and ignored locations dropped | OK |
| Story: with no language server, skip and say so; document that Rails-only facts stay with RubyMine | F-18, The symbol command; Docs and the hard rule change | `test_symbol_command.py`: no `Gemfile`, no `solargraph`, exit 127 shim; README limits (docs) | OK (finding 13 on the limits list) |
| Done when: one MCP session answers a meaning question, an exact string, and a definition | F-18, The symbol tool on the MCP server | `test_symbol_command.py` one-session scenario | OK (in CI ripgrep is installed, so `exact` answers rather than skips) |

### Feature acceptance lines

| Acceptance line | Plan / unit | Test | Status |
|---|---|---|---|
| F-6: ignored paths are listed in the docs and covered by a test | EP-03, Walk and ignore | `test_walk.py` README-contains-every-pattern test | OK |
| F-6: a secret file is not read into the index or the report | EP-03, Walk and ignore; The index and status commands | read spy; sentinel absent from every byte under `.codegrasp/` including the WAL and from `--json` | OK (finding 10 on list gaps) |
| F-7: a Ruby method and a Markdown section each become their own chunk | EP-03, Ruby chunks; Markdown chunks | `test_chunk_ruby.py`, `test_chunk.py` | OK (finding 1) |
| F-7: a huge Markdown file is not one vector | EP-03, Markdown chunks | cap patched to 5 lines gives three chunks | OK |
| F-8: the file is created only under `.codegrasp/` | EP-03, The SQLite store | `test_store.py` nothing outside `.codegrasp/`; `git status --porcelain` clean | OK |
| F-8: a second run re-embeds only files whose hash changed | EP-04, Index with embeddings | second run sends only the edited file's texts | OK |
| F-9: no key, exit 2, no partial index | EP-04, Index with embeddings | see EP-04 rows | OK |
| F-9: the key is read from the environment and never printed | EP-04, Embedding client; Status | sentinel tests on every failure path; `key_present` only | OK |
| F-9: chat completions are not used to embed | EP-04, Embedding client | body and model assertions; no URL assertion | WEAK (finding 24) |
| F-10: returns path, start line, end line, and a snippet | EP-04, Hybrid search | `--json` field test | OK |
| F-10: keyword-only and vector-only results can both appear | EP-04, Hybrid search | synonym-map test with depth 2 | OK |
| F-11: the tools match the command | EP-05, The index and search tools match the commands | parity tests | OK (finding 2 on error text) |
| F-11: status reports the model name and the time of the last index | EP-04, Status; EP-05, The serve command and the status tool | `test_status.py`; `test_server.py` status happy path | OK |
| F-17: a known string in a fixture returns the file and the line | F-17, The ripgrep lens | `lib/rates.rb` line 2 | OK |
| F-17: if ripgrep is missing, the tool reports that it did not run | F-17, all three units | exit 2 with the reason; tool error naming ripgrep; status `unavailable` | OK |
| F-18: a fixture with a language server returns the definition line | F-18, Name lookup; The symbol command | fake server `Invoice`; opt-in live Solargraph test | OK (the default suite proves it with a fake; the live test is opt-in, as the INDEX allows) |
| F-18: with no language server, the tool is skipped and the report says so | F-18, The symbol command; The symbol tool | exit 2 rows; tool error; status `unavailable` | OK |
| F-18: CodeGrasp does not claim Rails route or callback facts that only RubyMine can see | F-18, Docs; tool description | docs only | OK (docs; finding 13 adds missing limits) |
| F-21: the question list, the expected files, and the results are committed | F-21, part one and "Run on Miela" | loader tests on synthetic data; the committed files | OK (finding 9 on timing) |
| F-21: results cover hit or miss, query time after the index exists, and tokens returned | F-21, Score and verdict rules; Live runner | rule tests; results JSON fields | OK (finding 8 on the token basis) |
| F-21: the bar in the overview is the pass rule | F-21, Score and verdict rules | verdict tests | OK |

### Phase 1 exit line (docs/ROADMAP.md)

| Clause | Plan / unit | Test | Status |
|---|---|---|---|
| From MCP, a plain question returns a file and a line range | EP-05, The index and search tools match the commands | parity test | OK |
| You can search for an exact string (from MCP) | F-17, The exact MCP tool | parity and one-session tests | OK |
| With a language server installed, you can ask where a symbol is defined | F-18, The symbol tool on the MCP server | one-session test; opt-in live test | OK |
| A one-line edit does not re-embed the rest of the repo | EP-04, Index with embeddings | second run sends only that file | OK (finding 5 for files that span groups) |
| The Augment comparison has been run and written down | F-21, Run on Miela and commit the record | the record and results | OK |

### Hard rules 4 to 9 (AGENTS.md)

| Rule | Where it is enforced | Test | Status |
|---|---|---|---|
| 4. No writes into a target repo's source beyond `.codegrasp/` (and, after F-18, a named server's folder) | EP-03 store; F-17 (no `.codegrasp/` appears); F-18 (no `.ruby-lsp/` on the default path; Solargraph writes nothing) | `git status --porcelain`; folder checks | OK for CodeGrasp itself. Finding 4: the default server runs repo code, which is not a write but must be documented |
| 5. Secrets stay out | EP-03 sentinel tests; EP-04 redaction; F-18 env test; F-21 results hold no env values | named tests | OK (finding 33: ripgrep still inherits the key) |
| 6. One embedding model per index | EP-04 Schema 2 | mismatch tests on `index` and `search` | OK |
| 7. Do not drop Augment on a hunch | F-21 | the record; hard rule 7 links it | OK |
| 8. A skip is not a pass | EP-04 vector lens `skipped`/`failed`/`timeout`; F-17 status table; F-18 outcome table | one test per row in each plan | OK |
| 9. Least surprise; a search does not write; a failure is an exit code | EP-04 (hash and size unchanged after a search); F-18 (`status` starts nothing, proven by the fake's missing log file); exit code tables | named tests | OK (finding 16: `-wal`/`-shm` files may appear) |

Nothing is MISSING. The WEAK rows are finding 1 (EP-03 chunk rules) and finding 24 (the embeddings URL assertion).

---

## 4. Cross-plan contract mismatches

| Contract | Provider (plan, section) | Consumer (plan, section) | Mismatch | Fix |
|---|---|---|---|---|
| Tool error text | INDEX "Exit codes and errors": "a tool error, with the same message" | EP-05 error-path tests; F-17 "Bad arguments"; F-18 "Acceptance Examples" | The SDK prefixes `Error executing tool <name>: `; the CLI prefixes `codegrasp: `. Equality fails (VERIFIED). | Contract: the core message appears verbatim inside both. Tests strip both prefixes (finding 2). |
| Text block of a tool result | EP-05 "The text block is compact JSON" | F-21 "Count what an agent reads" | The SDK indents dict returns; compact text needs an explicit `CallToolResult` (VERIFIED). | Make the explicit result the design (finding 3). |
| Structured content of a tool result | EP-05 tools | F-21 "Assumptions" (`hits[].path` from structured content) | Structured content exists only with a return annotation (VERIFIED). No plan says so. | Annotate `-> dict[str, Any]`; test `structured_content is not None` (finding 3). |
| Fixture helper | EP-03 "Interfaces Later Plans Use > Tests" (copies `sample_repo`) | F-18 "Name lookup > Files" (`symbol_repo`); F-17 "Assumptions" (copies `tests/fixtures/`) | The helper has no folder parameter. | Add one; default `sample_repo` (finding 12). |
| Test guards | EP-03 conftest (key removed, connect blocked) | EP-04, EP-05, F-17, F-18 | Works with anyio, asyncio, subprocesses (VERIFIED). DNS still resolves. | Patch `getaddrinfo` too (finding 11). |
| Fake embedder and fake transport | EP-04 "Embedding client" | EP-05 parity test (transport); F-17 and F-18 (direct fake embedder) | Consistent; the INDEX rule "drive both sides through the same seam" is respected in each plan. | None. |
| `status` fields and the `lenses` list | EP-03 base report; EP-04 adds `model`, `input_mode`, `dimensions`, `chunks_without_vectors`, `key_present`, and `keyword` + `vector` entries; F-17 adds `exact`; F-18 adds `symbol` + `server` | EP-05 status tool; F-21 preflight (`model`, `chunks_without_vectors`) | Consistent. EP-04 does not say `state` is `outdated` on a model mismatch. | Finding 25. |
| Exit-1 error of `index` | EP-04 "Index with embeddings" | EP-05 "An unfinished `index` run is a `ToolError` too" ("says how far the run got") | EP-04's error carries no counts. | Put files done and files left on the error (finding 26). |
| Schema and `PRAGMA user_version` | EP-03 (version 1) | EP-04 (version 2, rebuild not migration); EP-05 (reopen per call) | Consistent. | None. |
| Chunk columns `symbol`, `heading`, raw `text`; situated text builder; keyword text builder | EP-03 chunk module | EP-04 (`name` from `symbol`/`heading`; embedding text; snippet) | Consistent. EP-04's ER diagram misnames `files.hash`. | Finding 22. |
| Snippet cut helper | EP-04 "Hybrid search" (`search.py`) | F-18 definition snippets | Consistent. | None. |
| Text printer for hits and lens lines | EP-04 "Hybrid search > Approach" (describes the layout, names no function) | F-17 "Assumptions" ("EP-04 gives a text printer ... that `exact` can reuse") | EP-04 does not list it as an interface. | Name it under EP-04's System-Wide Impact. |
| Walk interfaces | EP-03 "Interfaces Later Plans Use > Walk" (deny patterns, matcher, read function) | F-17 (`--glob '!pattern'`); F-18 (file list and "is ignored") | F-18's "ignored" is undefined for gitignored paths outside the deny list. | Finding 14. |
| Result shape per hit | INDEX (`path`, `start_line`, `end_line`, `snippet`, `lenses`) | F-18 return shape | F-18 omits `lenses` on hits. | Finding 28. |
| Server factory and stop hook | EP-05 `build_server(repo, embedder)`; no lifespan | F-18 adds `lsp_command` and a lifespan | Consistent by design (F-18 says it adds the hook). `MCPServer(lifespan=...)` exists and runs with the in-memory client (VERIFIED). | None. |
| `__main__.py` | EP-03 does not create it | EP-05 child test `python -m codegrasp serve` | EP-05 adds it conditionally. | Add in EP-03 (finding 20). |
| Order of the index run | EP-03 flow: mkdir `.codegrasp/` first | EP-04: no `.codegrasp/` without a key | EP-04 reorders EP-03's flow. | Finding 34. |
| Lens status name for a missing tool | F-17 table ("none, the lens cannot run") | F-18 ("skipped") and INDEX (`status` says `unavailable`) | Wording only; exit 2 and the tool error are the same in both. | Align the words in F-17's table. |
| Env of child processes | INDEX "Secrets and money" ("A language server never receives it") | F-17 ripgrep (inherits everything) | Inconsistent scope. | Finding 33. |
| `tests/test_status.py` | EP-03 (does not exist) | EP-04 "changed" | Bookkeeping. | Finding 21. |
| Question set timing | INDEX worklist (first item) | EP-04 "Nobody tunes the knobs on the F-21 questions" | The set is visible during EP-03 and EP-04. | Finding 9. |

---

## 5. What I verified empirically, and how

All scripts and outputs are in `scratchpad/xreview/`.

**SQLite 3.53.2 (`sqlite_checks.py`)**
- A writer opens in WAL, creates the EP-03 schema, closes; only `index.sqlite` remains.
- `sqlite3.connect("file:...?mode=ro", uri=True)` opens that file with no `-wal`/`-shm` present, reads `PRAGMA user_version` (1) and the tables, and creates `index.sqlite-wal` and `index.sqlite-shm` (left behind after close). A write raises `attempt to write a readonly database`. The main file's SHA-256 is unchanged.
- FTS5 `porter unicode61`: vocabulary of the sample row is `amount app bill comput def end invoic invoicetot line method model path rb sum symbol total`. So `compute_total` splits, `InvoiceTotal` does not, and stemming applies. The raw operator string errors; quoted `\w+` runs work.
- `INSERT OR REPLACE INTO files` with `foreign_keys=ON` and `ON DELETE CASCADE` deleted the file's chunks (count 0).
- `fcntl.flock(LOCK_EX | LOCK_NB)` on a second `open()` of the same lock file in the same process raises `BlockingIOError` (errno 35); after the first handle closes, it succeeds.
- A garbage file opened read-only raises `DatabaseError: file is not a database` on the first pragma.

**git 2.50.1 (`gitrepo/`, `envrepo/`)**
- `git ls-files -z --cached --others --exclude-standard` lists tracked files (including a tracked file that `.gitignore` matches), untracked files at any depth (`sub/.env.local`), and a tracked file deleted from the work tree. It does not list `.codegrasp/` when `.codegrasp/.gitignore` holds `*`, and `git status --porcelain` shows no `.codegrasp` entry. It does not list files that the machine's `~/.gitignore_global` matches (`node_modules/` here); `-c core.excludesFile=/dev/null` restores them. An untracked `.env`, `.envrc`, and `config/master.key` are listed on this machine.

**ripgrep 15.1.0 (same repo)**
- `--hidden` alone finds `repositoryformatversion` in `.git/config`; adding `--glob '!.git/'` stops it (exit 1).
- With the deny globs from EP-03 (`!.env*`, `!*.env`, `!*.key`, `!vendor/`, `!.codegrasp/`, `!node_modules/`, `!public/assets/`, `!.bundle/`, `!.git/`) plus `--hidden --no-config --no-ignore-dot --no-ignore-parent -F -e`, the fixture sentinel is found nowhere (`.env`, `sub/.env.local`, `config/master.key`, `.codegrasp/index.sqlite`, and a tracked-but-gitignored file all stay silent). `--glob '!config/master.key'` excludes only the root path, not `lib/config/master.key` (anchored, as EP-03's matcher says). `!vendor/` and `!.bundle/` exclude at any depth.
- `--json`: `data.path.text`, `data.lines.text` (or `data.lines.bytes` base64 for a Latin-1 line), `data.line_number`, `data.submatches`; paths are repo-relative with no `./`. `-F -e 'a.b*(c)'` matches literally; `-e '--flag-like'` works; a `\n` in the pattern exits 2 with the documented message; no match exits 1; an unreadable file exits 2 while other matches still print; `-m 2` caps matches per file.
- Binary handling: during traversal a file whose first buffer holds a NUL yields no match (exit 1); a file given explicitly is searched through the NUL and prints matches on both sides of it.
- `--no-ignore-dot` covers `.ignore` and `.rgignore` (help text, and a `.ignore` test); `--no-ignore-parent` exists; `rg --files` honors the global gitignore and `--no-ignore-global` disables that.

**tree-sitter 0.26.0 with tree-sitter-ruby 0.23.1 (`ts_check.py`)**
- ABI 14; `Language(tree_sitter_ruby.language())` and `Parser(lang)` work. The sample parsed with no errors and gave: `comment` siblings; `module`/`class` with `name` (a `constant` or a `scope_resolution` for `class Billing::Report`), `superclass`, and `body_statement`; `method` (including the endless `def stamp_total = ...`); `singleton_method` with `object=self`; `call` with `method=private` whose `argument_list` holds the `method`; `singleton_class` for `class << self` with its own `body_statement`; `call > do_block > body_statement > method` for `included do def helper end end`; `call` with a `block` for `define_method`; `end` nodes as anonymous children.
- An unclosed `def` yields an `ERROR` root with walkable `method` children; garbage bytes do not raise.

**`mcp` 2.2.0 (`live_mcp.py`, `live_stdio.py`, `live_stdio2.py`, and the SDK source)**
- `mcp.server.mcpserver.MCPServer` exists (generic over a lifespan result) with `lifespan=`; `ToolError` is in `mcp/server/mcpserver/exceptions.py`; `mcp.client.Client` accepts an `MCPServer` instance, a `StdioServerParameters` (fields `command`, `args`, `env`, `cwd`, `encoding`), a transport, or a URL. `ToolAnnotations`, `CallToolResult`, and `TextContent` live in the `mcp_types` package.
- A sync tool ran on `AnyIO worker thread` (`resolve.py` and `func_metadata.py` use `anyio.to_thread.run_sync`).
- A dict return with `-> dict[str, Any]` gave indented text plus structured content and a published output schema; the same function with no annotation gave indented text and `structured_content=None`; an explicit `CallToolResult` with compact text passed through unchanged.
- `ToolError("...")` gave `is_error=True` and the text `Error executing tool search: ...`; a `ValueError` gave `is_error=True`, the text `Error executing tool bug`, and a traceback on the server's stderr; a wrong argument type gave `is_error=True` with a validation message. `Client.call_tool` returned in every case; it did not raise.
- Annotations round-trip (`read_only_hint`, `open_world_hint`). The lifespan entered before the first call and exited when the in-memory session closed.
- Stdio child: `get_default_environment()` is `HOME LOGNAME PATH SHELL TERM USER`; `env={"X": "1"}` is merged over it (`stdio.py` line 128); a parent `OPENROUTER_API_KEY` did not reach the child. With stdin closed and no messages, the server exited 0 with empty stdout. Inside a tool, `os.fstat(1).st_ino == os.fstat(2).st_ino` was true (fd 1 diverted to stderr); `os.write(1, ...)` and `print(..., flush=True)` landed on stderr; a plain `print(...)` was flushed after the SDK restored fd 1 at shutdown and the client logged a JSON-RPC parse error for it.
- `mcp` 2.2.0 requires `mcp-types`, `httpx2`, `starlette`, `uvicorn`, `sse-starlette`, `pyjwt[crypto]`, `opentelemetry-api`, `jsonschema`, `python-multipart`, `pydantic`, `anyio`. The anyio pytest plugin is registered through the `pytest11` entry point, so `pytest.mark.anyio` works once `mcp` is installed.

**Network guard (`guard_check.py`)**
- With `socket.socket.connect` patched to raise: anyio and asyncio subprocesses, `anyio.to_thread`, memory streams, and `socket.socketpair()` all work; `urllib.request.urlopen` fails on the guard, but the error message shows a resolved IP, so DNS ran first.

**Solargraph 0.60.0 (gem source under `~/.rbenv/versions/3.4.9/lib/ruby/gems/3.4.0/gems/solargraph-0.60.0`; read only, not run)**
- `workspace/symbol` returns `name: pin.path`, `containerName: pin.namespace`, `kind: pin.symbol_kind`, and `location` (`workspace_symbol.rb`). `Pin::Search` is fuzzy with no cap. `document_symbols` has no visibility filter. `references_from` reads workspace files without `didOpen`. `Host#prepare` runs inside `initialize` before the result is sent; the mapping thread sends `window/workDoneProgress/create` and `$/progress begin` (title `Mapping workspace`) without waiting, and only when the client declared `window.workDoneProgress`.
- Code execution from the repo: `Workspace#require_plugins` (`.solargraph.yml` `plugins:`), `DocMap#gemspecs_required_from_external_bundle` and `Workspace::Gemspecs#query_external_bundle` (`ruby -e` with `Bundler.definition` in the repo directory), `RequirePaths#require_path_from_gemspec_file` (`eval` of each gemspec). Subprocesses `solargraph cache` and `yard` write under the cache dir and gem dirs. Cache dir: `SOLARGRAPH_CACHE`, `$XDG_CACHE_HOME/solargraph`, or `~/.cache/solargraph`.
- Default config: include `Rakefile`, `Gemfile`, `*.gemspec`, `./**/*.rb`; exclude `spec/**/*`, `test/**/*`, `vendor/**/*`, `.bundle/**/*`; `max_files` 5,000; reporters `rubocop`, `require_not_found` (diagnostics run only for opened documents).
- `positionEncoding`: utf-32 only if the client offers it; a FIXME notes the utf-16 mismatch.

**rbenv shims**
- `RBENV_VERSION=3.4.8 solargraph --version` prints `rbenv: solargraph: command not found` and exits 127; under 3.4.9 it prints 0.60.0 and exits 0. `ruby-lsp` 0.26.10 is installed for 3.4.9 with no shim, as the INDEX says.

**uv 0.11.21**
- `uv init --package` writes `build-backend = "uv_build"` with `requires = ["uv_build>=0.11.21,<0.12.0"]`, a `src/` layout, and a `[project.scripts]` entry, as EP-03 says.

**Not verified here (needs a key, credits, or a client run):** OpenRouter's `input_type` and `data_collection` behaviour (EP-04's live check owns it); auggie's flags and answer format (F-21's warm-up owns it); what Claude Code shows the model when a tool returns both text and structured content (finding 8); Claude Code's tool timeout and token limits (INDEX facts, not re-checked).
