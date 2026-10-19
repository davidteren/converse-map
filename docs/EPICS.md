# CodeGrasp: Epics

Each epic opens in plain language. Story sizes are S, M, or L. Feature ids point at `docs/PRD.md`.

---

## EP-01. A command that can pass or fail

**What.** CodeGrasp becomes a command you can run. It reads a config, runs nothing from the network, and ends with a report and an exit code.

**Why.** Every later check needs one runner. Without it, lint, tests, and Mutineer stay as separate habits.

**How.** A config reader, a runner with timeouts, and a text plus JSON report. Tests use fake child processes, not a real repo's suite.

**Features.** F-1, F-2, F-3, F-16

**Stories.**

| Size | Story |
|---|---|
| S | Add the check command to the package EP-03 created. An empty check list exits 0. |
| S | Read the config file. A missing file uses defaults. A broken file exits 2 and names the error. The file lives outside `.codegrasp/`: git ignores that folder, and a tracked file inside it makes CodeGrasp refuse the repo. |
| M | Run configured checks in order. Each child has a timeout. |
| S | Print the text report and the JSON report. |
| S | Map results to exit codes: 0 pass, 1 failed check, 2 bad use or bad config. |

**Depends on.** EP-03, which creates the Python package and the test run.

**Done when.** A test invokes the command with fake checks and asserts pass, fail, skip, and timeout.

**Out of scope.** Real lint, Mutineer, and the index.

---

## EP-02. Lint, tests, and Mutineer

**What.** The command runs the checks David already trusts, and it tells the truth when Mutineer is not installed.

**Why.** The first useful day is a gate after an agent edits a Ruby repo. Search can wait.

**How.** Config entries hold the lint command and the test command. Mutineer is detected on the machine and run, or skipped with an explicit reason.

**Features.** F-4, F-5, F-20

**Stories.**

| Size | Story |
|---|---|
| M | Run the lint command from config and keep its exit code. |
| M | Run the test command from config and keep its exit code. |
| M | Run Mutineer when the gem is on the path. Skip with a clear line when it is not. |
| S | A fixture repo in the tests proves that a failing child fails the CodeGrasp run. |
| M | Store a finding with a path, a source, and a short text. Do not write any skill file. (F-20) |

**Depends on.** EP-01

**Done when.** A fixture with a failing check makes `codegrasp` exit 1, and a fixture without Mutineer exits 0 with a skip, not a pass, for that check.

**Out of scope.** Installing Mutineer, copying its source, or choosing mutants.

---

## EP-03. The local index

**What.** CodeGrasp reads the target repo and stores chunks in a SQLite file that is not part of the app.

**Why.** Search is only as good as the pieces it stores. Whole-file vectors were a reason the 2025 attempt failed.

**How.** Walk the tree, skip secrets and dependencies, split Markdown on headings, split code with a syntax tree, and store a hash per file.

**Features.** F-6, F-7, F-8

**Stories.**

| Size | Story |
|---|---|
| M | Walk the repo with the ignore list, including `.env` and `.codegrasp/`. |
| M | Split Markdown on headings and keep the heading path. |
| L | Split code on the syntax tree, with path and symbol name in the chunk. |
| M | Store chunks and file hashes in SQLite under `.codegrasp/`. |
| S | A second run rewrites only files whose hash changed. |

**Depends on.** Nothing. EP-03 creates the Python package and the test run.

**Done when.** A fixture repo produces one chunk per method and per Markdown section, and a one-line edit does not rebuild the other files.

**Out of scope.** Calling OpenRouter. Chunks can exist before they have vectors.

---

## EP-04. Search

**What.** CodeGrasp turns chunks into vectors and answers a question with files and line ranges.

**Why.** This is the planning half: the agent asks where the work lives instead of opening files at random.

**How.** Embed through OpenRouter with `voyageai/voyage-code-4`. Store the model name. Search with keywords and vectors, then merge.

**Features.** F-9, F-10, F-21

**Stories.**

| Size | Story |
|---|---|
| M | Embed chunks through OpenRouter. Tests stub the HTTP call. |
| S | Record the model name and refuse to mix two models in one file. |
| S | If the API key is missing, exit 2 and do not leave a half-written index. |
| M | Keyword search over the same SQLite file. |
| M | Merge keyword hits and vector hits. Return path, lines, and snippet. |
| M | Run the same questions against Augment and CodeGrasp. Commit the hits, the query times, and the tokens returned (F-21). |

**Depends on.** EP-03

**Done when.** A stubbed embedding test returns a known fixture line for a plain question, and a missing key does not create the index.

**Out of scope.** Rerank. MCP. A live call in the default test run.

---

## EP-05. The agent connection

**What.** An agent calls the same index and search without a person copying snippets.

**Why.** The command is for David. The agents that edit the repo need the same answers.

**How.** A local MCP server on standard input, with three tools: index, search, and status.

**Features.** F-11

**Stories.**

| Size | Story |
|---|---|
| M | Serve index, search, and status over stdio MCP. |
| S | Document the install line for Claude and for Grok. |

**Depends on.** EP-04

**Done when.** A test client calls search and gets the same hits as the command.

**Out of scope.** A remote server. Accounts.

---

## EP-06. After the local gate works

**What.** The gate shows up on a pull request, search can rerank, and a spec can be checked against the index.

**Why.** Local proof is the product. GitHub and a spec check are the same product in two more places, not a new one.

**How.** A GitHub Action runs the Phase 1 command. Rerank is optional. A spec file is a query, not an editor.

**Features.** F-12, F-13, F-14, F-15

**Stories.**

| Size | Story |
|---|---|
| M | Add a GitHub Action that fails the job when CodeGrasp exits 1. |
| M | Optional rerank of the top hits, skipped cleanly when it is not configured. |
| M | Given a spec file, list the code and docs it is likely to touch. |
| S | Document how to add another shell check in the config only. |

**Depends on.** EP-02 for the action. EP-05 for the spec check and rerank.

**Done when.** The action runs the local checks without an embedding key, and a spec query returns paths and lines.

**Out of scope.** Hosting, billing, and documents that are not in the repo. Editing the skills of a lifecycle, whether that is Compound Engineering, spec-driven development, or another agentic lifecycle.

---

## EP-07. Exact text and symbols

**What.** The same server that answers by meaning can also answer by exact text, and by symbol when a language server is installed.

**Why.** Meaning search is weak at a precise name. An editor already answers "where is this defined" through a language service. Agents need both, and they should not have to open IntelliJ to get the basic answer.

**How.** Exact search runs ripgrep. Symbol search talks to the language server for the repo. A missing tool is a skip.

**Features.** F-17, F-18

**Stories.**

| Size | Story |
|---|---|
| M | Exact search over a fixture repo, returning file and line. |
| S | A missing ripgrep is a skip, not a crash and not an empty success. |
| M | Ask a language server for a definition and for references. |
| S | With no language server, skip and say so. Document that Rails-only facts stay with RubyMine. |

**Depends on.** EP-05, so the tools sit on the same MCP server. Exact search can be built beside EP-04 if the server is not ready, but it ships with the server.

**Done when.** One MCP session can answer a meaning question, an exact string, and, when a language server is present, a definition.

**Out of scope.** Rebuilding IntelliJ. Indexing exact search. Exact search stays live.

---

## EP-08. A shared index for a branch

**What.** A stronger machine holds the index. Laptops call it. The index updates when the watched branch changes.

**Why.** A team should not each pay to rebuild the same repo, and an agent on a laptop should see the branch that was just merged.

**How.** The same index and MCP, running where the checkout lives. A refresh runs on the changed files after the branch moves. The port is not public.

**Features.** F-19

**Stories.**

| Size | Story |
|---|---|
| M | Run the MCP server against a checkout that is not the laptop's only copy. |
| M | Refresh changed files when the watched branch moves. |
| S | Document how a laptop points at the shared server, and how it falls back to a local file. |

**Depends on.** EP-04 and EP-05

**Done when.** A merge to the watched branch updates the index, and a laptop search sees the new lines without a local rebuild.

**Out of scope.** Accounts, billing, and a public URL.

---

## EP-09. Review tool value (Phase 4, proposed)

**What.** Count what each review tool posts on a pull request, classify it, and report its value and its noise.

**Why.** Several review tools run on the same work. Keeping, tuning, or dropping one needs numbers, not a one-off audit.

**How.** Read review comments from GitHub, read-only. Store one row per finding. Classify severity, category, and outcome. Report per tool and per pair of tools.

**Features.** F-22, F-23, F-24

**Stories.**

| Size | Story |
|---|---|
| M | Collect findings from cubic, Qodo, Devin, and Copilot for a range, from recorded responses in tests. |
| M | Map each tool's severity label, then a rubric, and parse outcomes from replies. |
| S | Check cited fix commits against the pull request. |
| M | Report per tool, and compare two tools on the pull requests where both ran. |

**Depends on.** F-20, for the finding store.

**Done when.** A fixture range gives the expected rows, classes, and report numbers, with no network.

**Out of scope.** A dashboard. Deciding which tool to drop.

---

## EP-10. Shift-left retrospective (Phase 4, proposed)

**What.** Say which earlier harness stage could have caught each finding, and suggest the change.

**Why.** The PRD's shift-left aim needs a list of which repeat findings are rules the harness should hold.

**How.** Map a category to a candidate stage. Use CodeGrasp's own search to check whether the repo already covers it. Print a suggestion with evidence.

**Features.** F-25, F-26

**Stories.**

| Size | Story |
|---|---|
| M | Assign a stage to each finding, and mark the classes already covered, with the covering file. |
| S | Report counts by class and stage, including "covered but still caught". |
| M | Print a suggested change, with evidence, for each uncovered class. Write nothing in the target repo. |

**Depends on.** EP-09. Phase 1 search (F-10, F-17).

**Done when.** A fixture repo with one covered rule and one gap gives one note and one suggestion, and git status stays clean.

**Out of scope.** Editing a skill or an instruction file.

---

## EP-11. Production feedback (Phase 4, proposed)

**What.** Pull errors and performance incidents from APM and exception trackers, link each to the change that likely caused it, and measure what an earlier stage could have caught.

**Why.** Incidents are the misses that got past every review. They are the real test of shift-left.

**How.** One adapter interface. AppSignal first, then Sentry and Honeybadger. Link an incident by revision and stack frame to a commit and a pull request. Report by stage.

**Features.** F-27, F-28, F-29

**Stories.**

| Size | Story |
|---|---|
| M | Define the adapter interface and the record, with contract tests and a fake adapter. |
| M | Build the AppSignal adapter on recorded responses. |
| M | Build the Sentry and Honeybadger adapters on the same contract tests. |
| M | Link an incident to a commit and a pull request, or say `unknown`. |
| S | Report production shift-left by stage, with reverts and incidents as the guardrail. |

**Depends on.** EP-09 for the review side. EP-10 for the stage table.

**Done when.** A fixture incident links to a known bad commit, and the report counts it under the right stage.

**Out of scope.** Alerting, paging, a listening webhook service, and writing back to a tracker.

---

## Coverage

Every feature has one primary epic.

| Feature | Epic |
|---|---|
| F-1 Check runner | EP-01 |
| F-2 Report | EP-01 |
| F-3 Config file | EP-01 |
| F-4 Lint and test | EP-02 |
| F-5 Mutineer check | EP-02 |
| F-6 Walk and ignore | EP-03 |
| F-7 Chunking | EP-03 |
| F-8 SQLite index | EP-03 |
| F-9 Embeddings | EP-04 |
| F-10 Hybrid search | EP-04 |
| F-11 MCP server | EP-05 |
| F-12 Plan against the repo | EP-06 |
| F-13 Rerank | EP-06 |
| F-14 GitHub Action | EP-06 |
| F-15 More checks | EP-06 |
| F-16 Timeout | EP-01 |
| F-17 Exact search | EP-07 |
| F-18 Symbol lookup | EP-07 |
| F-19 Shared index | EP-08 |
| F-20 Findings tied to a file | EP-02 |
| F-21 The Augment comparison | EP-04 |
| F-22 Review findings collected (proposed) | EP-09 |
| F-23 Finding classification (proposed) | EP-09 |
| F-24 Review tool report (proposed) | EP-09 |
| F-25 Shift-left retrospective (proposed) | EP-10 |
| F-26 Harness change suggestions (proposed) | EP-10 |
| F-27 Incident source adapters (proposed) | EP-11 |
| F-28 Incident linked to a change (proposed) | EP-11 |
| F-29 Production shift-left measure (proposed) | EP-11 |
