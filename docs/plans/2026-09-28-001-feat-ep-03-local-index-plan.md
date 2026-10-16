---
title: EP-03 The local index - Plan
type: feat
date: 2026-09-28
origin: docs/PRD.md
artifact_contract: ce-unified-plan/v1
artifact_readiness: implementation-ready
product_contract_source: legacy-requirements
execution: code
---

# EP-03 The local index - Plan

## Goal Capsule

- **Objective.** Create the CodeGrasp Python package and the local index. `codegrasp index` walks a git repo, splits code and Markdown into chunks, and stores them in `.codegrasp/index.sqlite`. `codegrasp status` reports the index and its state. No embeddings yet.
- **Board ids.** EP-03 (the local index) with F-6 (walk and ignore), F-7 (chunking), and F-8 (SQLite index). It also takes over the first EP-01 story (create the package), because EP-01 (the check runner) is in Phase 2.
- **Authority order.** AGENTS.md, then docs/PRD.md and docs/EPICS.md, then the shared decisions in docs/plans/INDEX-phase-1.md, then this plan.
- **Execution profile.** One branch, one pull request into `main`. David merges. The gate is the local suite, then `/ce-code-review`, `/ie-review`, and `/cubic-loop` in local mode on the pull request head.
- **Stop conditions.** Stop and ask when a change would contradict the INDEX shared decisions. Stop when `tree-sitter` or `tree-sitter-ruby` will not install on macOS arm64 or Linux x86_64. Stop when any test needs the network or an API key. Stop when the work reaches vectors, keyword search, search, or MCP: those belong to EP-04 (search) and EP-05 (the MCP server).
- **Tail ownership.** The implementer runs the gate, opens the pull request, replies on every review thread, and writes the three-line handoff in STATUS.md.

---

## Product Contract

### Summary

This plan builds the first code in the repo. It adds the package, the `codegrasp` command, the test run, and CI. It then builds the walk with one shared deny list, chunkers for Ruby and Markdown with a line-window fallback, an incremental SQLite store, and the index run that ties them together. `index` and `status` are the two commands it ships.

### Problem Frame

Search is only as good as the pieces it stores. The 2025 attempt embedded whole files and failed. An agent that asks about one method should get that method, not a whole file. A question about a plan should find the right section. The index must also never read a secret, never write outside `.codegrasp/`, never redo work for files that did not change, and never claim to be complete when a run stopped early. EP-04 (search) builds on this store, so its schema and its skip rules must be right first.

### Requirements

**Package and test run**

- EP-03 creates the Python package and a test run that passes on an empty success. This is the first EP-01 story, moved here because EP-01 is Phase 2 (see docs/ROADMAP.md).
- `python -m codegrasp` works as well as the `codegrasp` command (INDEX, Package and tools).
- The default suite passes with no `OPENROUTER_API_KEY` and no network (AGENTS.md, Tests).
- CI runs the suite on every pull request, per the INDEX shared decisions.

**Walk and ignore (F-6)**

- EP-03 story: "Walk the repo with the ignore list, including `.env` and `.codegrasp/`."
- F-6 acceptance: "Ignored paths are listed in the docs and covered by a test. A secret file is not read into the index or the report."
- F-6 story: index the repo without indexing `vendor`, `.env`, or the index directory.
- One deny list lives in the walk module. F-17 (exact search) and F-18 (symbol lookup) reuse it (INDEX shared decisions).

**Chunking (F-7)**

- EP-03 story: "Split Markdown on headings and keep the heading path."
- EP-03 story: "Split code on the syntax tree, with path and symbol name in the chunk."
- F-7 acceptance: "A Ruby method and a Markdown section each become their own chunk. A huge Markdown file is not one vector."
- F-7 description: one chunk per class or method, "with the path and the name in the text".

**SQLite index (F-8)**

- EP-03 story: "Store chunks and file hashes in SQLite under `.codegrasp/`."
- EP-03 story: "A second run rewrites only files whose hash changed."
- F-8 acceptance: "The file is created only under `.codegrasp/`."
- F-8 story: "I can delete one folder and rebuild. The index never goes into the app's Postgres."
- AGENTS.md hard rule 4: CodeGrasp writes nothing in the target repo outside `.codegrasp/`.

**Commands**

- `codegrasp index [--repo PATH] [--rebuild] [--json]` and `codegrasp status [--repo PATH] [--json]`, with the exit codes, text output, and stderr rules in the INDEX shared decisions.
- `status` exits 0 in every state. It never starts a tool and never changes the index. It reports one of the INDEX states: `missing`, `indexing`, `incomplete`, `needs_rebuild`, or `ready`.

**Done when (EP-03)**

- "A fixture repo produces one chunk per method and per Markdown section, and a one-line edit does not rebuild the other files."

### Acceptance examples

- Given a repo with a tracked `.env`, when `codegrasp index` runs, then `.env` counts as denied in the `secret` category, its bytes are never opened, and its contents appear nowhere in the index or the output.
- Given an index built by a different schema version, when `codegrasp index` runs without `--rebuild`, then it exits 2 and names `codegrasp index --rebuild`. `codegrasp status` exits 0 and reports `needs_rebuild` with that reason.
- Given one `codegrasp index` run in progress, when a second run starts on the same repo, then the second run exits 2 with the message "an index run is still going in this repo (it may be an earlier call that timed out); call status to see when it ends". `codegrasp status` reports `indexing`.
- Given a run that stopped early because a write failed, when `codegrasp status` runs, then it reports `incomplete` with the reason "an index run stopped early; run `codegrasp index` to finish it". The reason names the cause when the run recorded one. When a run log is there, it ends with "; the latest run log is at <path>". The next `codegrasp index` finishes the work and `status` reports `ready`.
- Given a folder that is not a git repo, when any command runs, then it exits 2, writes the reason to stderr, and leaves stdout empty.

### Scope Boundaries

- No call to OpenRouter. "Chunks can exist before they have vectors" (EP-03, Out of scope).
- No vectors, no FTS5 keyword table, no `search` command, and no MCP server. Those are EP-04 (search) and EP-05 (the MCP server).
- No syntax-aware chunking for languages other than Ruby. ERB, YAML, JavaScript, TypeScript, CSS, and SQL use line windows.
- Markdown uses ATX headings only (`#` to `######`). A setext heading (a line underlined with `===` or `---`) stays inside the section above it.
- The index never goes into the target app's database, and there is no Postgres (docs/PRD.md, non-goals).

### Deferred to Follow-Up Work

- EP-04 (search) raises the schema to version 2 and adds vectors and the FTS5 table. That is a rebuild, not a migration.
- F-17 (exact search) turns the shared deny patterns into ripgrep globs, proves ripgrep honors them, and adds ripgrep to CI.
- F-18 (symbol lookup) relies on `.ruby-lsp/` already being in the deny list, and on the walk listing to tell which paths are ignored.
- Skipping the hash for unchanged files by size and modification time. Add it, with the columns it needs, when hashing a large repo is measurably slow.
- Syntax-aware splitting for ERB and JavaScript. Add it when search results show line windows cut views badly.
- Listing each skipped and denied path in the index report. Add it when David asks for it. The README lists the patterns.
- Setext headings. Add them when a real repo's docs use them.

### Sources

- docs/PRD.md: F-6, F-7, F-8, section 5 (Data), section 6 (Constraints), and the non-goals.
- docs/EPICS.md: EP-03, and the first EP-01 story.
- docs/plans/INDEX-phase-1.md: shared decisions, and the facts checked on 2026-09-28. tree-sitter 0.26.0 with tree-sitter-ruby 0.23.1 parses Ruby 3.4 cleanly, including one-line `def x = y` methods. The node types include `class`, `module`, `method`, `singleton_method`, `singleton_class` (for `class << self`), `call`, and `do_block`, so a `def` inside `included do` parses as `call`, then `do_block`, then `method`. A broken file gives an `ERROR` node, not an exception. On SQLite 3.53.2, `INSERT OR REPLACE` on a parent row with `ON DELETE CASCADE` deletes its child rows. Miela has 484 Ruby files (about 1,400 methods) and 245 Markdown files (about 4,300 headings).
- ce-plan's own guide on the repo: there is no code yet, so there are no local patterns to follow. This plan sets them.

---

## Planning Contract

### Key Technical Decisions

- **Build backend `uv_build`.** It is the backend `uv init --package` writes, and it needs no configuration for a `src/` layout. The repo already uses uv for the lock and CI.
- **List files with git.** `git ls-files -z --cached --others --exclude-standard` gives tracked files plus untracked files that `.gitignore` does not exclude. It honors the repo's own ignore rules for free. The `-z` form avoids quoted paths. A folder that is not a git repo exits 2, because the PRD's target is a git checkout. Untracked files also follow the machine's global git excludes file, which ripgrep honors too, so the untracked set can differ between machines. F-21 (the Augment comparison) indexes a fresh clone, which has no untracked files.
- **Two filters, with different reach.** The deny list is for every lens: secrets, dependencies, build output, `.git/`, `.codegrasp/`, and `.ruby-lsp/`. A denied file is never opened. The skip rules are for the index only: binary, not UTF-8, too large, unreadable, lockfiles, minified files, source maps, and SVG. Exact search still sees a lockfile, because "which version of Rails" is a fair exact question.
- **Deny patterns use gitignore glob syntax.** A pattern with a leading slash, or with a slash inside it, is anchored at the repo root. A pattern with only a trailing slash matches a folder name at any depth. Any other pattern matches the file name at any depth. Rails root folders such as `/vendor/` and `/log/` are anchored, so source folders such as `app/models/log/` stay visible. F-17 passes the same strings to ripgrep as `--glob '!pattern'`.
- **Regular files only, inside the root.** The read opens the repo root, then each folder and the file, without following a link, and checks the open file with `fstat`. Symlinks, paths through a symlinked folder, submodule entries, nested repos, and special files are skipped, so a read never leaves the repo root.
- **Unreadable files have one outcome each.** The read function catches `OSError` from the opens, `fstat`, and the read. A file that vanished after the listing counts as removed. Any other error is a skip with the reason `unreadable (<error name>)`, for example `unreadable (PermissionError)`.
- **Store the raw chunk text; build the situated text on demand.** The stored text is exactly the file's lines from `start_line` to `end_line`, so a snippet always matches its line range. One function in the chunk module builds the text that search will use: a `path:` line, then a `symbol:` or `section:` line, then the raw text. EP-04 feeds that text to both the FTS5 table and the embedder.
- **Schema version in `PRAGMA user_version`.** SQLite already has a slot for this. Version 1 is this plan. Any other non-zero version means the index needs a rebuild. There are no migrations, because the index is a cache (INDEX shared decisions).
- **One run lock with `fcntl.flock`.** `index` takes an exclusive, non-blocking lock on `.codegrasp/index.lock` for the whole run. The operating system releases it when the process dies, so a crash leaves no stale lock. Per-file transactions alone would let two runs interleave. `status` never takes the lock. It probes it: it opens the existing lock file read-only, tries a non-blocking shared lock, and releases it at once. It never creates the lock file.
- **A run-state row makes an interrupted run visible.** The `meta` row `run_state` is `running` from the start of a run until its end, when it becomes `complete`. A run that stops early, from an error or a crash, leaves `running` behind, and `status` reports `incomplete` once the lock is free.
- **One transaction per file, with an upsert that never cascades.** A file's chunks and its hash change together or not at all. The transaction upserts the `files` row with `INSERT INTO files ... ON CONFLICT(path) DO UPDATE`, then deletes the file's old chunks, then inserts the new ones. It never uses `INSERT OR REPLACE`, because that deletes the parent row first, and the cascade then deletes the chunks just written. A crash midway keeps every finished file, and the next run picks up the rest. This matters more in EP-04, when each file also costs an embedding call.
- **Rebuild deletes the index files.** `--rebuild` removes `index.sqlite` and its `-wal` and `-shm` files under the lock, then builds fresh. A schema change cannot break it, because it never reads the old schema.
- **Every start check comes before `.codegrasp/` exists.** The repo check runs first, and EP-04 inserts its key check right after it. Only then does the run create `.codegrasp/`, so a run that cannot start leaves nothing behind.
- **The index run lives in `index.py`; `store.py` is SQLite only.** `store.py` opens, locks, replaces, removes, and rebuilds. `index.py` walks, reads, chunks, and calls the store, and it builds the report and the status. The command now, and EP-05's MCP tools later, call `index.py`.
- **The report holds counts, not paths.** Over MCP an index report is read by a model, and a list of every skipped image or lockfile costs tokens for no answer. The README lists the patterns. The counts show what happened.
- **Leading comments belong to the method.** A comment block directly above a method is part of that method's chunk. Ruby doc comments carry the business meaning that meaning search needs.
- **A class keeps a head chunk.** The head runs from the `class` or `module` line through its leading body statements, up to the first method chunk, nested class or module, or `class << self`, and at most the size cap. In a Rails model that is where associations, callbacks, validations, and scopes live. A head that is only the opening line, such as a bare `module Billing`, gets no chunk.
- **A method inside a block is not a method chunk.** A `method` or `singleton_method` node is a method chunk only when its parent chain, up to the nearest `class`, `module`, or `singleton_class` body, holds no block. A method inside `included do` or `class_methods do` stays inside that block's `code` chunk. A visibility call such as `private def secret_helper` is not a block.
- **One grouping rule for everything else.** Consecutive statements outside method chunks and heads group into `code` chunks while the group stays within the cap. A single statement over the cap descends into its block and groups the block's children the same way. A statement over the cap with no block splits into line windows. So a `create_table` block, a `resources ... do` block, or a `describe` block lands whole in one chunk unless that one block alone is over the cap.
- **Always hash every file.** SHA-256 over the bytes of each readable file, every run. Miela is about 1,261 files, which takes well under a second. The size and modification-time shortcut is deferred.
- **One error type with an exit code.** A single error type carries a message and an exit code, 2 or 1. The command prints `codegrasp: <message>` to stderr and returns that code. Later plans raise the same type, and EP-05 maps it to MCP.
- **Fixture secrets are created at test time.** This repo's `.gitignore` ignores `.env` at any depth, and AGENTS.md hard rule 5 forbids committing one. The test helper writes `.env`, `.envrc`, and `config/master.key` with a fake sentinel into the temporary copy. No secret-shaped file is committed. There is one shared fixture repo, and later plans add the files they need into the temporary copy.
- **A network guard in the tests.** An autouse fixture removes `OPENROUTER_API_KEY` from the environment, makes socket connects raise, and makes `socket.getaddrinfo` raise, so a name lookup cannot reach the network either. An accidental network call then fails the suite loudly, instead of passing on a laptop that happens to be online.
- **A shortcut gets a `# NOTE:` comment.** It names the limit and the upgrade path, for example on the size caps.

### High-Level Technical Design

**The index run.**

```mermaid
flowchart TB
  A[codegrasp index] --> B{inside a git repo?}
  B -->|no| X1[exit 2: not a git repository]
  B -->|yes| K[EP-04 adds the key check here]
  K --> C[create .codegrasp/ and its .gitignore]
  C --> D{run lock free?}
  D -->|no| X2[exit 2: an index run is still going in this repo]
  D -->|yes| E{--rebuild?}
  E -->|yes| F[delete the index files]
  E -->|no| G{schema version 0 or 1?}
  G -->|no| X3[exit 2: run codegrasp index --rebuild]
  F --> RS[set run_state to running]
  G -->|yes| RS
  RS --> H[list files with git]
  H --> I{deny pattern matches?}
  I -->|yes| J[count the deny category; never open the file]
  I -->|no| L{skip rule by name or size?}
  L -->|yes| M[record the skip reason]
  L -->|no| N[read the bytes of a regular file inside the root]
  N -->|vanished| V[treat as removed]
  N -->|other read error| M
  N --> O{binary or not UTF-8?}
  O -->|yes| M
  O -->|no| P{hash unchanged?}
  P -->|yes| Q[keep its chunks]
  P -->|no| S[chunk it; replace its rows in one transaction]
  J --> T[drop rows for files no longer listed]
  M --> T
  V --> T
  Q --> T
  S --> T
  S -->|a write fails| X4[exit 1: report how far it got; run_state stays running]
  T --> U[set run_state to complete; write the last index time; print the report; exit 0]
```

**The store, schema version 1.**

```mermaid
erDiagram
  files ||--o{ chunks : "holds"
  meta {
    text key PK
    text value
  }
  files {
    text path PK
    text sha256 "null when the file was not read"
    text skip_reason "null when indexed"
  }
  chunks {
    integer id PK
    text path FK
    integer start_line
    integer end_line
    text kind
    text symbol "code chunks only"
    text heading "Markdown chunks only"
    text text
  }
```

`meta` holds the creation time, the last index time, and `run_state`. EP-04 adds the model id and the vector length there. `chunks.path` references `files.path` with `ON DELETE CASCADE`, so removing a file row removes its chunks. The schema version is not a `meta` row: it is `PRAGMA user_version`.

**The status states.** `status` checks in this order and reports the first that holds. Every state except `ready` carries a reason that names the next step.

| Check | State | Reason |
|---|---|---|
| The run lock is held | `indexing` | "an index run is in progress; wait for it to finish" |
| No `index.sqlite` | `missing` | "no index yet: a person builds the first index in a terminal with `codegrasp index`" |
| The file is not a readable index, or its version is not 1 | `needs_rebuild` | names the cause, then "run `codegrasp index --rebuild`" |
| `run_state` is `running` | `incomplete` | "an index run stopped early; run `codegrasp index` to finish it", with the cause when a run recorded one, then "; the latest run log is at <path>" when a run log is there |
| Otherwise | `ready` | none |

**Ruby chunk rules.**

| Node | Chunk | Kind | Symbol |
|---|---|---|---|
| `method` or `singleton_method` with no block between it and the nearest `class`, `module`, or `singleton_class` body, plus its leading comment block | One chunk | `method` | `Billing::Invoice#total`, `Billing::Invoice.overdue` |
| A method inside `class << self` (`singleton_class`) | One chunk. The `class << self` line and its `end` fall outside every chunk. | `method` | `Billing::Invoice.build_from` |
| A method wrapped in a visibility call, such as `private def secret_helper` | One chunk. A visibility call is not a block. | `method` | `Billing::Invoice#secret_helper` |
| A method inside a block, such as `included do` or `class_methods do` | No chunk of its own. It stays inside the chunk that holds its block. | | |
| `class` or `module`, plus its leading comment block | Head chunk: the opening line and its leading body statements, up to the first method chunk, nested class or module, or `class << self`, and at most the cap. No head chunk when the head is only the opening line. | `class` or `module` | `Billing::Invoice` |
| Statements outside method chunks and heads, at any level | Consecutive statements group while the group stays within the cap. | `code` | The enclosing class or module, or none at the top level |
| A single statement over the cap | Descend into its block and group the block's children the same way. With no block, use line windows. | `code` | As above |
| A method chunk or head chunk over the cap | Line windows that keep its kind and symbol | as the chunk | as the chunk |
| A file the parser cannot handle (it raises) | Line windows | `text` | None |

Every non-blank line lands in exactly one chunk, except: lone `end` lines; lines that hold only `private`, `protected`, or `public`; the opening line of a class or module that gets no head chunk; and the `class << self` line with its `end`. Qualified names join the enclosing `module` and `class` names with `::`, and `class Billing::Invoice` gives the same names as the nested form.

The grouping rule keeps meaningful units whole. Each `create_table` in `db/schema.rb`, each `resources ... do` in `config/routes.rb`, and each `describe` or `it` block in a spec lands whole inside one chunk once its parent is over the cap. Single-line statements, such as `resources :invoices` or `add_foreign_key`, group with their neighbors.

**Markdown chunk rules.** An ATX heading (`#` to `######`, followed by a space or the end of the line) starts a section. Headings inside a fenced block (backticks or tildes) do not count. Setext headings are not headings: their lines stay in the section above. A section runs to the line before the next heading of any level. The heading path joins the enclosing headings with ` > `, for example `Guide > Setup > Install`. Text before the first heading, including front matter, is one section with an empty heading path. A section over the cap splits into line windows that keep the heading path.

### Assumptions

- git is installed wherever CodeGrasp runs. Tests run the real `git` binary to build the fixture repo. That is a required tool, not an optional lens, so a missing git fails the suite instead of skipping it.
- Phase 1 runs on macOS and Linux. `fcntl.flock` is POSIX only. Windows is not a target in docs/PRD.md.
- The starting size caps are 120 lines or 6,000 characters per chunk, and line windows of 60 lines. They are named constants in the chunk module, and tests patch them small.
- The deny pattern `.env*` also denies `.env.example` and `.envrc`. An example file rarely holds a secret, but the check cannot know that.
- `database.yml` and `application.yml` are denied at any depth, because many apps, engines, and monorepo apps keep passwords in them, and a later embedding step sends indexed text to OpenRouter.
- A file is Ruby by extension (`.rb`, `.rake`, `.gemspec`, `.ru`) or by name (`Gemfile`, `Rakefile`). Shebang detection is not needed for Miela.
- CLI JSON output uses two-space indentation. Times are ISO 8601 in UTC.

### Open Questions

Deferred, non-blocking:

- Are 120 lines, 6,000 characters, and 60-line windows the right caps for Miela? EP-04 can tune them once real search results exist. Tuning must not use the F-21 (Augment comparison) question set.

### Risks

| Risk | Mitigation |
|---|---|
| tree-sitter's Python API has changed between minor versions before. | Pin `tree-sitter` to `==0.26.0` and `tree-sitter-ruby` to `==0.23.1`, and commit `uv.lock`. `uv tool install` does not read `uv.lock`, so only an exact pin fixes the parser. |
| tree-sitter-ruby 0.23.1 dates from November 2024, so newer Ruby syntax may parse with `ERROR` nodes. | Chunk the error-tolerant tree anyway. Fall back to line windows when a non-empty file yields no chunk. A test covers a file with a syntax error. |
| A secret is tracked in a target repo under a name the deny list misses. | The list covers the common names, and the README table "What CodeGrasp never reads" states the exact list. A new name is a one-line change plus a test. |
| The untracked-file set differs between machines, because git and ripgrep honor each machine's global excludes file. | Tracked files are the same everywhere. F-21 indexes a fresh clone. The README says so. |
| An MCP server from EP-05 holds an open connection while `--rebuild` deletes the file. | On POSIX the reader keeps the old file until it reopens. EP-05 opens the index per call. This plan notes it as an interface. |

---

## Output Structure

```text
pyproject.toml
uv.lock
.github/workflows/test.yml
src/codegrasp/__init__.py
src/codegrasp/__main__.py
src/codegrasp/cli.py
src/codegrasp/walk.py
src/codegrasp/chunk.py
src/codegrasp/store.py
src/codegrasp/index.py
tests/conftest.py
tests/test_cli.py
tests/test_walk.py
tests/test_chunk.py
tests/test_chunk_ruby.py
tests/test_store.py
tests/test_index.py
tests/fixtures/sample_repo/Gemfile
tests/fixtures/sample_repo/Gemfile.lock
tests/fixtures/sample_repo/app/models/invoice.rb
tests/fixtures/sample_repo/app/models/concerns/billing_hooks.rb
tests/fixtures/sample_repo/app/views/invoices/show.html.erb
tests/fixtures/sample_repo/config/routes.rb
tests/fixtures/sample_repo/db/schema.rb
tests/fixtures/sample_repo/docs/guide.md
tests/fixtures/sample_repo/lib/broken.rb
tests/fixtures/sample_repo/lib/comments_only.rb
tests/fixtures/sample_repo/spec/models/invoice_spec.rb
tests/fixtures/sample_repo/vendor/bundle/ruby/gem.rb
```

The test helper adds these to the temporary copy at run time: `.env`, `.envrc`, and `config/master.key` (all holding one fake sentinel string), `config/database.yml` (holding the same sentinel), a binary image, a Latin-1 text file, a symlink that points outside the repo, a `.gitignore` that ignores `ignored_dir/`, and a file inside `ignored_dir/`. Later plans add their own extra files the same way.

---

## Implementation Units

### The package, the command skeleton, and CI (EP-03)

- **Goal.** `codegrasp` and `python -m codegrasp` install and run, the suite passes on an empty success, and CI runs the suite on every pull request.
- **Requirements.** The first EP-01 story, moved to EP-03. The INDEX shared decisions on the package, the tools, and CI.
- **Dependencies.** None.
- **Files.** `pyproject.toml`, `uv.lock`, `src/codegrasp/__init__.py`, `src/codegrasp/__main__.py`, `src/codegrasp/cli.py`, `tests/conftest.py`, `tests/test_cli.py`, `.github/workflows/test.yml`, `docs/EPICS.md`.
- **Approach.**
  - `pyproject.toml`: name `codegrasp`, `requires-python = ">=3.12"`, build backend `uv_build`, the console script `codegrasp` pointing at the CLI's `main`, runtime dependencies `tree-sitter` and `tree-sitter-ruby` with the pins in Risks, and a `dev` dependency group with `pytest`. pytest reads `tests/`.
  - `__main__.py` calls the same `main`, so `python -m codegrasp` behaves exactly like `codegrasp`. EP-05's child-process test starts the server this way.
  - `cli.py`: `argparse` with subcommands. `main` takes an optional argument list and returns an exit code. The one error type carries a message and an exit code, 2 or 1. `main` catches it, prints `codegrasp: <message>` to stderr, and returns the code. `--version` prints the package version. With no subcommand, `main` prints usage and returns 2.
  - `tests/conftest.py`: the autouse network guard from Key Technical Decisions. It removes the key, blocks socket connects, and blocks `socket.getaddrinfo`.
  - CI: one workflow on pull requests and on pushes to `main`. `ubuntu-latest`, Python 3.12 through the official uv setup action, `uv sync --locked`, then `uv run pytest`. No secrets are passed to the job. It installs no ripgrep; F-17 adds that.
  - `docs/EPICS.md`, in the same commit: EP-03 "Depends on" becomes "Nothing. EP-03 creates the Python package and the test run." The first EP-01 story becomes "Add the check command to the package EP-03 created. An empty check list exits 0." The EP-01 "How" line drops "A Python package,".
- **Execution note.** This unit is mostly packaging. Prove it with a smoke run of the installed command and a green CI job, not with deep unit tests.
- **Test scenarios.** In `tests/test_cli.py`:
  - `main(["--version"])` prints the version from the package metadata and returns 0.
  - `main([])` prints argparse's usage line to stderr and returns 2. This and the next case are argparse's own usage errors, the one exception the INDEX allows to the `codegrasp: <message>` form.
  - An unknown subcommand exits 2 through argparse.
  - Running the installed `codegrasp --version` as a child process exits 0. This proves the console script is wired.
  - Running `python -m codegrasp --version` as a child process exits 0 and prints the same version.
  - An error raised with exit code 1 makes `main` print `codegrasp: <message>` to stderr and return 1.
  - A test that tries to open a socket fails with the guard's error. A test that calls `socket.getaddrinfo` for a host name fails with the guard's error too. This proves the guard covers name lookups.
- **Verification.** `uv run pytest` passes locally with `OPENROUTER_API_KEY` unset. The CI job passes on the pull request. `uv sync --locked` passes in CI.

### Walk and ignore (F-6)

- **Goal.** List the repo's files once, labelling each one as indexable, skipped with a reason, or denied with a category, without ever opening a denied file.
- **Requirements.** F-6 story and acceptance. The EP-03 walk story. The INDEX rule that one deny list serves the index, exact search, and symbol lookup.
- **Dependencies.** The package, the command skeleton, and CI.
- **Files.** `src/codegrasp/walk.py`, `tests/test_walk.py`, `tests/conftest.py` (the fixture repo helper), `tests/fixtures/sample_repo/` (the committed fixture files), `README.md`.
- **Approach.**
  - Repo root: `git -C <path> rev-parse --show-toplevel`. A missing folder, a folder outside git, or a missing `git` binary raises the error with exit code 2 and a plain reason.
  - Every `git` call runs with an environment that lacks `OPENROUTER_API_KEY`, built by one small helper in the walk module. F-17 (ripgrep) and F-18 (the language server) use the same helper, so no child process receives the key (INDEX, Secrets and money).
  - Listing: `git ls-files -z --cached --others --exclude-standard`, decoded with `os.fsdecode`, then de-duplicated. A tracked file that no longer exists on disk is dropped. The walk returns the listed paths, so a later lens can treat a path as ignored when it is denied or not listed.
  - The deny list is one ordered tuple of (pattern, category) pairs, in gitignore glob syntax:

    | Category | Patterns |
    |---|---|
    | secret | `.env*`, `*.env`, `*.pem`, `*.key`, `*.p12`, `*.pfx`, `id_rsa*`, `id_ed25519*`, `.npmrc`, `.netrc`, `.pgpass`, `*.yml.enc`, `database.yml`, `application.yml`, `secrets.yml`, `.htpasswd`, `*.jks`, `*.keystore`, `*.tfvars`, `*credentials*.json`, `*service-account*.json`, `.aws/`, `.docker/`, `.bundle/` |
    | dependency or build output | `/vendor/`, `/tmp/`, `/log/`, `/coverage/`, `/build/`, `/dist/`, `/public/assets/`, `/public/packs/`, `node_modules/` |
    | tool folder | `.git/`, `.codegrasp/`, `.ruby-lsp/` |

    This table is the list at plan time. The list of record is `DENY` in `src/codegrasp/walk.py`: review added secret patterns to it, and a test checks that the README table lists every pattern.

    `*.key` covers Rails `config/master.key` and `config/credentials/*.key`. `*.yml.enc` covers Rails encrypted credentials. `secrets.yml` covers `config/secrets.yml` from older Rails apps. `.bundle/` can hold private gem server credentials. The root folders carry a leading slash, so `app/models/log/` and `app/controllers/vendor/` stay visible. `node_modules/`, `.bundle/`, and the tool folders match at any depth.
  - Index-only skip rules. By name: lockfiles (`Gemfile.lock`, `package-lock.json`, `yarn.lock`, `pnpm-lock.yaml`, `uv.lock`, `poetry.lock`, `Cargo.lock`, `composer.lock`), `*.min.js`, `*.min.css`, `*.map`, and `*.svg`. By size: over 1 MB from `fstat`, or a read that grows past 1 MB. By content, after reading: a NUL byte in the first 8 KB means binary, a failed strict UTF-8 decode means "not UTF-8", and a line longer than 6,000 characters means "line too long".
  - A path is read only when it opens without following a link and `fstat` says it is a regular file. Otherwise it is skipped as "not a regular file".
  - The read function catches `OSError` from the opens, `fstat`, and the read. `FileNotFoundError` after the listing marks the file as vanished, and the run treats it as removed. Any other `OSError` is a skip with the reason `unreadable (<error name>)`.
  - The module exposes the deny patterns for F-17, a matcher that returns the matching pattern and category, the listed paths for F-18, the read function that returns the text, the SHA-256, and a skip reason, and the child-environment helper that removes `OPENROUTER_API_KEY`.
  - `README.md`, in the same commit: a section "What CodeGrasp never reads and what the index skips", with the deny table, the skip rules, the note that untracked files follow the machine's global git excludes, and the note that Markdown setext headings are not split.
- **Patterns to follow.** The deny list order is the report order. The reason string names the category and the pattern, for example `secret (.env*)`.
- **Test scenarios.** In `tests/test_walk.py`, against a fresh copy of the fixture repo:
  - `app/models/invoice.rb` is indexable. An untracked, not-ignored `notes/new.md` is listed. `ignored_dir/x.rb`, excluded by the copy's `.gitignore`, is not listed at all.
  - `.env`, `.envrc`, `config/master.key`, and `config/database.yml` are denied with category `secret`. A spy on file reads proves none of the four is ever opened.
  - `vendor/bundle/ruby/gem.rb` is denied with category `dependency or build output`. Files under `.codegrasp/` never appear in the listing.
  - `Gemfile.lock` is skipped as a lockfile, not denied.
  - The binary image is skipped as `binary`. The Latin-1 file is skipped as `not UTF-8`. With the size limit patched to 100 bytes, a larger file is skipped as `too large`.
  - The symlink to a file outside the repo is skipped as `not a regular file`, and its target is never read.
  - A tracked file deleted from the working tree is not returned.
  - A file whose mode is 000 is skipped as `unreadable (PermissionError)`. The test is skipped, with that reason, when it runs as root.
  - A file deleted between the listing and the read is reported as vanished, not as an error.
  - A temporary folder that is not a git repo raises the error with exit code 2, and the message names the folder.
  - Matcher table: `a/b/.env` is denied; `lib/secrets.key` is denied; `config/secrets.yml` is denied; `web/node_modules/x/y.js` is denied; `src/vendor_helpers.rb` is not denied; `public/assets/app.css` is denied; `lib/public/assets/x.css` is not denied; `app/models/log/entry.rb` is not denied; `app/controllers/vendor/payouts_controller.rb` is not denied; `vendor/bundle/ruby/gem.rb` is denied; `config/database.yml` is denied; `lib/engine/config/database.yml` is denied.
  - Paths with spaces and non-ASCII letters, such as `docs/Plan über.md`, come back intact.
  - With `OPENROUTER_API_KEY` set to a sentinel in the test, the environment handed to every `git` subprocess does not hold it. The child-environment helper returns a copy without the key and leaves the parent environment unchanged.
  - Every deny pattern appears in the README table. This guards against the docs drifting from the code.
- **Verification.** The F-6 acceptance holds: the ignored paths are in the README and covered by tests, and the read spy proves a secret file is never read.

### Markdown and plain-text chunks (F-7)

- **Goal.** A chunk record, Markdown sections with heading paths, line windows for other text, and the situated text builder that EP-04 will use.
- **Requirements.** F-7 acceptance for Markdown. The EP-03 Markdown story. F-7's "with the path and the name in the text".
- **Dependencies.** Walk and ignore.
- **Files.** `src/codegrasp/chunk.py`, `tests/test_chunk.py`.
- **Approach.**
  - A chunk is a frozen dataclass: `path`, `start_line`, `end_line`, `kind`, `symbol`, `heading`, and `text`. Lines start at 1, and the range includes both ends.
  - The chunk entry point picks Ruby, Markdown (`.md`, `.markdown`), or line windows, by file name.
  - Markdown follows the rules in High-Level Technical Design, ATX headings only. Kind is `section`.
  - Line windows split the file into runs of the window size. Kind is `text`. An empty or blank-only file gives no chunks.
  - The size caps and the window size are named constants. A `# NOTE:` comment on them names the limit and the tuning path: measure search results, never the F-21 questions.
  - The situated text builder returns `path: <path>`, then `symbol: <symbol>` or `section: <heading path>` when present, then a blank line, then the raw text.
- **Test scenarios.** In `tests/test_chunk.py`:
  - A Markdown file with one H1, two H2 sections, and one H3 gives four chunks. The H3 chunk's heading is `Guide > Setup > Install`.
  - `# not a heading` inside a backtick fence stays in its section. The same holds for a tilde fence. An unclosed fence runs to the end of the file without an error.
  - Front matter at the top lands in the preamble chunk, which has an empty heading.
  - A setext heading (`Title` over `=====`) stays inside the section above it and starts no new chunk.
  - With the cap patched to 5 lines, a 12-line section gives three contiguous chunks, and each keeps the same heading path.
  - An H1 followed directly by an H3 gives the path `Title > Deep`.
  - `#hashtag` (no space) and `####### seven` are not headings.
  - A 130-line ERB file gives three `text` chunks: lines 1 to 60, 61 to 120, and 121 to 130.
  - An empty file gives zero chunks and no error.
  - A file with CRLF line endings keeps correct line numbers.
  - The raw text of each chunk equals the file's lines from `start_line` to `end_line`. The situated text starts with the path line and the section line.
- **Verification.** F-7 holds for Markdown: a section is its own chunk, and a huge file splits.

### Ruby chunks (F-7)

- **Goal.** Split Ruby on the tree-sitter syntax tree by the rules in High-Level Technical Design.
- **Requirements.** F-7 acceptance for Ruby. The EP-03 code story. The EP-03 done-when line "one chunk per method".
- **Dependencies.** Markdown and plain-text chunks, for the chunk record, the windows, and the caps.
- **Files.** `src/codegrasp/chunk.py`, `tests/test_chunk_ruby.py`, and the Ruby fixture files listed in Output Structure.
- **Approach.**
  - One parser for Ruby is created on first use and then reused.
  - The tree walk carries the qualified scope. It enters `class`, `module`, and `singleton_class` bodies. A `singleton_class` body switches the method separator to `.`.
  - A `method` or `singleton_method` node becomes a method chunk only when no block lies between it and the nearest class, module, or singleton body. A visibility call such as `private def x` is not a block.
  - A leading comment block is the run of `comment` siblings directly above the method or class with no blank line between them.
  - Everything else follows the rules table: heads, the grouping rule, descent into an oversized statement's block, and line windows as the last resort.
  - Comment nodes group like statements, so a comments-only file stays searchable.
  - A tree with `ERROR` nodes is still chunked by the same rules. Only a parser exception falls back to line windows, and the run continues. A non-empty file that yields no chunk also falls back to line windows.
- **Execution note.** Write the expected chunk lists for `app/models/invoice.rb` and `app/models/concerns/billing_hooks.rb` first, as the tests, and build until they pass.
- **Test scenarios.** In `tests/test_chunk_ruby.py`:
  - `app/models/invoice.rb` (`module Billing`, then `class Invoice < ApplicationRecord` with `belongs_to`, `before_save`, a commented `def total`, `def self.overdue`, the one-line `def stamp_total = ...`, `private def secret_helper`, a `class << self` block with `def build_from`, and one `scope` line after the methods) gives exactly one chunk per method: `Billing::Invoice#total`, `Billing::Invoice.overdue`, `Billing::Invoice#stamp_total`, `Billing::Invoice#secret_helper`, and `Billing::Invoice.build_from`. It also gives one `class` head chunk whose lines include `belongs_to` and `before_save`.
  - The `total` chunk starts on its comment line, not on the `def` line.
  - The `scope` line after the methods lands in a `code` chunk with symbol `Billing::Invoice`.
  - The `class << self` line and its `end` lie in no chunk.
  - `module Billing` alone gives no `module` chunk, because its head is only the opening line.
  - A file with `class Billing::Invoice` in compact form gives the same qualified names.
  - `app/models/concerns/billing_hooks.rb` (`module BillingHooks` with `extend ActiveSupport::Concern`, an `included do` block that holds `def helper`, and a `class_methods do` block that holds `def build`) gives no method chunk for `helper` or `build`. With the default cap, the whole module is one `module` head chunk. With the cap patched to 5 lines, the head holds the opening line and the `extend` line, and each block lands whole in its own grouped `code` chunk with symbol `BillingHooks`. The `def helper` lines lie in exactly one chunk.
  - With the cap patched small, `db/schema.rb` (two `create_table` blocks and two `add_foreign_key` lines inside `ActiveRecord::Schema...define do`) does not become one chunk. Each `create_table` block lands whole inside one chunk, and no `create_table` block is split across two chunks. The two `add_foreign_key` lines group together.
  - With the cap patched small, `config/routes.rb` gives chunks in which each `resources ... do` block lands whole, and the single-line routes group. `spec/models/invoice_spec.rb` gives chunks in which each `it` block lands whole, and an oversized `describe` splits between its `it` blocks, never inside one.
  - With the cap patched small, a long method splits into contiguous windows that all keep its symbol and cover the whole method.
  - `lib/broken.rb`, with an unclosed `def`, still gives at least one chunk and raises no error.
  - `lib/comments_only.rb` gives one `code` chunk that holds its comments.
  - When the parser is patched to raise, a Ruby file falls back to `text` windows and the chunk call raises nothing.
  - For `app/models/invoice.rb` and `app/models/concerns/billing_hooks.rb`, every non-blank line lies in exactly one chunk, except the lines the rules name: lone `end` lines, visibility keyword lines, the opening line of a class or module with no head chunk, and the `class << self` line with its `end`.
- **Verification.** The EP-03 done-when line "one chunk per method" holds for the fixture, and no line lands in two chunks.

### The SQLite store (F-8)

- **Goal.** `.codegrasp/index.sqlite` with schema version 1, plus the SQLite operations the index run needs: create, open with a version check, lock, probe the lock, set the run state, replace one file, remove one file, rebuild, and a read-only open.
- **Requirements.** F-8 story and acceptance. The EP-03 store and incremental stories. AGENTS.md hard rule 4.
- **Dependencies.** Ruby chunks, for the chunk record.
- **Files.** `src/codegrasp/store.py`, `tests/test_store.py`.
- **Approach.**
  - Create `.codegrasp/` and write `.codegrasp/.gitignore` with the single line `*` when it is missing. The index run calls this only after every start check has passed.
  - Open with `PRAGMA journal_mode=WAL`, `PRAGMA foreign_keys=ON`, and a busy timeout. Read `PRAGMA user_version`: 0 means new, so create the schema from the ERD and set it to 1. Any other version raises the error with exit code 2 that names `codegrasp index --rebuild`. So does a file that SQLite cannot open as a database.
  - The run lock: take `fcntl.flock` exclusively and without blocking on `.codegrasp/index.lock`. If another holder has it, raise the error with exit code 2: "an index run is still going in this repo (it may be an earlier call that timed out); call status to see when it ends". The wording suits a person and an agent, and EP-05's MCP tool passes it on unchanged.
  - The lock probe for `status`: when `.codegrasp/index.lock` exists, open it read-only and try a non-blocking shared lock. Failure means a run holds it. Release at once. Never create the file.
  - The run state: set the `meta` row `run_state` to `running` or `complete`.
  - Replace one file, in one transaction: upsert its `files` row with `INSERT INTO files ... ON CONFLICT(path) DO UPDATE`, delete its old chunks, and insert the new chunks. Never `INSERT OR REPLACE`.
  - Remove one file: delete its `files` row, and the cascade removes its chunks.
  - Rebuild: under the lock, delete `index.sqlite`, `index.sqlite-wal`, and `index.sqlite-shm`, then create fresh.
  - Read-only open for `status`: the SQLite `mode=ro` URI. When there is no index file, it reports that and opens nothing. A read-only open of an existing WAL index may create the `-wal` and `-shm` files; the index content never changes.
- **Test scenarios.** In `tests/test_store.py`:
  - The first open creates `.codegrasp/index.sqlite` and `.codegrasp/.gitignore`. The `.gitignore` holds exactly `*`. Nothing is created outside `.codegrasp/`.
  - Replacing one file's three chunks with two chunks leaves exactly two chunks for that file, not zero and not five. Another file's chunk ids stay the same.
  - Replacing a file twice keeps one `files` row with the second hash.
  - Removing a file removes its chunks.
  - An index with `user_version` 99 raises the error with exit code 2, and the message names `codegrasp index --rebuild`. A rebuild then gives a version-1 index.
  - While one lock is held, a second lock attempt raises the "an index run is still going in this repo" error. The lock probe reports "held". After release, a lock attempt succeeds, and the probe reports "free".
  - The lock probe on a folder with no lock file reports "free" and creates no file.
  - An error raised midway through replacing a file's chunks rolls that file back: its old chunks and old hash remain.
  - A read-only open with no index returns "missing", and no `.codegrasp/` folder appears.
- **Verification.** F-8 acceptance holds: the index file exists only under `.codegrasp/`.

### The index run, the status report, and the commands (EP-03)

- **Goal.** The index run and the status report in `src/codegrasp/index.py`, and `codegrasp index` and `codegrasp status` in text and with `--json`, with the INDEX exit codes and text output.
- **Requirements.** The EP-03 done-when lines. The INDEX command table, status shape, text output, and exit codes. F-8's "delete one folder and rebuild".
- **Dependencies.** The SQLite store. Walk and ignore. Both chunk units.
- **Files.** `src/codegrasp/index.py`, `src/codegrasp/cli.py`, `tests/test_index.py`, `README.md`.
- **Approach.**
  - The index run follows the flow in High-Level Technical Design, in that order: the repo check; the slot where EP-04 adds its key check; create `.codegrasp/`; take the lock; the rebuild deletion; open and check the version; `run_state` to `running`; the walk; removals of files no longer listed or vanished; the per-file replace for new and changed files; `run_state` to `complete` and the last index time.
  - The report is a plain dictionary of counts: the repo, the index path, files (seen, indexed, new, changed, unchanged, removed), skipped files by reason, denied files by category, chunks (total and written), seconds, and `stopped_early` (null on a complete run). It lists no paths.
  - A write that fails partway, such as a full disk, stops the run with the error at exit code 1. The message says what failed and how far the run got, for example "index stopped: disk full; 412 of 1,261 files done; run `codegrasp index` again to resume". With `--json`, stdout also holds the report with the counts reached so far and `stopped_early` set to that reason. `run_state` stays `running`.
  - The status report is a plain dictionary: the repo, the index path, `state` and its `reason` (null when `ready`), the schema version, the last index time, the counts of files indexed, chunks, and skipped files by reason, and an empty `lenses` list, which EP-04 fills. It follows the state table in High-Level Technical Design, never takes the lock, and never changes the index.
  - Both commands take `--repo` (default: the git top level of the current directory) and `--json`. `index` also takes `--rebuild`. EP-05's MCP tools will call the same two functions and return the same dictionaries.
  - Text output follows the INDEX "Text output" rule: one `label: value` line per fact. For `status`, the state line and its reason print first when the state is not `ready`. For `index`, a problem prints first.
  - `README.md`, in the same commit: the Status section says Phase 1 is in progress and the two commands run. Add "Install" (`uv tool install --editable .` from a checkout) and "First index", and put the `index` and `status` commands with their exit codes under "Commands and exit codes", in the INDEX section order.
- **Test scenarios.** In `tests/test_index.py`, through `main([...])` on a fresh fixture copy:
  - `index` exits 0. The chunks table has one chunk per method in `app/models/invoice.rb` and one chunk per section in `docs/guide.md`. This is the first EP-03 done-when line.
  - A second `index` with no edits reports 0 changed, and every chunk id is unchanged.
  - After a one-line edit to `app/models/invoice.rb`, `index` reports 1 changed. The chunk ids of every other file are unchanged. This is the second EP-03 done-when line.
  - After `docs/guide.md` is deleted, `index` reports 1 removed, and its chunks are gone.
  - A new untracked Markdown file is indexed on the next run.
  - The fake sentinel from `.env`, `.envrc`, `config/master.key`, and `config/database.yml` appears nowhere in the raw bytes of any file under `.codegrasp/` (including the WAL file) or of the `--json` output. The report counts four denied files in the `secret` category and lists no path.
  - A file that was indexed and then becomes binary loses its chunks on the next run and counts as skipped.
  - With the replace patched to raise `OSError` on the second file, `index` exits 1. Stderr names the error and "1 of" the file count. `index --json` prints the report with `stopped_early` set. `status` then reports `incomplete` with its reason. A rerun without the patch exits 0, and `status` reports `ready`.
  - One test per status state: `missing` on a fresh copy (and no `.codegrasp/` folder appears); `indexing` while the test holds the run lock; `incomplete` after the stopped run above; `needs_rebuild` with a garbage file at `.codegrasp/index.sqlite` and with `user_version` 99; `ready` after a full run. Each non-ready state has a reason that names the next step, and every state exits 0.
  - A garbage file at `.codegrasp/index.sqlite` makes `index` exit 2 and name `--rebuild`. `index --rebuild` exits 0 and fixes it.
  - After `index`, `git status --porcelain` in the fixture repo shows no `.codegrasp` entry.
  - `index --json` prints exactly one JSON object, and stderr is empty.
  - `status --json` after `index` reports `ready` with counts that match the tables and an empty `lenses` list.
  - The text output of `status` with state `missing` starts with the state line and the reason "no index yet: a person builds the first index in a terminal with `codegrasp index`".
  - `index` in a folder that is not a git repo exits 2, prints `codegrasp: <reason>` to stderr, and prints nothing to stdout. No `.codegrasp/` folder appears there.
  - While the test holds the run lock, `index` exits 2 with the "an index run is still going in this repo" message.
  - After the whole `.codegrasp/` folder is deleted, `index` rebuilds from scratch and exits 0.
  - `--repo` pointing at a subfolder of the fixture repo resolves to the repo's top level.
- **Verification.** Both EP-03 done-when lines pass as named tests, every status state has a test, and the README commands work as written.

---

## Interfaces Later Plans Use

- **Walk (F-17, F-18).** The deny patterns, in gitignore glob syntax, with a category each: anchored root folders with a leading slash, and any-depth folders and names without one. F-17 passes each one to ripgrep as `--glob '!pattern'` and proves the fixture sentinel never reaches ripgrep output. The matcher. The listed paths: F-18 treats a location as ignored when it is denied or not listed. `.ruby-lsp/` is already denied, so F-18 does not touch the walk. The child-environment helper, so ripgrep and the language server never receive `OPENROUTER_API_KEY`.
- **Chunk (EP-04).** The chunk fields, and the situated text builder. EP-04 adds the keyword text builder next to it, feeds the situated text to FTS5 and to the embedder, and shows the raw text as the snippet.
- **Store (EP-04, EP-05).** SQLite work only. Schema version 1 in `user_version`, and the three tables. The per-file replace, with its upsert rule. The run lock, the lock probe, the run-state row, and the read-only open. EP-04 raises the version to 2 and adds its columns and tables, which is a rebuild.
- **Index (EP-04, EP-05).** `src/codegrasp/index.py` holds the index run and the status report, both returning plain dictionaries. EP-04 inserts its key check in the named slot, before `.codegrasp/` is created, and adds its counts to the report and its lens entries to the `lenses` list. EP-05's MCP tools return the dictionaries as they are. An MCP server opens the index per call, because `--rebuild` deletes the old file.
- **CLI (EP-04, EP-05, F-17, F-18).** `main(argv) -> int`. New subcommands follow the same pattern: `--repo` and `--json`, and the one error type with a message and an exit code of 2 or 1. The `codegrasp: ` prefix on stderr. The INDEX text output rule.
- **Tests (every later plan).** The fixture repo helper in `tests/conftest.py`, with its one shared `sample_repo` and its run-time secret files. A later plan adds its extra files into the temporary copy. The network guard: key removed, socket connects and name lookups blocked.

---

## Verification Contract

| Gate | Command | When | What it proves |
|---|---|---|---|
| Suite | `uv run pytest` | Before every commit and before push | Behavior, with no API key and no network |
| Lockfile | `uv sync --locked` | In CI | `uv.lock` matches `pyproject.toml` |
| CI | The GitHub Actions test workflow | On the pull request | The suite on Linux in a clean environment |
| Dogfood | `uv run codegrasp index`, then `uv run codegrasp status`, in this repo | Once before the pull request | A real repo indexes, `status` reports `ready`, and `git status` stays clean |
| Miela run (optional) | `uv run codegrasp index --repo <path to miela_app>` | Once before the pull request | Real chunk counts and run time. It writes only `.codegrasp/` in Miela. |
| Review gate | `/ce-code-review`, then `/ie-review`, then `/cubic-loop` in local mode | On the exact pull request head | The AGENTS.md review gate |

---

## Definition of Done

- Every implementation unit above meets its verification line.
- Both EP-03 done-when lines pass as named tests in `tests/test_index.py`.
- F-6, F-7, and F-8 acceptance lines each have a test that fails when the behavior breaks.
- Every status state (`missing`, `indexing`, `incomplete`, `needs_rebuild`, `ready`) has a test, and a run that stops early leaves `incomplete`.
- The store never uses `INSERT OR REPLACE`, and the replace test proves the chunk count after a replace.
- `README.md` and `docs/EPICS.md` changed in the same commits as the code they describe, and they contain no em-dashes.
- The only runtime dependencies are `tree-sitter` and `tree-sitter-ruby`. The only development dependency is `pytest`. The pull request says why each one is needed.
- The suite passes locally and in CI with no `OPENROUTER_API_KEY` and no network.
- No code from an abandoned approach is left in the diff.
- The review gate ran on the pull request head, and every review thread has a reply.
- STATUS.md has the three-line handoff.
