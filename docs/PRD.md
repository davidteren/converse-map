# CodeGrasp: Product Requirements

**Status:** Draft v1. 2026-09-27
**Owner:** David Teren
**Repo:** private `github.com/davidteren/code_grasp`
**Command name:** `codegrasp`

---

## 1. Overview

**What.** CodeGrasp is a local tool you add to a repo. While you plan, it shows which code and which docs in that repo the work touches. When the agent is done, it runs the checks you trust and reports one pass or one fail.

**Why.** Agents write code from a thin picture of the repo, and a green test suite can still miss a one-line mistake. The search and the proof are separate tools today. CodeGrasp puts both on the machine that has the repo, and keeps them out of the application database.

**How.** A command reads a config file in the target repo. Phase 1 runs shell checks: lint, tests, and Mutineer when that gem is installed. Phase 2 builds a SQLite index of the code and the Markdown in the repo, using an embedding API, and serves search to an agent over MCP. Phase 3 runs the same gate in GitHub and can check a spec against the index.

**Name.** CodeGrasp. Decided 2026-09-27. It is not Mutineer. Mutineer stays the Ruby gem that changes code one line at a time and asks if the tests notice. CodeGrasp runs that gem as one check.

**Prior attempt.** In 2025 this repo held an alpha command that loaded the Qodo embedding model on the Mac. Whole files were embedded. The model needed a large GPU, and the info command crashed on Apple Silicon. That work was parked. It is not a base to extend. The branch `archive/2025-qodo-local-model` keeps it. The new design uses an embedding API and splits code by syntax.

---

## 2. Goals and non-goals

### Goals

- G1. One command, in the target repo, that exits pass or fail.
- G2. The same report for a person and for an agent.
- G3. Mutineer, lint, and tests are checks. Each one is either run or clearly skipped. None is faked.
- G4. A local index of the code and the docs that already live in the repo.
- G5. A plain question returns a file path, a line range, and a short snippet.
- G6. An agent can call that search without pasting the repo into the prompt.
- G7. The index updates when files change. It does not rebuild the world for a one-line edit.

### Non-goals

- **Not Mutineer.** Do not reimplement mutation testing here.
- **Not a chat over the repo.** A chat model does not create the vectors.
- **Not Grep, and not an IDE.** Exact names and call chains stay with search and the editor.
- **Not an application database.** Do not put vectors in the database of the app you are checking.
- **Not Postgres in the first versions.** One SQLite file is the store.
- **Not other people's documents.** Only files in the target repo. Mail, tickets, and wikis wait.
- **Not a hosted product yet.** No accounts, no billing, no multi-user server.
- **Not a public repo yet.** This GitHub repo stays private until David says otherwise.

---

## 3. Who it is for

David, on his Mac, working in git repos with coding agents. The first target is a Ruby repo that already uses Mutineer, such as Miela. The command must also run in a repo that has no Mutineer, and say so.

One user. One machine. The threat model is a person who already has a shell on that machine. Do not add accounts.

---

## 4. Features

**P0** means Phase 1 is not useful without it. **P1** is the index. **P2** is later. Extended items came from the design pass, not from a second product.

### F-1. Check runner (P0)

A command `codegrasp` in a target repo runs the configured checks and finishes with one result.

**Story.** As David, I run one command after an agent edits the repo, and I see pass or fail.

**Acceptance.** Exit 0 when every required check passes. Exit 1 when a check fails. Exit 2 when the config or the invocation is wrong. A failed check does not look like a skip.

### F-2. Report (P0)

The run prints a short text report and can print JSON.

**Story.** As an agent, I read which check failed, the command it ran, and the tail of its output.

**Acceptance.** Text is the default. `--json` is one object a script can parse. The report names each check: pass, fail, or skip, plus the reason for a skip.

### F-3. Config file (P0)

The target repo may contain a config file that lists checks and their commands. A missing file uses safe defaults: no network, and no check that pretends to have run.

**Story.** As David, I commit the check list with the repo so every agent runs the same gate.

**Acceptance.** A broken config exits 2 and names the problem. Defaults do not call the network.

### F-4. Lint and test checks (P0)

Lint and tests are commands from the config. CodeGrasp runs them and keeps their exit codes.

**Story.** As David, I set the lint command and the test command once, and CodeGrasp runs them.

**Acceptance.** A non-zero child exit fails the run. The report shows the command. CodeGrasp does not hide a failure inside a success.

### F-5. Mutineer check (P0)

When the Mutineer gem is available, CodeGrasp runs it as a check. When it is missing, the check is skipped and the report says it did not run.

**Story.** As David, I see whether the tests would catch a one-line change, without installing Mutineer inside CodeGrasp.

**Acceptance.** A surviving mutant fails this check. A missing gem does not fail the run and does not count as a pass. CodeGrasp does not vendor Mutineer.

### F-6. Walk and ignore (P1)

The indexer walks the target repo and skips dependencies, build output, secrets, and the index itself.

**Story.** As David, I index the repo without indexing `vendor`, `.env`, or the index directory.

**Acceptance.** Ignored paths are listed in the docs and covered by a test. A secret file is not read into the index or the report.

### F-7. Chunking (P1)

Code is split on the syntax tree, one chunk per class or method, with the path and the name in the text. Markdown is split on headings, with the heading path kept.

**Story.** As David, a question about one method does not return an entire file, and a question about a plan finds the right section.

**Acceptance.** A Ruby method and a Markdown section each become their own chunk. A huge Markdown file is not one vector.

### F-8. SQLite index (P1)

Chunks, file hashes, and vectors live in one SQLite file under `.codegrasp/` in the target repo. That directory is gitignored by CodeGrasp's own ignore rules, and the target repo is expected to ignore it too.

**Story.** As David, I can delete one folder and rebuild. The index never goes into the app's Postgres.

**Acceptance.** The file is created only under `.codegrasp/`. A second run re-embeds only files whose hash changed.

### F-9. Embeddings (P1)

Vectors come from OpenRouter. The default model is `voyage-code-4`. The model name is stored in the index. A different model means a full rebuild, not a mix of vectors.

**Story.** As David, I pay for embeddings with one API key, and I can see which model built the index.

**Acceptance.** No key: the index command exits 2 and does not write a partial index. The key is read from the environment and never printed. Chat completions are not used to embed.

### F-10. Hybrid search (P1)

Search uses vectors and keyword search, then merges the two lists.

**Story.** As David, a vague question and an exact name can both find the right lines.

**Acceptance.** The command returns path, start line, end line, and a snippet. Keyword-only and vector-only results can both appear.

### F-11. MCP server (P1)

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

### F-16. Timeout (P0)

Every child check has a timeout. A hung test fails the check. It does not hang the run forever.

**Story.** As David, a stuck Mutineer run ends with a failure I can see.

**Acceptance.** The timeout is in the config. The default is finite. The report says the check timed out.

---

## 5. Data

| Source | Where | Format | Refresh |
|---|---|---|---|
| Target repo files | The repo CodeGrasp was pointed at | Source and Markdown | Re-embed when the file hash changes |
| Check commands | Config in that repo | Text commands | Read on every run |
| Mutineer | Installed gem, not this repo | Its own CLI | Run when the check is on and the gem exists |
| Embeddings | OpenRouter HTTPS API | Vectors for `voyage-code-4` | Only for chunks whose file changed |
| Index | `.codegrasp/` inside the target repo | SQLite | Local file. Delete to rebuild |
| API key | Environment variable `OPENROUTER_API_KEY` | Secret | Never written to the index, the report, or git |

Phase 1 uses no network and no key. Phase 2 requires the key only for the index and for search queries, because a query is embedded too.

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
| R1 | `voyage-code-4` quality claims come from the vendor. | Keep the model pinned, and judge it later on questions whose answers we already know. |
| R2 | Syntax chunks miss Rails magic such as callbacks and `send`. | Say so in search results' limits. Do not claim the index replaces the IDE. |
| R3 | Mutineer can be slow. | Timeout (F-16). A later story may limit it to the diff. Not in Phase 1. |
| R4 | Enterprise hosting is undecided. | Do not build accounts or a server. |
| R5 | The 2025 code is a trap. | Do not port FAISS, Torch, or the Qodo loader. |

---

## 8. Changelog

- **v1, 2026-09-27.** First plan after the private restart. Replaces the parked local-model attempt.
