# CodeGrasp: Product Requirements

**Status:** Draft v1.1. 2026-09-27
**Owner:** David Teren
**Repo:** private `github.com/davidteren/code_grasp`
**Command name:** `codegrasp`

---

## 1. Overview

**What.** CodeGrasp is the context layer for agent work in a repo. An agent asks where something lives and gets a file and a line range. It can look by meaning, by exact text, and, when a language server is installed, by symbol. Later, the same tool can run checks and keep a note of what failed.

**Why.** The expensive miss happens before the pull request. A vague task becomes a plan, then code, then a review. If the plan never saw the real code, Mutineer and the GitHub review bots find the hole last. CodeGrasp exists so the early steps can see the repo the way Augment does today, without sending that job to Augment.

**How.** A local MCP server answers questions about one checkout. Meaning search uses a SQLite index and an embedding API. Exact search calls ripgrep. Symbol search talks to a language server when one is present. A team can later run that index on a stronger machine and refresh it when a branch is merged. The laptop still calls MCP. Checks such as Mutineer stay a second stage. They produce findings. They do not replace the context.

**Name.** CodeGrasp. Decided 2026-09-27. It is one part of the workflow, not the workflow. Mutineer stays the Ruby gem that changes code one line at a time. CodeGrasp may run that gem later as one check. It does not absorb it.

**The loop around this repo.** David already moves a vague task through a fixed sequence: brainstorm, then a plan, then the work, then review (intent review, code review, and Cubic), then a pull request. CodeGrasp does not replace those skills. It is what they call when they need the repo. The shift-left goal is to teach the early skills from what the late checks find, so the next plan does not repeat the miss. Writing those skills is out of this repository. Storing a finding against a file, so a skill can read it, is in scope later (F-20).

**The Augment bar.** CodeGrasp is not the replacement for Augment context retrieval until a written comparison says it is equal or better. The comparison uses the same questions, on the same repo, against Augment and against CodeGrasp. The first set is on Miela, and the right file for each question is written down before either tool is run. For each question record three things: whether the right place is in the top results, how long the answer took once the index already exists, and how many tokens of snippet were handed back. CodeGrasp must hit at least as many questions as Augment. On the questions both hit, it must not return more tokens for a weaker answer. The query must not be slower than Augment. The first full index build is not part of the timing. Do not point the planning skills at CodeGrasp, and do not drop Augment, until that record is in this repo and the bar is met (F-21).

**Prior attempt.** In 2025 this repo held an alpha command that loaded the Qodo embedding model on the Mac. Whole files were embedded. The model needed a large GPU, and the info command crashed on Apple Silicon. That work was parked. It is not a base to extend. The branch `archive/2025-qodo-local-model` keeps it. The new design uses an embedding API and splits code by syntax.

---

## 2. Goals and non-goals

### Goals

- G1. Replace Augment for "where is this handled" on one repo, through MCP, only after the Augment bar is met.
- G2. Offer three lookups: meaning, exact text, and symbols. Each one is skipped honestly when it cannot run.
- G3. A plain question returns a file path, a line range, and a short snippet.
- G4. The index updates when files change. It does not rebuild the world for a one-line edit.
- G5. A team machine can hold the index for a branch and refresh it when that branch moves. Laptops call MCP. They do not each rebuild the world.
- G6. Later, one command runs lint, tests, and Mutineer, and records a finding against a path. A missing check is a skip, never a fake pass.

### Non-goals

- **Not the planning workflow.** Brainstorm, plan, work, and review stay in their own skills. This repo does not edit those skills.
- **Not Mutineer.** Do not reimplement mutation testing here.
- **Not a chat over the repo.** A chat model does not create the vectors.
- **Not IntelliJ.** Symbol lookup uses a language server. It does not embed an IDE. RubyMine still knows more about Rails when it is open.
- **Not an application database.** Do not put vectors in the database of the app you are indexing.
- **Not Postgres in the first build.** One SQLite file is the local store. The shared machine may use another store later, and only if SQLite cannot serve readers.
- **Not other people's documents.** Only files in the target repo. Mail, tickets, and wikis wait.
- **Not a product with accounts.** A shared index is a machine the team already runs. No billing, no sign-in system.
- **Not a public repo yet.** This GitHub repo stays private until David says otherwise.

---

## 3. Who it is for

David, on his Mac, working in git repos with coding agents. The first target is a Ruby repo such as Miela. The same MCP shape must work for a team later: the index runs on a stronger machine, and each laptop calls it.

The first build is still one user and one checkout. Do not add accounts. The threat model for the local file is a person who already has a shell. The shared machine, when it exists, must not expose the index on the public internet.

---

## 4. Features

**P0** is the context layer, the first build. **P1** is the local gate and the finding notes. **P2** is the shared machine and the extras. v1.1 flipped this on 2026-09-27: context comes before the gate, because the early stages need the repo before the pull request exists.

### F-1. Check runner (P1)

A command `codegrasp` in a target repo runs the configured checks and finishes with one result.

**Story.** As David, I run one command after an agent edits the repo, and I see pass or fail.

**Acceptance.** Exit 0 when every required check passes. Exit 1 when a check fails. Exit 2 when the config or the invocation is wrong. A failed check does not look like a skip.

### F-2. Report (P1)

The run prints a short text report and can print JSON.

**Story.** As an agent, I read which check failed, the command it ran, and the tail of its output.

**Acceptance.** Text is the default. `--json` is one object a script can parse. The report names each check: pass, fail, or skip, plus the reason for a skip.

### F-3. Config file (P1)

The target repo may contain a config file that lists checks and their commands. A missing file uses safe defaults: no network, and no check that pretends to have run.

**Story.** As David, I commit the check list with the repo so every agent runs the same gate.

**Acceptance.** A broken config exits 2 and names the problem. Defaults do not call the network.

### F-4. Lint and test checks (P1)

Lint and tests are commands from the config. CodeGrasp runs them and keeps their exit codes.

**Story.** As David, I set the lint command and the test command once, and CodeGrasp runs them.

**Acceptance.** A non-zero child exit fails the run. The report shows the command. CodeGrasp does not hide a failure inside a success.

### F-5. Mutineer check (P1)

When the Mutineer gem is available, CodeGrasp runs it as a check. When it is missing, the check is skipped and the report says it did not run.

**Story.** As David, I see whether the tests would catch a one-line change, without installing Mutineer inside CodeGrasp.

**Acceptance.** A surviving mutant fails this check. A missing gem does not fail the run and does not count as a pass. CodeGrasp does not vendor Mutineer.

### F-6. Walk and ignore (P0)

The indexer walks the target repo and skips dependencies, build output, secrets, and the index itself.

**Story.** As David, I index the repo without indexing `vendor`, `.env`, or the index directory.

**Acceptance.** Ignored paths are listed in the docs and covered by a test. A secret file is not read into the index or the report.

### F-7. Chunking (P0)

Code is split on the syntax tree, one chunk per class or method, with the path and the name in the text. Markdown is split on headings, with the heading path kept.

**Story.** As David, a question about one method does not return an entire file, and a question about a plan finds the right section.

**Acceptance.** A Ruby method and a Markdown section each become their own chunk. A huge Markdown file is not one vector.

### F-8. SQLite index (P0)

Chunks, file hashes, and vectors live in one SQLite file under `.codegrasp/` in the target repo. That directory is gitignored by CodeGrasp's own ignore rules, and the target repo is expected to ignore it too.

**Story.** As David, I can delete one folder and rebuild. The index never goes into the app's Postgres.

**Acceptance.** The file is created only under `.codegrasp/`. A second run re-embeds only files whose hash changed.

### F-9. Embeddings (P0)

Vectors come from OpenRouter. The default model is `voyage-code-4`. The model name is stored in the index. A different model means a full rebuild, not a mix of vectors.

**Story.** As David, I pay for embeddings with one API key, and I can see which model built the index.

**Acceptance.** No key: the index command exits 2 and does not write a partial index. The key is read from the environment and never printed. Chat completions are not used to embed.

### F-10. Hybrid search (P0)

Search uses vectors and keyword search, then merges the two lists.

**Story.** As David, a vague question and an exact name can both find the right lines.

**Acceptance.** The command returns path, start line, end line, and a snippet. Keyword-only and vector-only results can both appear.

### F-11. MCP server (P0)

A local MCP server exposes index, search, and status over stdio.

**Story.** As an agent, I call search instead of guessing which file to open.

**Acceptance.** The tools match the command. Status reports the model name and the time of the last index.

### F-12. Plan against the repo (P2, extended)

Given a spec file, CodeGrasp lists the code and docs that spec is likely to touch.

**Story.** As David, I check a spec before the agent writes code, and I see the files it should have read.

**Acceptance.** The output is the same shape as search: path, lines, snippet. It does not edit the spec.

### F-13. Rerank (P2, extended)

After hybrid search, a rerank step keeps the best few hits.

**Story.** As David, the first hits are the ones I would open, not merely the nearest vectors.

**Acceptance.** Rerank is optional. Search still works when the rerank key or model is absent, and the report says rerank was skipped.

### F-14. GitHub Action (P2, extended)

The same gate runs in GitHub on a pull request.

**Story.** As David, the check on the pull request is the check I already ran locally.

**Acceptance.** The action fails the job when CodeGrasp exits 1. It does not need the embedding key for the Phase 1 checks.

### F-15. More checks (P2, extended)

New checks are added as commands in the config, not as a rewrite of the runner.

**Story.** As David, I add a formatter or a security scanner without changing CodeGrasp's core.

**Acceptance.** A documented config entry is enough for a new shell check.

### F-16. Timeout (P1)

Every child check has a timeout. A hung test fails the check. It does not hang the run forever.

**Story.** As David, a stuck Mutineer run ends with a failure I can see.

**Acceptance.** The timeout is in the config. The default is finite. The report says the check timed out.

### F-17. Exact search (P0)

Exact text search is a tool next to meaning search. CodeGrasp calls ripgrep. It does not write its own scanner.

**Story.** As an agent, I can find a method name or a string without waiting for the index, and I can do it from the same MCP server.

**Acceptance.** A known string in a fixture returns the file and the line. If ripgrep is missing, the tool reports that it did not run.

### F-18. Symbol lookup (P0)

When a language server is installed for the repo, CodeGrasp can ask where a symbol is defined and where it is referenced.

**Story.** As an agent, I get the same kind of answer the editor's completion service gives, without opening IntelliJ.

**Acceptance.** A fixture with a language server returns the definition line. With no language server, the tool is skipped and the report says so. CodeGrasp does not claim Rails route or callback facts that only RubyMine can see.

### F-19. Shared index, refreshed on merge (P2)

A stronger machine holds the index for a named branch. Local tools call it over MCP. When that branch moves, the index updates.

**Story.** As a team, we do not each rebuild the index, and the context matches the branch we merged.

**Acceptance.** A push to the watched branch refreshes only the changed files. The service is not open to the public internet. The laptop can still use a local file when the shared machine is absent.

### F-20. Findings tied to a file (P1, extended)

A failed check or a saved review note can be stored against a path and a line, so the next planning pass can read what was already caught.

**Story.** As David, a mutant that survived, or a review comment I choose to keep, shows up the next time an agent plans work in that area.

**Acceptance.** A finding has a path, a source (Mutineer or a review note), and a short text. CodeGrasp does not edit the brainstorm, plan, or review skills. A person, or a skill outside this repo, reads the findings.

### F-21. The Augment comparison (P0)

A fixed set of questions is run against Augment context retrieval and against CodeGrasp. The result is written down in this repo.

**Story.** As David, I can see whether CodeGrasp is actually as good as Augment before I stop using Augment.

**Acceptance.** The question list, the expected files, and the results are committed. Results cover hit or miss, query time after the index exists, and tokens returned. The bar in the overview is the pass rule. A build that has not run this comparison is not the Augment replacement.

---

## 5. Data

| Source | Where | Format | Refresh |
|---|---|---|---|
| Target repo files | The repo CodeGrasp was pointed at | Source and Markdown | Re-embed when the file hash changes |
| Check commands | Config in that repo | Text commands | Read on every run |
| Mutineer | Installed gem, not this repo | Its own CLI | Run when the check is on and the gem exists |
| Embeddings | OpenRouter HTTPS API | Vectors for `voyage-code-4` | Only for chunks whose file changed |
| Exact search | ripgrep on the target repo | Matching lines | Live. No index. |
| Symbols | A language server for that repo, if installed | Definition and references | Live. No index. |
| Index | `.codegrasp/` inside the target repo, or a shared machine later | SQLite first | Re-embed when the file hash changes. On a shared machine, also when the watched branch moves. |
| API key | Environment variable `OPENROUTER_API_KEY` | Secret | Never written to the index, the report, or git |
| Findings | Local store next to the index, later | Path, source, short text | Written when a check fails or a note is saved |

The first build needs the key for a real index. The default test suite stubs that call and passes with no key and no network. Exact search does not need the key.

---

## 6. Constraints

1. Python 3.12 or newer. Do not start a Rails app in this repo.
2. The runner shells out. It does not import the target app.
3. Do not modify the target repo's source. Allowed writes: `.codegrasp/`, and a config file only when the user asked to write it.
4. One embedding model per index. Record the name. Refuse to search an index built with another model.
5. Do not send the repo to a chat model to "summarize it into an index."
6. Do not log or commit secrets. Tests use a fake embedding response.
7. Mutineer remains `github.com/davidteren/mutineer`. Link to it. Do not copy it.
8. If code and these docs disagree, update the docs in the same commit.

---

## 7. Risks and open questions

| Id | Risk or question | What we will do |
|---|---|---|
| R1 | `voyage-code-4` quality claims come from the vendor. | Ignore the vendor claim. The Augment bar (F-21) is the only pass rule. |
| R2 | Syntax chunks miss Rails magic such as callbacks and `send`. | Say so in search results' limits. Do not claim the index replaces the IDE. |
| R3 | Mutineer can be slow. | Timeout (F-16). A later story may limit it to the diff. Not in Phase 1. |
| R4 | Enterprise hosting is undecided. | Do not build accounts or a server. |
| R5 | The 2025 code is a trap. | Do not port FAISS, Torch, or the Qodo loader. |
| R6 | A language server is thinner than RubyMine. | Say what symbol lookup cannot see. Do not block the index on it. |
| R7 | A shared index can leak a private repo. | Bind it to the team network. No public port. No accounts in this plan. |

---

## 8. Changelog

- **v1.2, 2026-09-27.** CodeGrasp does not replace Augment until a same-question comparison shows equal or better hits, query time, and tokens returned (F-21).
- **v1.1, 2026-09-27.** CodeGrasp is the context layer inside a larger loop, not the loop. First build is meaning search, exact search, and symbol lookup. The gate moves to the second build. A shared index, refreshed on merge, is later.
- **v1, 2026-09-27.** First plan after the private restart. Replaces the parked local-model attempt.
