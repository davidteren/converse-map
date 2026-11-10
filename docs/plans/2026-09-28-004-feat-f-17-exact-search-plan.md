---
title: F-17 Exact Search - Plan
type: feat
date: 2026-09-28
origin: docs/PRD.md
artifact_contract: ce-unified-plan/v1
artifact_readiness: implementation-ready
product_contract_source: legacy-requirements
execution: code
---

# F-17 Exact Search - Plan

## Goal Capsule

- **Objective.** Add exact text search (F-17, the first half of EP-07 Exact text and symbols) as a lens on the Map command and on the same MCP server. It calls ripgrep, finds a literal string, and returns the file and the line.
- **Authority, highest first.** AGENTS.md. Then docs/PRD.md and docs/EPICS.md. Then the shared decisions in docs/plans/INDEX-phase-1.md. Then this plan.
- **Execution profile.** One branch and one pull request. Start after the EP-05 pull request (the MCP server) is merged. docs/EPICS.md allows building exact search beside EP-04, but the INDEX orders it after EP-05, so it ships with the server. F-18 (symbol lookup) starts after this one, because both change the same command and server files.
- **Stop conditions.** Stop and update this plan if the walk module from EP-03 cannot give its deny list as gitignore-style patterns, if ripgrep cannot honor one of those patterns (for example a root-only folder such as `/vendor/`), if the EP-05 server cannot start without an index, or if the ripgrep in CI prints a different JSON shape than the one below.
- **Tail ownership.** The implementer runs the review gate in AGENTS.md and opens the pull request. David merges.

---

## Product Contract

### Summary

`conv-map exact TEXT` and the MCP tool `exact` find a literal, case-sensitive string in the target repo with ripgrep. They return hits in the shared result shape: the path, the line, and the matched line as the snippet. They need no index and no API key. A denied file never matches. A missing ripgrep is a named failure to run, never an empty success.

### Problem Frame

Meaning search (F-10) is weak at a precise name: an error code, a column name, or a method name. An agent then opens files at random or leaves the server for its own grep. F-17 puts exact search on the same server, so one MCP session covers both kinds of question.

### Requirements

**Search behavior**

- F-17: exact text search is a tool next to meaning search. Map calls ripgrep. It does not write its own scanner.
- F-17 acceptance: a known string in a fixture returns the file and the line.
- EP-07 story: exact search over a fixture repo returns file and line.
- F-17 story: an agent finds a method name or a string without waiting for the index. The lens needs no index and no `OPENROUTER_API_KEY` (docs/PRD.md section 5: live, no index).
- EP-07 out of scope: exact search stays live. There is no index for it.
- Risk R8 in docs/PRD.md: exact search and keyword-plus-vector search are the plan. There is no regex mode and no fuzzy match.

**Safety**

- F-6 (walk and ignore) and the INDEX: a file on the deny list is never opened by any lens, and its contents never appear in any output. Exact search uses the one deny list in the walk module.
- The INDEX: no child process receives `OPENROUTER_API_KEY`, so ripgrep runs without it.
- Hard rule 4 in AGENTS.md: exact search writes nothing in the target repo.

**Surfaces**

- F-17 story: the same MCP server offers exact search. The tool is `exact`, and its text block holds the same JSON as `conv-map exact --json`.
- EP-07 done-when, exact part: one MCP session answers a meaning question and an exact string. The definition part lands with F-18.
- `conv-map status` reports whether the exact lens can be asked.

**Honest failure**

- F-17 acceptance: if ripgrep is missing, the tool reports that it did not run.
- EP-07 story: a missing ripgrep is a skip, not a crash and not an empty success. In the INDEX's terms, the only lens cannot run, so the command exits 2 with no result, the tool raises a tool error, and `status` shows the lens as unavailable.
- Hard rules 8 and 9 in AGENTS.md: a missing tool, a timeout, and a failed child each get their own status and reason. A failure is an exit code.

### Scope Boundaries

- Symbol lookup is F-18.
- No regex mode and no fuzzy match (R8).
- No index for exact search (EP-07 out of scope).
- No case-insensitive mode, no `--path` filter, and no context lines around a match. See Deferred to Follow-Up Work.

### Deferred to Follow-Up Work

- A case-insensitive flag, if agents ask for it.
- A path filter, such as "only `app/`", if agents ask for it.
- Context lines around each match, if one line proves too thin.
- Stopping ripgrep early once enough matches arrive, if large repos make exact search slow.

---

## Planning Contract

### Key Technical Decisions

- **Literal and case-sensitive.** "Exact" means the string as typed. R8 rules out a regex mode. No requirement names a case-insensitive mode, so there is no flag for one.
- **ripgrep runs with a fixed set of options.** JSON output, fixed strings, and `--no-config`, so a user's ripgreprc cannot change results. The text goes in through the pattern option (`-e`), so text that starts with a dash is never read as a flag. The call uses an argument list and no shell.
- **ripgrep runs without the key.** Its environment comes from EP-03's child-environment helper, which removes `OPENROUTER_API_KEY`, because no child process receives the key.
- **Hidden files are searched, and `.git/` is not.** The index sees tracked dotfiles, such as `.rubocop.yml` and `.github/`, through git. ripgrep skips hidden files unless told otherwise. So the lens adds `--hidden` and excludes `.git`, with no trailing slash, so the `.git` file of a worktree or a submodule is skipped too. This was checked on ripgrep 15.1.0: `--hidden` alone searches `.git/config`.
- **The deny list becomes ripgrep exclusion globs.** Each pattern on EP-03's deny list becomes one `--iglob '!<pattern>'`, with the exact string EP-03 defines. `--iglob` ignores letter case, but EP-03's matcher folds with Python's `casefold`, which folds more names, such as `ſecrets.yml` and `.htpaßwd`. So before the search, the lens lists the files ripgrep would search (`rg --files` with the same selection arguments) and adds one root-anchored `--glob '!/<path>'`, with glob characters escaped, for each listed path that `walk.deny_match` still denies. ripgrep then never opens a denied file. As defense in depth, the lens also drops any hit whose path `walk.deny_match` denies, before it cuts to the limit and before it builds its notes. EP-03 writes the patterns in gitignore syntax, with a leading `/` for a root-only folder such as `/vendor/`, and a bare folder name such as `node_modules/` for any depth. ripgrep globs follow the same rules. A check on ripgrep 15.1.0 showed that `--glob '!/vendor/'` excludes `vendor/lib/v.rb` and keeps `app/controllers/vendor/pay.rb`. The implementation test runs EP-03's actual list through ripgrep, so a mismatch fails the suite. ripgrep still applies the repo's own `.gitignore`.
- **ripgrep sees the files git lists, except tracked files that match an ignore rule and files inside submodules.** The lens adds `--no-ignore-dot`, because git ignores `.ignore` and `.rgignore` files. It adds `--no-ignore-parent`, because git ignores ignore files above the repo root. A tracked file that `.gitignore` matches is listed by git but skipped by ripgrep. That gap is named in the README, and the parity test pins it. ripgrep also picks its own global ignore file, which can differ from git's, so the lens adds `--no-ignore-global` and passes the file git reads with `--ignore-file`: the one `core.excludesFile` names in any config git reads, or git's default `~/.config/git/ignore`. When git's `core.ignoreCase` is on, as on macOS, the lens adds `--ignore-file-case-insensitive`, because git then matches ignore rules in any letter case. A git config that git cannot read fails the search. The lens also excludes each nested repo and submodule folder that git lists as one entry, because ripgrep would search it without the outer repo's ignore rules. ripgrep runs by its absolute path, and with no file to search the lens answers with no hits, because ripgrep itself fails such a search (all added in review, 2026-10-17).
- **Collect, sort, then cut.** The lens runs ripgrep to completion with a timeout. It sorts hits by path, then line, and keeps the first `limit`. ripgrep caps each file at `limit + 1` matches, so the lens can tell when more exist. Sorting in Python keeps ripgrep's parallel search and still gives the same order on every run. A `# NOTE:` comment names the limit and the upgrade path: the lens reads all output before trimming; stream and stop early if large repos get slow.
- **Default limit 20, allowed 1 to 200.** Exact hits are cheap, but a common string can match thousands of lines. A small default keeps the answer small. The limit and range match the INDEX command table.
- **The snippet is the matched line.** The line ending is stripped. A line longer than about 300 characters is cut to a window that keeps the first match. Every hit carries `truncated`: true when the line was cut, false otherwise. Paths and lines that are not valid UTF-8 arrive from ripgrep as base64 bytes. The lens decodes them and replaces bad characters.
- **Every hit carries `found_by: ["exact"]`.** This is the INDEX field that lists the lenses that found a hit.
- **More matches than the limit go in the note.** When ripgrep found more than `limit` matches, the answered lens entry carries the `note` "showing the first 20 matches; narrow the text or raise --limit" (with the real limit). It says "the first match" at limit 1, and leaves out "or raise --limit" at the highest limit, 200 (changed in review, 2026-10-17). There is no separate flag for the same fact.
- **A per-file read error is partial coverage, not a failure.** ripgrep prints a read error as `rg: <path>: <OS error> (os error N)` and exits 2 while it still prints the other matches. When every stderr line has that shape, the lens is `answered`, the command exits 0, the hits are kept, and the `note` says "could not read N files or folders; first: <path>: <error>" (a folder ripgrep cannot read counts as one; changed in review, 2026-10-17). Any other exit-2 error, such as `rg: error parsing glob ...`, means the search did not run as asked, so the lens is `failed` and the command exits 1. Both shapes were checked on ripgrep 15.1.0.
- **Timeout is 20 seconds.** The 20 seconds cover the file listing, the deny-list check of each listed path, and the search. A timeout before the search says that narrowing the text will not help; a timeout in the search says to narrow the text. It is a module constant. Tests lower it. A `# NOTE:` comment names the limit and the upgrade path: one constant; add a flag if a real repo needs more.
- **Bad input is bad use.** Empty text, text with a line break (`\n` or `\r`), text with a NUL byte, and a limit outside 1 to 200 all exit 2 (a tool error in MCP). ripgrep matches within one line and rejects `\n` itself with exit 2. Checking first gives a clear message instead of a ripgrep error.
- **No new Python dependency.** ripgrep is an external tool found on the PATH with `shutil.which`.

### High-Level Technical Design

The command and the tool call the same lens function. The lens builds the ripgrep arguments, runs ripgrep, reads its JSON lines, and returns the shared result. The command maps the result to an exit code. The tool returns the result through EP-05's explicit-result helper, or raises a tool error for bad use.

ripgrep outcomes map to lens status and exit code like this:

| ripgrep outcome | Lens status | Hits | Command exit | MCP tool |
|---|---|---|---|---|
| Not on the PATH | the lens cannot run (no result); `status` shows it unavailable | none | 2, message on stderr, stdout empty | tool error naming ripgrep |
| Exit 0 (matches) | `answered` | sorted, cut to `limit` | 0 | result |
| Exit 1 (no match) | `answered` | empty | 0 | result |
| Exit 2, and every stderr line is a per-file read error | `answered`, with the note "could not read N files or folders; first: <path>: <error>" | the matches it printed, sorted and cut | 0 | result |
| Exit 2 with any other error (for example a glob error) | `failed`, reason is the first stderr line, in sorted order, that is not a read error | any matches it printed are kept | 1 | result with `isError` true |
| Any other exit code, or output that is not ripgrep JSON | `failed`, reason says so | none | 1 | result with `isError` true |
| Still running at the timeout | `timeout`, reason names the seconds | none | 1 | result with `isError` true |

The JSON lines that matter have `"type": "match"`. Each has `data.path.text`, `data.lines.text`, `data.line_number`, and `data.submatches`. A path or line that is not valid UTF-8 uses `bytes` (base64) in place of `text`. The lens ignores the `begin`, `end`, and `summary` lines.

### Assumptions

- EP-03's walk module gives its deny list as gitignore-style patterns that ripgrep can take as globs, and a repo resolver that needs no index.
- EP-03's fixture helper copies `tests/fixtures/sample_repo/` to a temporary folder, makes it a git repo, and writes its run-time files, as the EP-03 plan lists them: the secret-shaped files with a fake secret, the binary file, the Latin-1 file, the symlink, a `.gitignore` that ignores `ignored_dir/`, and a file inside `ignored_dir/`. The committed fixture has a `vendor/` file and `Gemfile.lock`. The gitignored-file test below uses that `.gitignore` instead of writing its own.
- The shared text printer for hits, lens lines, and notes lives in `cli.py` (EP-04). `exact` reuses it.
- EP-05's server starts without an index. Its result helper returns one compact JSON text block and the same object as `structuredContent`. A failure the model can correct is that JSON with `isError`, `message`, and `next`. The MCP tools section of the INDEX is the contract. It superseded the earlier "no structured content" wording on 2026-10-23.
- EP-04's fake OpenRouter transport fixture builds an index offline for the one-session test.
- EP-04 starts the `lenses` list in the status report, in the INDEX status shape. This plan adds the `exact` entry.
- CI's ripgrep (the Ubuntu package, 14.x) prints the same JSON and the same stderr shapes as ripgrep 15.1.0. The JSON output has been stable since ripgrep 0.10.

---

## Implementation Units

### The ripgrep lens (F-17)

- **Goal.** One function that takes the repo root, the text, and the limit, and returns the shared result for the exact lens.
- **Requirements.** F-17 and its acceptance line. The EP-07 exact search story. Risk R8 in docs/PRD.md (no third matcher). The INDEX rules that a denied file is never opened and that no child process receives the key.
- **Dependencies.** EP-03 (the walk module and its deny list, the fixture helper), which is merged before this plan starts.
- **Files.** Create `src/converse_map/exact.py`. Modify `src/converse_map/walk.py` (git's excludes file and letter-case setting, added in review). Create `tests/test_exact.py`.
- **Approach.**
  - Find ripgrep with `shutil.which("rg")`. If it is missing, raise the same bad-use error the other commands use for exit 2. The message names ripgrep and says how to install it.
  - Check the input first: text not empty, no line break, no NUL byte, and a limit from 1 to 200.
  - Build the arguments from the decisions above. The exclusion globs come from the walk module's deny list, not from a second copy in this module. The exact-path exclusions come from one `rg --files` listing, checked with `walk.deny_match`.
  - Run ripgrep with the repo root as the working directory, no path argument, and the environment from EP-03's child-environment helper, which removes `OPENROUTER_API_KEY`. Paths come back relative, with no `./` prefix.
  - Map the outcome with the table above. Keep a short stderr tail (first line, at most 200 characters) as the reason for `failed`.
- **Execution note.** Start with the fake-ripgrep outcome tests. They pin the exit-code contract before the JSON reader grows.
- **Patterns to follow.** The shared result shape and exit codes in docs/plans/INDEX-phase-1.md. The bad-use error that EP-03 and EP-04 raise for exit 2.
- **Test scenarios** (`tests/test_exact.py`). Tests add files to the temporary copy of the fixture repo, so the shared fixture does not change. Tests that need a real ripgrep skip with the reason "ripgrep (rg) not installed".
  - Happy path, covers the F-17 acceptance line: a test file `lib/rates.rb` has `RATE_PATTERN = "a.b*(c)"` on line 2. Searching `a.b*(c)` returns one hit: path `lib/rates.rb`, start and end line 2, a snippet with that line, `found_by` `["exact"]`, and `truncated` false. The exact lens is `answered`, with no note. This also proves that regex characters match literally.
  - Case: `rate_pattern` returns no hits, because the search is case-sensitive.
  - Hidden tracked file: a test file `.rubocop.yml` holds `NeedleCop: true`. Searching `NeedleCop` returns path `.rubocop.yml`.
  - Text that starts with a dash: `--flag-like` matches the line that holds it, and ripgrep reports no error.
  - No match: a string that is nowhere returns empty hits, and the lens is `answered`.
  - Limit: a file with 30 matching lines and limit 20 returns 20 hits in line order, and the lens `note` says it shows the first 20 matches and names `--limit`. Limit 50 returns 30 hits and no note.
  - Order: matches in `b.rb` and `a.rb` come back with `a.rb` first, on every run.
  - Long line: a 5,000-character line with the match near character 4,000 gives a snippet of at most about 300 characters that contains the match, with `truncated` true.
  - Bad bytes: a file with Latin-1 bytes around the match returns a hit whose snippet holds a replacement character, and nothing crashes.
  - Denied files: the fake secret from the fixture `.env` returns no hits. The same secret in a test file `sub/.env.local` also returns no hits.
  - Deny list parity: for every pattern on EP-03's deny list, a test file that the pattern matches returns no hits. A string that exists only in the fixture's `vendor/` file returns no hits. A string that exists only in a test file under `.conv-map/` returns no hits. A string that exists only in `config/ſecrets.yml` (a long s) or `.htpaßwd` returns no hits, and neither path is among the files ripgrep would search.
  - Root-only folders: a test file `app/controllers/vendor/pay.rb` is found, while the root `vendor/` file is not. This proves the anchored `/vendor/` pattern.
  - Git internals: `repositoryformatversion`, which exists only in `.git/config`, returns no hits.
  - Gitignored file: a string that exists only in the file EP-03's helper writes inside `ignored_dir/` (which the helper's `.gitignore` ignores) returns no hits.
  - Parity with the walk: the files ripgrep would search, listed with `rg --files` and the lens's own file-selection arguments (the exact-path exclusions included), equal the walk's listed files minus the denied ones. The only allowed difference is a tracked file that `.gitignore` matches, which git lists and ripgrep skips. The files the index skips but ripgrep still lists (the binary file, the Latin-1 file, and `Gemfile.lock`) are in both lists. `rg --files` lists the binary file, and the search skips its content as binary.
  - No key for ripgrep: with `OPENROUTER_API_KEY=sk-test-sentinel` set in the test, a fake `rg` script logs whether the variable reached it. It did not.
  - Failure, fake ripgrep: a test script named `rg`, first on the PATH, writes "rg: error parsing glob '!{bad': unclosed alternate group" to stderr and exits 2. The lens is `failed`, the reason holds "error parsing glob", and there are no hits.
  - Partial coverage, fake ripgrep: the script prints one valid match line, writes "rg: secret.txt: Permission denied (os error 13)" to stderr, and exits 2. The lens is `answered`, the hit is kept, and the note says "could not read 1 file or folder; first: secret.txt: Permission denied".
  - Mixed errors, fake ripgrep: the script prints one match, one read-error line, and one glob-error line, and exits 2. The lens is `failed`, because not every line is a read error, and the hit is kept.
  - Timeout, fake ripgrep: the script sleeps 5 seconds while the timeout is lowered to 0.5 seconds. The lens is `timeout`, and the reason names the seconds.
  - Unreadable output, fake ripgrep: the script prints text that is not JSON and exits 0. The lens is `failed` with a reason about ripgrep output.
  - Missing ripgrep: with the lookup patched to find nothing, the lens raises the bad-use error, and the message names ripgrep.
  - Bad input: empty text, text with `\n`, text with a NUL byte, limit 0, and limit 201 each raise the bad-use error with a message that names the problem and the allowed range.
- **Verification.** Each outcome row in the table has a passing test. The denied-file, `vendor/`, `.git/`, and `.conv-map/` tests show no hits.

### The exact command, the status entry, and CI (F-17)

- **Goal.** `conv-map exact TEXT [--repo PATH] [--limit N] [--json]` runs the lens, prints the result, and exits with the right code. `conv-map status` says whether the exact lens can be asked. CI installs ripgrep.
- **Requirements.** F-17 story (no index needed). EP-07 story (a missing ripgrep is not a crash and not an empty success). Hard rules 8 and 9. The INDEX text output rule and status shape.
- **Dependencies.** The ripgrep lens (F-17). The shared text printer in `cli.py` (EP-04).
- **Files.** Modify `src/converse_map/cli.py`. Modify `src/converse_map/index.py`, where EP-03's status report lives. Modify `.github/workflows/test.yml`. Modify `README.md`. Extend `tests/test_exact.py`.
- **Approach.**
  - Reuse `--repo` resolution from EP-03. It must not open or require the index.
  - `--json` prints one JSON object. Text mode follows the INDEX text output rule through the shared printer: a lens that did not answer, and any note, print first, one line each; then each hit prints `path:line` with its snippet indented by two spaces; zero hits print `no hits`.
  - Exit codes follow the table above and the INDEX. Exit 2 messages go to stderr as `conv-map: <message>`, and stdout stays empty. Exit 1 still prints the result.
  - The `lenses` list in the status report gains an `exact` entry: `available` true with `command` set to the resolved ripgrep path, or `available` false with a `reason` (for example "ripgrep (rg) not found on the PATH"). `status` still exits 0 and never runs ripgrep.
  - CI: this pull request adds `apt-get install ripgrep` to the workflow EP-03 created, because this is the first pull request that uses ripgrep.
  - README gains the "Exact search" section in the place the INDEX sets. It says: the command and its flags; literal and case-sensitive; the whole repo; hidden files included but not `.git/`; that ripgrep sees the files git lists, except tracked files that match an ignore rule and files inside submodules; what it never searches (the files on the Map deny list, gitignored files, and files ripgrep detects as binary, meaning a NUL in the first block); that the deny list, not binary detection, is the secrecy guard; that it needs ripgrep and needs no index and no key; and the exit codes.
- **Patterns to follow.** The `search` command from EP-04, for argument names, output layout, and exit handling.
- **Test scenarios** (`tests/test_exact.py`).
  - `conv-map exact "a.b*(c)" --repo <tmp repo> --json` exits 0, and stdout is one JSON object with the `lib/rates.rb` line 2 hit and an `answered` exact lens.
  - Text mode prints `lib/rates.rb:2` and then the matched line, indented by two spaces. No lens line prints, because the lens answered with no note.
  - The 30-line file with `--limit 20` prints the note line first, then 20 hits.
  - No match: exit 0, and the text is `no hits`.
  - Partial coverage (fake ripgrep with one read error): exit 0, and the note line prints before the hit.
  - No index and no key: with `OPENROUTER_API_KEY` removed from the environment and no `.conv-map/` folder, the command exits 0 with the hit, and no `.conv-map/` folder appears afterward.
  - Missing ripgrep (lookup patched): exit 2, stderr is `conv-map: ` plus a message that names ripgrep, and stdout is empty.
  - Fake ripgrep glob error: exit 1, and the text output starts with the line `exact failed: ` plus the reason, before any hit.
  - Fake ripgrep timeout: exit 1, and the lens is `timeout`.
  - Not a git repo: a plain temporary folder exits 2 with EP-03's message.
  - Bad input: `conv-map exact ""` exits 2. `--limit 500` exits 2, and the message names the range 1 to 200.
  - `conv-map status --json` shows the exact entry as `available` true with a `command` path when ripgrep is found, and as `available` false with the reason when the lookup is patched. Both exit 0.
- **Verification.** The command behaves as the table says. CI runs the ripgrep tests instead of skipping them. The README section matches the behavior.

### The exact MCP tool (F-17)

- **Goal.** The MCP server offers `exact` with the arguments `text` and `limit` (default 20, allowed 1 to 200). Its text block holds the same JSON as `conv-map exact --json`.
- **Requirements.** F-17 story (the same MCP server). F-17 acceptance (the tool reports that it did not run). EP-07 done-when, meaning and exact parts. The INDEX MCP tool rules.
- **Dependencies.** The ripgrep lens (F-17). EP-05's server, its tool registration, its explicit-result helper, and its bad-use to tool-error mapping.
- **Files.** Modify `src/converse_map/server.py`. Modify `README.md` (the tool list under "Use from an agent"). Extend `tests/test_exact.py`. Move the shared `anyio_backend` fixture to `tests/conftest.py`.
- **Approach.**
  - Register `exact` the same way EP-05 registers `search`, including the optional `repo` argument. The tool calls the lens function with the repo for that call and returns the result through the result helper: one compact JSON text block and the same object as `structuredContent`.
  - A `failed` or `timeout` lens (exit 1 on the command) returns the full result with `isError` true, so the hits and the reason stay visible.
  - Bad input and a missing ripgrep raise the bad-use error, which EP-05 turns into a tool error. Its text contains the command's message word for word.
  - Annotations: read-only, not destructive, idempotent, and not open-world. The description says the tool finds a literal, case-sensitive string with ripgrep, states the default limit 20 and the range 1 to 200, and names what it never searches.
- **Patterns to follow.** EP-05's `search` tool and its parity test.
- **Test scenarios** (`tests/test_exact.py`, using the in-memory MCP client).
  - Parity: calling `exact` with `a.b*(c)` returns a text block whose parsed JSON equals the `conv-map exact --json` output for the same repo and arguments. The text block has no indentation, and `structuredContent` is that same object.
  - Missing ripgrep: the call returns an error result. Its `message` equals the command's stderr line without the `conv-map: ` prefix, and it names ripgrep. `next` says what to do. A `status` call on the same session still works afterward.
  - Fake ripgrep glob error: the call returns the full result with `isError` true, and the parsed JSON holds the `failed` lens and its reason.
  - Partial coverage: the call returns a normal result (`isError` false) with the hit and the note.
  - No index: on a server started for a repo with no index, `exact` answers with the hit.
  - One session, two lenses: build the index through EP-04's fake OpenRouter transport, then call `search` and `exact` on the same session. Both answer. This covers the meaning and exact parts of the EP-07 done-when line.
  - Bad arguments: `limit` 0 returns a tool error, and its message, with the prefixes stripped, equals the command's message.
  - Annotations: `list_tools` shows `exact` as read-only, not destructive, idempotent, and not open-world, and its description names the default limit and the range.
- **Verification.** An agent can call `exact` and `search` on one server. The tool and the command agree.

---

## Verification Contract

| Gate | Command or check | Passes when |
|---|---|---|
| Local suite | `uv run pytest` | All tests pass with no `OPENROUTER_API_KEY` and no network. With ripgrep installed, the ripgrep tests run instead of skipping. |
| This lens | `uv run pytest tests/test_exact.py` | Every outcome row in the table has a passing test. |
| CI | The GitHub Actions run on the pull request | The ripgrep tests run and pass. None report the ripgrep skip, because this pull request adds ripgrep to the workflow. |
| Smoke | `conv-map exact "def " --repo <a real repo>` | Hits print in path order. The exit code is 0. |
| Review gate | `/ce-code-review`, then `/ie-review`, then `/cubic-loop` in local mode, on the pull request head | Findings are fixed or answered, as AGENTS.md says. |

---

## Definition of Done

- A known string in the fixture returns its file and line through the command and through the MCP tool.
- A missing ripgrep gives exit 2 with a named reason in the command, a tool error in MCP, and an unavailable entry in `status`. It never gives an empty success.
- A per-file read error keeps the hits and says so in the note, with exit 0. Any other ripgrep error gives `failed`, a timeout gives `timeout`, and both give exit 1 and an error-marked result over MCP.
- The fake secret, every deny-list pattern, `.git/`, `.conv-map/`, and gitignored files never appear in a hit. A source folder named `vendor/` below the root is still searched.
- ripgrep never receives `OPENROUTER_API_KEY`.
- Exact search works with no index and no key, and it writes nothing in the target repo.
- CI installs ripgrep, and the ripgrep tests run there.
- The README documents `exact`, its flags, what it reads, what it skips, and its exit codes.
- No new Python dependency. No second copy of the deny list. No code left from abandoned attempts.

---

## Open Questions

- **Tracked files that match an ignore rule.** (Deferred, not blocking.) Git lists a tracked file even when `.gitignore` or the global git ignore file matches it. ripgrep skips it. The decision text, the README, and the parity test all name this gap. Revisit if a question misses such a file.

---

## Risks and Dependencies

| Risk | Mitigation |
|---|---|
| The walk module's matcher and ripgrep's globs disagree on a pattern, and a denied file becomes searchable. | The deny-list parity test runs every pattern on EP-03's list through ripgrep. The parity test compares ripgrep's file list with the walk's list. The secret and `vendor/` tests check the output directly. |
| An unreadable file anywhere in the repo makes ripgrep exit 2. | When every stderr line is a per-file read error, the lens answers with the hits and a note that names the unreadable files. Only another error fails the lens. |
| ripgrep's JSON, options, or stderr shapes change in a future version. | The tests pin the fields and shapes in use. CI runs a real ripgrep. |
| A common string in a large repo produces a lot of output before the lens trims it. | A per-file cap of `limit + 1` and the 20-second timeout bound it. Streaming is deferred. |

---

## Sources and Research

- ripgrep 15.1.0 on this machine, checked in scratch git repos on 2026-09-28:
  - `--hidden` alone searches `.git/config`, and `--glob '!.git/'` stops that. The lens uses `!.git`, which also skips the `.git` file of a worktree or a submodule.
  - Exclusion globs follow gitignore rules. A pattern with a slash inside it is anchored (`!config/master.key` excludes only the root path). A bare folder name (`!node_modules/`, `!.bundle/`) excludes it at any depth. A leading slash anchors a folder to the root: `!/vendor/` excludes `vendor/lib/v.rb` and keeps `app/controllers/vendor/pay.rb`. The first scratch check used patterns close to EP-03's list; the implementation test runs EP-03's actual list.
  - A file whose first block holds a NUL is skipped as binary during a directory walk.
  - Exit 1 means no match.
  - An unreadable file gives exit 2 with the stderr line `rg: <path>: Permission denied (os error 13)`, while the other matches still print. A bad glob gives exit 2 with `rg: error parsing glob '...': ...`, which has no OS error code.
  - A `\n` in the pattern gives exit 2 with "the literal \"\\n\" is not allowed in a regex".
  - `-e` accepts text that starts with a dash.
  - With no path argument, ripgrep searches stdin when stdin is a pipe, such as the MCP server's protocol channel. So the lens runs ripgrep with stdin closed (found while building, 2026-10-17).
  - `--no-ignore-messages` keeps ripgrep from printing a bad line of an ignore file, which can sit in a denied folder, as a warning that would fail the lens or reach its reason (found in review, 2026-10-17).
  - `--iglob` folds neither a long s (`ſecrets.yml`) nor a sharp s (`.htpaßwd`) onto the deny patterns, so the exact-path exclusions cover both (checked 2026-10-17).
  - `--no-config`, `--no-ignore-dot`, and `--no-ignore-parent` exist.
- docs/PRD.md: F-6, F-17, the data table in section 5, and risk R8.
- docs/EPICS.md: EP-07 stories, done-when, out of scope, and depends-on.
- docs/CONTEXT.md, the "Exact text" lens: "We call ripgrep. We do not write a second scanner."
- docs/plans/INDEX-phase-1.md: shared decisions for commands, MCP tools, the result shape, the status shape, text output, exit codes, the deny list, secrets, and tests.
