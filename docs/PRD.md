# Converse Insights Map: Product Requirements

**Status:** Draft v1.11. 2026-12-02
**Owner:** David Teren
**Repo:** private `github.com/davidteren/converse-map`
**Command name:** `conv-map`

---

## 1. Overview

**What.** Map is the context layer for agent work in a repo. An agent asks where something lives and gets a file and a line range. It can look by meaning, by exact text, and, when a language server is installed, by symbol. Later, the same tool can run checks and keep a note of what failed.

**Why.** The expensive miss happens before the pull request. An early stage turns a vague task into a plan, then into code, then into a review. If that stage never saw the real code, Mutineer and the GitHub review bots find the hole last. Map exists so those early steps can see the repo the way Augment does today, without sending that job to Augment.

**How.** A local MCP server answers questions about one checkout. Meaning search uses a SQLite index and an embedding API. Exact search calls ripgrep. Symbol search talks to a language server when one is present. A team can later run that index on a stronger machine and refresh it when a branch is merged. The laptop still calls MCP. Checks such as Mutineer stay a second stage. They produce findings. They do not replace the context.

**Name.** Map. Decided 2026-09-27. It is one part of the workflow, not the workflow. Mutineer stays the Ruby gem that changes code one line at a time. Map may run that gem later as one check. It does not absorb it.

**The destination.** The finished product is one call. An agent uses it while planning, while changing code, and while reviewing. The call returns the place in the code, who uses it, what else moves, and the requirement when a person provided one. The picture is [docs/CONTEXT.md](CONTEXT.md). The features in this file are slices of that call. Do not build a lens that this file has not scheduled.

**The loop around this repo.** Map is the context layer for a modern agentic lifecycle. It is not one method, and it is not blind to the methods David already uses. Compound Engineering is one lifecycle. Spec-driven development is another. Any other software lifecycle in the agentic era counts the same way.

**Two harnesses.** An agent brings an internal harness. That harness is its reasoning, the skills it ships with, and the workflows it offers. A new model version can change that behaviour. Map does not own that harness, and it does not try to freeze it.

The harness a team defines is external. The team writes a few skills. Each skill has one job, and the engineer points it at one input. Many agents, checks, and sub-skills run under those few names. The engineer recalls the names and the next step. The engineer does not have to learn the machinery. As that harness improves, more of it stays in the background.

**Compound Engineering, as one external harness.** A vague task that starts at the plan step is sent to brainstorm first. Brainstorm produces a full plan. The work step follows. Review then runs code review, intent review, and Cubic. A pull request comes after that. Those skills stay outside this repo. They call Map when they need the repo.

**Spec-driven development, as another external harness.** The working example is the `ablefy-sdd` plugin in the private repo `elopage/ablefy_stack`. The engineer calls five skills. The plugin names are `sdd-brainstorm`, `sdd-spec`, `sdd-implement-epic`, `sdd-verify-epic`, and `sdd-init-docs`. The short names `brainstorm`, `spec`, `implement-epic`, `verify-epic`, and `init-docs` still mean the same commands.

| Skill | When you call it | What you point it at |
|---|---|---|
| Brainstorm | There is no PRD yet | A roadmap epic already in the repo |
| Spec | A PRD exists | The PRD file, such as `specs/prd-<identifier>.md` |
| Implement epic | The technical spec exists | The epic identifier |
| Verify epic | You want an independent check | The epic identifier |
| Init docs | The written domain context is stale | One domain, such as payments |

Brainstorm turns that epic into a PRD by asking the user, in rounds, until the PRD is about 90 percent trustworthy. It does not treat the PRD as ready under that bar. A blocking question keeps it under the bar. A requirement from the epic that is not yet in the PRD keeps it under the bar. Spec turns the PRD into a technical plan grounded in the real code. It stops when no PRD exists. It asks technical questions until it is about 90 percent ready, and it does not report that score while a requirement is unmapped. That read of the real code is the job Map is for.

Implement epic builds the change, including review and verification. Verify epic checks the result against the plan and the intended behaviour. It reports. It does not fix. Init docs refreshes one domain page from the current code. It is support. It is not a delivery stage.

In that Ablefy harness today, product often writes the PRD, and the engineer starts at spec. Brainstorm stays available when that PRD does not exist yet. A Jira ticket alone does not start brainstorm. Compound Engineering and intent review run inside spec and implement epic there. The engineer does not type those names on that path. Another team may point a skill at a different source. The rule that stays is the same: one skill, one input, and the machinery stays underneath.

**Shift left.** Findings from Mutineer, and from review agents on the pull request, in CI, and in the build, should improve an earlier stage of the external harness. That stage may be planning, work, or review, in whichever lifecycle is in use. The aim is to catch the miss sooner, and to depend less on the pull request over time. The pull request still exists. A person applies the skill change through a review. The skill does not rewrite itself. A model release can still change the internal harness. That change is outside this plan. Writing those skills is out of this repository. Storing a finding against a file, so a skill can read it, is in scope later (F-20).

**The Augment bar.** Map is not the replacement for Augment context retrieval until a written comparison says it is equal or better. The comparison uses the same questions, on the same repo, against Augment and against Map. The first set is on Miela, and the right file for each question is written down before either tool is run. For each question record three things: whether the right place is in the top results, how long the answer took once the index already exists, and how many tokens of snippet were handed back. Map must hit at least as many questions as Augment. On the questions both hit, it must not return more tokens for a weaker answer. The query must not be slower than Augment. The first full index build is not part of the timing. Do not point the planning skills at Map, and do not drop Augment, until that record is in this repo and the bar is met (F-21).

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

- **Not the lifecycle.** Compound Engineering, spec-driven development, and any other agentic lifecycle keep their own skills. This repo does not edit those skills.
- **Not the agent's internal harness.** Reasoning, built-in skills, and vendor workflows can change when a model changes. This repo does not pin them.
- **Not Mutineer.** Do not reimplement mutation testing here.
- **Not a chat over the repo.** A chat model does not create the vectors.
- **Not an embedded IDE.** Symbol lookup uses a language server. The destination still wants the facts an IDE already has. See [docs/CONTEXT.md](CONTEXT.md). Do not embed IntelliJ until a feature in this file says so. RubyMine still knows more about Rails when it is open.
- **Not an application database.** Do not put vectors in the database of the app you are indexing.
- **Not Postgres in the first build.** One SQLite file is the local store. The shared machine may use another store later, and only if SQLite cannot serve readers.
- **Not outside documents in the build.** The first build reads the target repo only. When a person provides a ticket or a requirements file, the destination call can use it. See [docs/CONTEXT.md](CONTEXT.md). Do not collect mail, tickets, or wikis until a feature in this file says so.
- **Not a product with accounts.** A shared index is a machine the team already runs. No billing, no sign-in system.
- **Not a public repo yet.** This GitHub repo stays private until David says otherwise.

---

## 3. Who it is for

David, on his Mac, working in git repos with coding agents. The first target is a Ruby repo such as Miela. The same MCP shape must work for a team later: the index runs on a stronger machine, and each laptop calls it.

The release track (F-23 to F-27) prepares Map for a second kind of user: a developer who installs it on their own machine. It adds no accounts.

The first build is still one user and one checkout. Do not add accounts. The threat model for the local file is a person who already has a shell. The shared machine, when it exists, must not expose the index on the public internet.

---

## 4. Features

**Release track** features (F-23 to F-27) make the built lenses easy to install, compare, and use. They add no lens. **P0** is the context layer, the first build. **P1** is the local gate and the finding notes. **P2** is the shared machine and the extras. v1.1 flipped this on 2026-09-27: context comes before the gate, because the early stages need the repo before the pull request exists.

### F-1. Check runner (P1)

A command `conv-map` in a target repo runs the configured checks and finishes with one result.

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

Lint and tests are commands from the config. Map runs them and keeps their exit codes.

**Story.** As David, I set the lint command and the test command once, and Map runs them.

**Acceptance.** A non-zero child exit fails the run. The report shows the command. Map does not hide a failure inside a success.

### F-5. Mutineer check (P1)

When the Mutineer gem is available, Map runs it as a check. When it is missing, the check is skipped and the report says it did not run.

**Story.** As David, I see whether the tests would catch a one-line change, without installing Mutineer inside Map.

**Acceptance.** A surviving mutant fails this check. A missing gem does not fail the run and does not count as a pass. Map does not vendor Mutineer.

### F-6. Walk and ignore (P0)

The indexer walks the target repo and skips dependencies, build output, secrets, and the index itself.

**Story.** As David, I index the repo without indexing `vendor`, `.env`, or the index directory.

**Acceptance.** Ignored paths are listed in the docs and covered by a test. A secret file is not read into the index or the report.

### F-7. Chunking (P0)

Code is split on the syntax tree, one chunk per class or method, with the path and the name in the text. Markdown is split on headings, with the heading path kept.

**Story.** As David, a question about one method does not return an entire file, and a question about a plan finds the right section.

**Acceptance.** A Ruby method and a Markdown section each become their own chunk. A huge Markdown file is not one vector.

### F-8. SQLite index (P0)

Chunks, file hashes, and vectors live in one SQLite file under `.conv-map/` in the target repo. That directory is gitignored by Map's own ignore rules, and the target repo is expected to ignore it too.

**Story.** As David, I can delete one folder and rebuild. The index never goes into the app's Postgres.

**Acceptance.** The file is created only under `.conv-map/`. A second run re-embeds only files whose hash changed.

### F-9. Embeddings (P0)

Vectors come from OpenRouter, or from a team endpoint when F-27 names one. The model is `voyageai/voyage-code-4`, its OpenRouter id. The model name is stored in the index. F-27 (a team embedding endpoint) lets a team name another model. A different model means a full rebuild, not a mix of vectors.

**Story.** As David, I pay for embeddings with one API key, and I can see which model built the index.

**Acceptance.** No key: the index command exits 2 and does not write a partial index. With a team endpoint (F-27), the team token takes the place of the key. The key is read from the environment and never printed. Chat completions are not used to embed.

### F-10. Hybrid search (P0)

Search uses vectors and keyword search, then merges the two lists.

**Story.** As David, a vague question and an exact name can both find the right lines.

**Acceptance.** The command returns path, start line, end line, and a snippet. Keyword-only and vector-only results can both appear.

### F-11. MCP server (P0)

A local MCP server exposes index, search, and status over stdio.

**Story.** As an agent, I call search instead of guessing which file to open.

**Acceptance.** The tools match the command. Status reports the model name and the time of the last index. Each tool takes an optional repo path and otherwise uses the repo the server started with. The index tool can build the first index and can resume a stopped build. A rebuild runs only when the call confirms it. Results and errors are JSON an agent can follow, and an index result includes tokens and cost.

### F-12. Plan against the repo (P2, extended)

Given a spec file, Map lists the code and docs that spec is likely to touch.

**Story.** As David, I check a spec before the agent writes code, and I see the files it should have read.

**Acceptance.** The output is the same shape as search: path, lines, snippet. It does not edit the spec.

### F-13. Rerank (P2, extended)

After hybrid search, a rerank step keeps the best few hits.

**Story.** As David, the first hits are the ones I would open, not merely the nearest vectors.

**Acceptance.** Rerank is optional. Search still works when the rerank key or model is absent, and the report says rerank was skipped.

### F-14. GitHub Action (P2, extended)

The same gate runs in GitHub on a pull request.

**Story.** As David, the check on the pull request is the check I already ran locally.

**Acceptance.** The action fails the job when Map exits 1. It does not need the embedding key for the Phase 1 checks.

### F-15. More checks (P2, extended)

New checks are added as commands in the config, not as a rewrite of the runner.

**Story.** As David, I add a formatter or a security scanner without changing Map's core.

**Acceptance.** A documented config entry is enough for a new shell check.

### F-16. Timeout (P1)

Every child check has a timeout. A hung test fails the check. It does not hang the run forever.

**Story.** As David, a stuck Mutineer run ends with a failure I can see.

**Acceptance.** The timeout is in the config. The default is finite. The report says the check timed out.

### F-17. Exact search (P0)

Exact text search is a tool next to meaning search. Map calls ripgrep. It does not write its own scanner.

**Story.** As an agent, I can find a method name or a string without waiting for the index, and I can do it from the same MCP server.

**Acceptance.** A known string in a fixture returns the file and the line. If ripgrep is missing, the tool reports that it did not run.

### F-18. Symbol lookup (P0)

When a language server is installed for the repo, Map can ask where a symbol is defined and where it is referenced.

**Story.** As an agent, I get the same kind of answer the editor's completion service gives, without opening IntelliJ.

**Acceptance.** A fixture with a language server returns the definition line. With no language server, the tool is skipped and the report says so. Map does not claim Rails route or callback facts that only RubyMine can see.

### F-19. Shared index, refreshed on merge (P2)

A stronger machine holds the index for a named branch. Local tools call it over MCP. When that branch moves, the index updates.

**Story.** As a team, we do not each rebuild the index, and the context matches the branch we merged.

**Acceptance.** A push to the watched branch refreshes only the changed files. The service is not open to the public internet. The laptop can still use a local file when the shared machine is absent.

### F-20. Findings tied to a file (P1, extended)

A failed check or a saved review note can be stored against a path and a line, so the next early stage can read what was already caught.

**Story.** As David, a mutant that survived, or a review comment I choose to keep from a pull request, from CI, or from the build, shows up the next time an agent plans or reviews work in that area.

**Acceptance.** A finding has a path, a source (Mutineer or a review note), and a short text. Map does not edit the skills of the lifecycle. A person, or a skill outside this repo, reads the findings. That skill may belong to Compound Engineering, to spec-driven development, or to another agentic lifecycle.

### F-21. The Augment comparison (P0)

A fixed set of questions is run against Augment context retrieval and against Map. The result is written down in this repo.

**Story.** As David, I can see whether Map is actually as good as Augment before I stop using Augment.

**Acceptance.** The question list, the expected files, and the results are committed. Results cover hit or miss, query time after the index exists, and tokens returned. The bar in the overview is the pass rule. A build that has not run this comparison is not the Augment replacement.

### F-22. Code and docs side by side (P2, extended)

Search can return code hits and doc hits as two groups, so the agent can compare what the code does with what the docs say.

**Story.** As David, I ask how part of the repo works. The agent shows where code and docs disagree. I decide the intended behaviour, so the agent knows which side to fix.

**Acceptance.** One search option, the same in the command line and MCP, returns two groups: code, and the Markdown docs in the repo. Each group keeps the hit shape. An empty group says so. Without the option, search returns one list. Map does not judge which side is right, and calls no model to compare.

### F-23. Install in one step (release track)

Map installs with one command, with no checkout. A second command checks the machine and connects an agent. A container image gives the same commands on a machine with no Python.

**Story.** As a developer who is new to Map, I install it, connect my agent, and get a first answer without reading the whole README.

**Acceptance.** One documented command installs `conv-map` from a package source. One command reports what is missing: git, ripgrep, the key, and the index. It never prints the key. One command registers the MCP server with a named client, or prints the exact line when it cannot. A container image runs `index`, `search`, `exact`, and `serve` on a mounted repo, and the files it writes belong to the user. The key never lands in a config file or in an image. The one exception: Docker keeps the key in a container's own config while that container exists, and `docker inspect` shows it. The wrapper passes the key by name and always removes the container with `--rm`. The key is never in the image, the Dockerfile, or a Compose file. The README says that `docker inspect` shows the key, and that the native install suits a shared or server machine better. The F-27 team token follows the same exception. Nothing goes to a public registry until David says so.

### F-24. The public comparison (release track)

A page shows how Map differs from Augment context retrieval and from other code-context tools, with measured numbers that anyone can run again.

**Story.** As a developer who is choosing a context tool, I see what each tool does, what it costs, what leaves my machine, and how each one scored on the same questions.

**Acceptance.** A feature table and a benchmark record are committed. The benchmark uses a public repo, so the questions and the expected files can be published. Each number names the tool version, the date, and the command that produced it. A loss for Map is shown the same way as a win. A tool that was not run says "not run", never a guess. No private repo's paths or code appear. The page does not say that Map replaces Augment until the F-21 record meets the bar.

### F-25. The project site (release track)

A small website presents Map: what it is, how to install it, how it works, and the comparison.

**Story.** As a developer who hears about Map, I understand it in one screen and can install it from the page.

**Acceptance.** The site builds from files in this repo and deploys with one workflow. It takes the install line (F-23) and the numbers (F-24) from the same source files as the README, not from a copy. It works on a phone, with a keyboard, and in light and dark mode. It goes live only when David says the content can be public.

### F-26. Setup and usage skills (release track)

Agent skills install Map, connect it, and teach an agent when to use each lens.

**Story.** As a developer, I ask my agent to set up Map, and it does the steps and checks them. Later the agent picks meaning search, exact search, or symbol lookup without my help.

**Acceptance.** One skill sets Map up and proves the connection with `status`. One skill tells the agent which lens answers which question, and what to do when the index is missing or needs a rebuild. The setup skill starts a first index through the `index` tool only after the person says yes in that session, and only after it states the cost. A rebuild also needs the confirm word. No skill starts a first index or a rebuild on its own initiative, because each sends code to OpenRouter and costs money. The skills are Map's own. They do not edit the skills of a lifecycle. They install in one step in Claude Code, and other agents can read them as plain files.

### F-27. A team embedding endpoint (release track)

Map can send its embedding calls to an endpoint that a team runs, with a token that the team gives out. Examples are a company gateway in front of OpenRouter, or a gateway in front of a cloud provider such as AWS Bedrock.

**Story.** As a developer in a team, I point Map at the company's embedding endpoint and token, so I do not need my own OpenRouter key.

**Acceptance.** With no new setting, Map calls OpenRouter with `OPENROUTER_API_KEY` and `voyageai/voyage-code-4`, as it does today. One setting names the endpoint URL, one names the model, and one names the environment variable that holds the token. The endpoint speaks the OpenAI embeddings format. All three settings are environment variables, never a config file (both decided on 2026-12-02). The model setting applies only with an endpoint, so plain OpenRouter keeps `voyageai/voyage-code-4`. The token stays in the environment (shared decision 3 in docs/plans/INDEX-release.md). It gets the same care as `OPENROUTER_API_KEY`: it is never printed, logged, committed, or passed to a child process. An endpoint with no model, an endpoint with no token setting, or a token variable that is not set, stops the run with exit 2 and names the missing setting. Map refuses an endpoint URL that holds a user name, a password, or a query string, because the index and `conv-map doctor` show the URL. `OPENROUTER_API_KEY` is never sent to a team endpoint. Map sends the OpenRouter-only provider field only to OpenRouter. `conv-map doctor` and the README say that this no-retention routing does not apply to a team endpoint, and that the team's gateway owns that choice. The index records the endpoint and the model. An index built before F-27 has no endpoint recorded, and Map reads that as OpenRouter, so it needs no rebuild. An index run or a search with a different endpoint or model stops, names both values, and says to rebuild, because vectors from two models do not match and a gateway can reuse one model name for two models. `conv-map doctor` reports the endpoint and whether the token variable is set, never the token. A message that says the code goes to OpenRouter names the endpoint in use instead. An index result reports the cost as "unknown" when the endpoint does not report it (shared decision 5). The README section "What leaves the machine" names the team endpoint as a place where code can go. `conv-map setup` and the container of F-23 pass the settings and the token variable by name to each client entry. Tests use a local fake endpoint, never a real one. The README names a gateway as supported only after a run against it is recorded.

---

## 5. Data

| Source | Where | Format | Refresh |
|---|---|---|---|
| Target repo files | The repo Map was pointed at | Source and Markdown | Re-embed when the file hash changes |
| Check commands | Config in that repo | Text commands | Read on every run |
| Mutineer | Installed gem, not this repo | Its own CLI | Run when the check is on and the gem exists |
| Embeddings | OpenRouter HTTPS API, or a team endpoint (F-27) | Vectors for `voyageai/voyage-code-4`, or for the model that F-27 names | Only for chunks whose file changed |
| Exact search | ripgrep on the target repo | Matching lines | Live. No index. |
| Symbols | A language server for that repo, if installed | Definition and references | Live. No index. |
| Index | `.conv-map/` inside the target repo, or a shared machine later | SQLite first | Re-embed when the file hash changes. On a shared machine, also when the watched branch moves. |
| API key | Environment variable `OPENROUTER_API_KEY`, or the F-27 team token variable | Secret | Never written to the index, the report, or git |
| Findings | Local store next to the index, later | Path, source, short text | Written when a check fails or a note is saved |

The first build needs the key for a real index. The default test suite stubs that call and passes with no key and no network. Exact search does not need the key.

---

## 6. Constraints

1. Python 3.12 or newer. Do not start a Rails app in this repo.
2. The runner shells out. It does not import the target app.
3. Do not modify the target repo's source. Allowed writes: `.conv-map/`, and a config file only when the user asked to write it.
4. One embedding model per index. Record the name. Refuse to search an index built with another model.
5. Do not send the repo to a chat model to "summarize it into an index."
6. Do not log or commit secrets. Tests use a fake embedding response.
7. Mutineer remains `github.com/davidteren/mutineer`. Link to it. Do not copy it.
8. If code and these docs disagree, update the docs in the same commit.

---

## 7. Risks and open questions

| Id | Risk or question | What we will do |
|---|---|---|
| R1 | `voyageai/voyage-code-4` quality claims come from the vendor. | Ignore the vendor claim. The Augment bar (F-21) is the only pass rule. |
| R2 | Syntax chunks miss Rails magic such as callbacks and `send`. | Say so in search results' limits. Do not claim the index replaces the IDE. |
| R3 | Mutineer can be slow. | Timeout (F-16). A later story may limit it to the diff. Not in Phase 1. |
| R4 | Enterprise hosting is undecided. | Do not build accounts or a server. |
| R5 | The 2025 code is a trap. | Do not port FAISS, Torch, or the Qodo loader. |
| R6 | A language server is thinner than RubyMine. | Say what symbol lookup cannot see. Do not block the index on it. |
| R7 | A shared index can leak a private repo. | Bind it to the team network. No public port. No accounts in this plan. |
| R8 | Fuzzy match is only a maybe. | Exact search (F-17) and keyword-plus-vector search (F-10) are the plan. Do not add a third matcher until David asks. |

---

## 8. Changelog

- **v1.11, 2026-12-02.** David asked for a team embedding endpoint (F-27): a team's own URL and token in place of a personal OpenRouter key. OpenRouter stays the default. David also accepted that Docker keeps the key in a container's own config while that container exists (F-23), with `--rm` and the key passed by name. For F-27 he chose the OpenAI embeddings format first, and settings in environment variables only.
- **v1.10, 2026-11-10.** David allowed the MCP `index` tool to start a first index and a rebuild, as pull request #48 built it. An agent starts one only when the person asked for it in that session. A rebuild needs the confirm word `rebuild`. The tool result reports the tokens and the cost. The old rule said that only a person in a terminal starts one. F-26 (Setup and usage skills) follows the new rule.
- **v1.9, 2026-11-10.** David asked for a release track: install in one step (F-23), the public comparison (F-24), the project site (F-25), and setup and usage skills (F-26). The repo stays private until David says otherwise. Each publish step waits for his word. The GitHub repo was renamed from `code_grasp` to `converse-map` on 2026-11-10.
- **v1.8, 2026-11-09.** Renamed from CodeGrasp to Converse Insights Map, part of the Converse Insights family. The package is `converse-map`. The command, the MCP server, and the index folder are `conv-map`.
- **v1.7, 2026-11-09.** Map is code first. Docs in the repo are searched too, and search does not judge whether they agree with the code. F-22 returns code and docs as two groups, so the agent can compare them.
- **v1.6, 2026-09-29.** The embedding model is named by its OpenRouter id, `voyageai/voyage-code-4`, in every doc (F-9).
- **v1.5, 2026-09-27.** The destination is one context call, written in [docs/CONTEXT.md](CONTEXT.md). Code facts, side effects, and provided business requirements belong in that one packet. The build order does not change.
- **v1.4, 2026-09-27.** Two harnesses. The internal one ships with the agent and can change with a model. The external one is a few skills a team defines. The spec-driven example is Ablefy's five skills, with a PRD treated as ready only around 90 percent confidence.
- **v1.3, 2026-09-27.** The loop is not one method. Compound Engineering, spec-driven development, and other agentic lifecycles all use Map the same way. Late findings should improve an earlier stage of that lifecycle. Fuzzy match stays undecided (R8).
- **v1.2, 2026-09-27.** Map does not replace Augment until a same-question comparison shows equal or better hits, query time, and tokens returned (F-21).
- **v1.1, 2026-09-27.** Map is the context layer inside a larger loop, not the loop. First build is meaning search, exact search, and symbol lookup. The gate moves to the second build. A shared index, refreshed on merge, is later.
- **v1, 2026-09-27.** First plan after the private restart. Replaces the parked local-model attempt.
