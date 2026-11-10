---
title: F-24 The public comparison - Plan
type: feat
date: 2026-11-10
origin: docs/PRD.md
artifact_contract: ce-unified-plan/v1
artifact_readiness: implementation-ready
product_contract_source: legacy-requirements
execution: code
---

# F-24 The public comparison - Plan

## Goal Capsule

- **Objective.** A developer who chooses a context tool reads one page. The page shows what each tool does, what it costs, and what leaves the machine. It also shows how each tool scored on the same public questions. Anyone can run the benchmark again from this repo. This is F-24 (the public comparison) in EP-09 (release and adoption).
- **Authority.** AGENTS.md first. Then docs/PRD.md and docs/EPICS.md. Then the shared decisions in docs/plans/INDEX-release.md. Then the F-21 (the Augment comparison) plan, for the rules that this plan reuses. Then this plan. When two disagree, the higher one wins, and the lower one changes in the same commit. This plan does not override the F-21 plan. The first unit below writes each change into that plan and into both indexes. David approved that on 2026-11-10.
- **Execution profile.** Three parts. Each part is one pull request. The parts are "F-24 table, harness, and page", "F-24 question set", and "F-24 run and record". The first part needs no other feature. It can start now. David answered its two gating questions on 2026-11-10: part two of F-21 (the Augment comparison) uses this harness, and the folder is `benchmark/`. The second part holds the public question set on its own branch. David approves it and does not merge it yet. The third part holds the run and the record. It waits for F-18 (symbol lookup), for the F-21 record, and for the other rows under "Decisions for David".
- **Stop and ask David when:**
  - a tool on the run list has terms that are not cleared;
  - a run would cost clearly more than the planning estimate in this plan;
  - an expected file cannot be confirmed at the pinned commit;
  - a tool's answers cannot be read fairly;
  - a result tempts a change to Map before the record is committed;
  - a run that completed must be thrown away;
  - a step would send a repo that is not public to another party;
  - or a step would make anything public.
- **Tail.** The review gate in AGENTS.md runs on each pull request head. David merges. This plan publishes nothing. The page and the record stay in the private repo until David says the repo can be public (shared decision 1). No pull request of this plan sets a version, because none changes what a user installs (shared decision 10).

---

## Product Contract

### Summary

F-24 adds two artifacts and the tool that makes them.

The first artifact is a feature table, with one row for each tool. It has eight columns:

- what the tool does
- its lenses
- where its index lives
- what leaves the machine
- its cost
- its license
- its MCP support
- its setup steps

Each cell links to its source, or it says "not verified". Each row shows the date it was checked.

The second artifact is a benchmark record on a public repo. Thirty frozen questions go to each tool on the run list. Each MCP server is called over MCP, the way an agent calls it. The ripgrep baseline runs inside the harness. For each tool, the record holds five numbers:

- the hit count at a fixed depth
- the query time after the index exists
- the tokens returned, when David allows the count (the characters returned are recorded in every case)
- the index build time
- the index cost

One harness makes the record. One renderer writes the page `docs/COMPARISON.md` and two README regions from the two data files. A test proves that the page and the README match the data.

### Problem Frame

A developer who hears about Map asks two questions. How is this different from Augment and from the other tools? Is it any good? Today the repo answers neither. The only planned comparison is F-21 (the Augment comparison), and it is private: it runs on Miela, and its paths and code are not republished (shared decision 5).

A claim with no numbers is not believed (EP-09 "Why"). A number that nobody can check is not believed either. So the public comparison uses a public repo. It publishes its questions and its expected files. It keeps its harness in this repo.

The comparison is only worth reading if it cannot drift toward Map. So the question set is frozen before any tool answers it. The failure rule is the same for every tool. A loss has the same row format as a win. A tool that was not run says "not run", and no cell holds a guess.

### Requirements

**The feature table**

- One row for each tool, with the eight columns that the Summary lists (F-24 story; the EP-09 story "A feature table that says what each tool does, costs, and sends off the machine").
- Each cell holds a source and the date checked, or the words "not verified" (shared decision 5). A source is an `https://` address, or a path from the repo root for Map's own facts. "The data contract" fixes the two forms.
- No cell holds a vendor's performance claim, and no cell holds a cost estimate for one query (shared decision 5; risk R1, vendor quality claims).
- A cell holds a list price or a documented limit only after David allows it under "Decisions for David". Until then, the cost cell says in words how the tool bills, and it links the price page.
- A tool that was not benchmarked says "not run" and gives the reason (F-24 acceptance).

**The benchmark**

- The benchmark uses a public repo, so the questions and the expected files can be published (F-24 acceptance; shared decision 5).
- For each tool on the run list, the record holds the five numbers that the Summary lists.
- One harness calls each MCP server the way an agent does, over MCP (goal G1 in docs/PRD.md measures Map "through MCP"). The ripgrep baseline is a fixed rule inside the harness, and the record says so.
- Anyone can run it again. The harness, the question set, the pinned commit, and each command are in this repo (F-24 "measured numbers that anyone can run again").

**The record and the page**

- The benchmark numbers live in one file. The feature table lives in one file. The page, the README, and later the site read those files (shared decision 7; the acceptance of F-25, the project site).
- Each number names the tool version, the date, and the command that produced it (shared decision 5; F-24 acceptance). An index build sample names its own three facts, because `build` can run on another day than `run`.
- A loss for Map is shown the same way as a win (F-24 acceptance).
- A tool that was not run says "not run", with the reason (F-24 acceptance). A value that a tool does not give says "not reported". A token count that was not made says "not counted". No cell holds a guess.
- A limits section says what the benchmark does not show. It states Map's known gaps: risk R2 (syntax chunks miss Rails magic) and risk R6 (a language server is thinner than RubyMine).
- The page does not say that Map replaces Augment until the F-21 record meets the bar (shared decision 6; hard rule 7 in AGENTS.md).
- No private repo's paths or code appear (F-24 acceptance). No local path, user name, or host name appears either, because the record becomes public.

**Guards**

- Nothing becomes public without David's typed confirm for that target (shared decision 1; hard rule 10).
- `OPENROUTER_API_KEY`, and any other key, comes from the environment and never appears in a file or in output (shared decision 3; hard rule 5). This covers the record, the build samples, each printed line, and each child's error output.
- A person starts each first index of the benchmark, in a terminal. `build` is that person's command. It builds an index for each tool in the run, so it is not the Map `index` tool. An agent may start a Map index through that tool when the person asks, but that rule does not cover `build`. No agent starts `build`, also not on request (shared decision 4). `run` never starts a first index, and it refuses a tool that has no build sample.
- `build` deletes nothing. It never clears an index, and it never touches a tool's data for another repo (hard rules 9 and 10).
- The default suite passes with no key and no network (shared decision 8).
- F-21 keeps its private set, its bar rules, and its verdict. Its plan changes only in the first unit below, as David decided on 2026-11-10. The public run happens after the F-21 record is committed.
- Nobody tunes Map against the public questions.
- A skip is not a pass (hard rule 8). Each of these gets its own line: a failed call, a timeout, a parser gap, a Map answer with a failed lens, and a tool that was not run.

### Scope Boundaries

- **One retrieval call for each ask.** No agent loop. The benchmark does not judge the quality of a final answer.
- **Map's `search` tool is the tool compared.** Exact search (F-17) and symbol lookup (F-18) answer other questions and are not compared. The page says so.
- **One public repo, in Ruby.** The page says what that hides.
- **A hit is scored by file, at a depth of five distinct files,** as in F-21.
- **No verdict and no rank.** The page shows numbers for each tool. It has no overall score and no leaderboard. F-21 alone decides whether Map meets the Augment bar.
- **Out of scope.** Marketing claims, vendor quotes, and a leaderboard service.

Considered and not built:

- An agent with grep and read tools as a baseline. It is a model loop, not one retrieval call. Its cost and its result change with the model. The limits section names it. Build it only if David asks for an end-to-end agent comparison.
- A held-out, private part of the question set. Nobody else could run that part again, which is the goal of F-24. The freeze rule and the "seen set" label do the same job in the open.
- A check that marks the record as stale by date. A test that depends on today's date fails without a code change. The page prints the run date instead.
- A run of the harness in CI. It needs keys, paid calls, and the network.
- Repeat timing. Each question is asked once, as in F-21. A second and a third ask measure a tool's cache, and they triple the paid calls. If David wants repeat timing, add it as a second figure with its own name.
- A query cost column. No tool on the run list reports the cost of one search today, and Map does not either (issue #25). Add the column when a tool reports that cost. The feature table already says how each tool bills.
- A step in `build` that clears another tool's index. `build` refuses and names the index. The person clears it.
- A column for how many files each tool returns. The record keeps each answer's paths, so a reader can count them. The limits section says that default answer sizes differ.

#### Deferred to Follow-Up Work

- A second public repo in another language. On such a repo Map uses line windows only, so that run would show Map's weak case. It needs a feature id in docs/PRD.md first.
- A symbol lookup comparison, for example F-18 against Serena. It needs F-18 merged and a feature id first.
- A fresh question set after a Map change, under the rule in "Run again".
- The comparison on the project site. F-25 (the project site) owns it and reads the two data files.
- A further screen of JetBrains Context, if David asks for one under "Decisions for David".

### Sources

Repo sources:

- docs/PRD.md: F-24, F-21, F-25, goal G1, risks R1, R2, and R6, and the Augment bar.
- docs/EPICS.md: EP-09. docs/ROADMAP.md: the release track. docs/plans/INDEX-release.md: shared decisions 1 to 13, and the section "Before the repo is public".
- docs/plans/2026-09-28-006-feat-f-21-augment-comparison-plan.md: the harness design, the failure rules, and the question rules.
- docs/plans/INDEX-phase-1.md: the result shape, the MCP SDK facts, and the Augment fact (auggie 0.36.0, tool `codebase-retrieval`, inputs `information_request` and `directory_path`), checked on 2026-09-28.
- `src/converse_map/chunk.py`, read on 2026-11-10. Ruby files (`.rb`, `.rake`, `.gemspec`, `.ru`, `Gemfile`, `Rakefile`) are split on the syntax tree with tree-sitter-ruby 0.23.1. Markdown files are split on headings. Every other file is split into windows of 60 lines, with the kind `text`. `pyproject.toml` pins one grammar only, the Ruby one.
- `src/converse_map/index.py`: the index report holds `seconds`, `tokens`, and `cost_usd`. It also holds the local paths of the repo and of the index.
- `src/converse_map/server.py`: the `search` tool returns one compact JSON text block. The result is an error only when no lens answered. So an answer from the keyword lens alone is a normal result.
- `src/converse_map/search.py`: Map has its own stopword list. A Markdown or test chunk keeps 0.95 of its fused score.
- `tests/conftest.py`: the guard `no_key_no_network` removes `OPENROUTER_API_KEY` only.
- `pyproject.toml`: `readme = "README.md"`. So the README ships with the package.
- README.md, read on 2026-11-10: the section "First index" quotes a build that was measured on Miela.
- This machine, checked on 2026-11-10: an Apple M1 with 16 GB, macOS 26.6, ripgrep 15.1.0, uv 0.11.21, and `auggie` 0.36.0. `semble` is not on the PATH. Semble 0.7.3 runs through `uvx`, and it is set up here as an MCP server. Its cache folder holds three saved indexes of other repos. Serena and Ollama are not on the PATH.
- Git state, checked on 2026-11-10: F-17 (exact search) is merged. F-18 is not built. The branch `eval/f21-questions` does not exist, and no `benchmark/` folder exists. The folder `evals/` exists since 2026-10-23.

External sources, each checked on 2026-11-10. The clause numbers and the word searches were checked against saved copies of the full pages. A plan cannot read a contract for David. A lawyer reads each clause before anyone relies on it.

- Augment terms, version 1.9: https://www.augmentcode.com/legal/professional-terms-of-service (updated 2025-08-28), https://www.augmentcode.com/legal/community-terms-of-service (updated 2026-01-14), and https://www.augmentcode.com/legal/enterprise-terms-of-service (updated 2025-08-28). The word "benchmark" was not found in any of the three. Sections 1.6(d), 5.1, 5.2, and 5.3 of the professional terms are the clauses that matter here. Section 5.1 defines Confidential Information, and it names the Solution. Section 5.2 forbids disclosure of that information to a third party without written consent. Section 5.3 says again that the Solution is such information.
- Augment prices and MCP:
  - https://www.augmentcode.com/pricing. Standard is $20 a month. Business is $100 a month. No free plan is listed.
  - https://docs.augmentcode.com/context-services/mcp/overview. MCP queries are billed by tokens. The local server indexes the working directory in real time, with no manual sync. The page estimates about $0.03 to $0.06 for each query. That is the vendor's estimate. This plan uses it only in the spend row under "Decisions for David".
  - https://docs.augmentcode.com/context-services/mcp/quickstart-claude-code. The documented start line is `auggie --mcp --mcp-auto-workspace`, after `auggie login`.
  - `auggie --help` on version 0.36.0, run on this machine. It lists `--mcp`, `-w`, and `--wait-for-indexing`. It lists no index command and no `--mcp-auto-workspace` flag.
  - https://github.com/augmentcode/auggie.
- Semble: https://github.com/MinishLab/semble. MIT. 6,387 stars. An MCP `search` tool and a CLI. A static embedding model that runs on the CPU, with no key.
  - It has no index command. Its README says that repos are indexed on demand and cached at the first search.
  - Saved indexes go to the OS cache folder. The variable `SEMBLE_CACHE_LOCATION` moves that folder.
  - `semble clear index` takes no path. It removes every saved index on the machine (`semble clear --help`, version 0.7.3, run on this machine).
  - `semble file-types` on version 0.7.3, run on this machine, lists `.rb`, `.rbs`, and `.erb` as code. It does not list `.rake`, `.gemspec`, or `.ru`. Its README says that it splits each file into chunks with tree-sitter. Whether it does that for Ruby: not verified.
  - Its README says that test files, shims, example code, and declaration stubs rank lower (the part "Noise penalties").
  - The README also holds the vendor's own ranking score and token claim. They are vendor claims. They never enter the feature table.
- Serena: https://github.com/oraios/serena. 31,246 stars. The language server part is MIT and the application is GPL-3.0-or-later, per its LICENSE file. Its tools take a symbol name or a pattern. No tool that takes a plain question was found.
- Zilliz claude-context: https://github.com/zilliztech/claude-context. MIT. 12,680 stars. Last push 2026-07-14.
  - MCP tools `index_codebase`, `search_code`, `clear_index`, and `get_indexing_status`. `clear_index` clears the index of one codebase.
  - It needs an embedding provider (OpenAI, VoyageAI, Ollama, or Gemini) and a Milvus or Zilliz Cloud store. Its README starts it with `npx` and three environment values: `OPENAI_API_KEY`, `MILVUS_ADDRESS`, and `MILVUS_TOKEN`.
  - Ruby is in its language list.
  - Its FAQ, https://github.com/zilliztech/claude-context/blob/master/docs/troubleshooting/faq.md, documents a fully local setup: Milvus in Docker Compose, and Ollama for embeddings. That setup needs no account and no key. It is not the README default, and it was not tried on this machine.
  - The README also holds the vendor's token claim. It is a vendor claim. It never enters the feature table.
- Sourcegraph:
  - https://sourcegraph.com/docs/api/mcp. The MCP server is for Enterprise plans. For a plain question, the page names `code_finder` first. It calls that tool a fast search agent, and its use is metered. `nls_search` is the fallback when `code_finder` is not available. `keyword_search` is also among its tools.
  - https://sourcegraph.com/terms/tos, modified 2026-07-22. No benchmark clause was found. Section 3.1 limits use to internal business purposes.
  - https://sourcegraph.com/terms/aup, modified 2026-06-12. No benchmark clause was found.
  - https://github.com/sourcegraph/src-cli. Apache-2.0.
  - The end of Cody Free and Cody Pro, and Amp as a separate company: one third-party page only, not verified.
- Cursor:
  - https://cursor.com/terms-of-service, updated 2026-09-03. Section 1.5(vii) covers benchmark results.
  - https://cursor.com/docs/context/semantic-search now redirects to https://cursor.com/docs/agent/tools/search. That page describes Instant Grep, an exact and regex search with an index on the machine. It says that Cursor stores no embeddings of the codebase for search. It also describes an Explore subagent.
  - The docs menu lists a CLI with a headless mode, and an SDK. Whether either gives one retrieval call with no agent loop: not verified.
- Aider: https://aider.chat/docs/repomap.html and https://github.com/Aider-AI/aider (Apache-2.0, last push 2026-05-22). The repo map is sent with each request, and its default budget is 1,000 tokens.
- Continue: https://docs.continue.dev/reference/deprecated-codebase and https://github.com/continuedev/continue (Apache-2.0). The `@Codebase` provider is deprecated.
- Greptile: https://www.greptile.com/docs/introduction. The page describes code review only. A query API, its price, and its terms: not verified. The page https://www.greptile.com/terms was not found.
- Map's own providers: https://www.voyageai.com/tos (updated 2026-10-29) and https://openrouter.ai/terms (updated 2026-08-31). No benchmark clause was found in either.
- Token counting: https://platform.claude.com/docs/en/build-with-claude/token-counting. The endpoint is free, and it has its own rate limit. The page calls the count an estimate, which can differ from the billed tokens by a small amount. It says that the count can include tokens that Anthropic adds. It says that newer models give about 30 percent more tokens for the same text than earlier models.
- Other MCP code-search servers, by GitHub stars: https://github.com/mixedbread-ai/mgrep (4,433), https://github.com/yoanbernabeu/grepai (1,946), https://github.com/BeaconBay/ck (1,771), https://github.com/johnhuang316/code-index-mcp (1,005), and https://github.com/probelabs/probe (738).
- Candidate repos, from the GitHub API: https://github.com/rubygems/rubygems.org, https://github.com/lobsters/lobsters, and https://github.com/solidusio/solidus. Also seen: https://github.com/mastodon/mastodon, https://github.com/chatwoot/chatwoot, and https://github.com/basecamp/once-campfire.
- JetBrains Context:
  - https://blog.jetbrains.com/ai/2026/07/introducing-jetbrains-context-repository-intelligence-for-coding-agents/. It is a semantic index and semantic retrieval for coding agents. It has a `jbcontext` command with `login`, `setup-agent`, and `index` steps. It is in early access, and it needs a JetBrains AI license. The post says that source code is not stored on its servers. The post also holds the vendor's own benchmark figures. They are vendor claims.
  - https://www.jetbrains.com/help/jetbrains-console/getting-started-with-jetbrains-context.html. Embeddings are computed on its server, so the code is sent there. The server stores vectors, not the raw source. The page says that the CLI indexes and searches code. It names no search command and no MCP tool.
  - A call that a script can make with one plain question, and the terms for publishing results: not verified.

---

## Planning Contract

### Key Technical Decisions

- **One harness, at `benchmark/compare.py`, and this plan owns it.** The harness is built for F-24, and it stays when the repo is public. David decided on 2026-11-10 that part two of F-21 (the Augment comparison) also uses it. The boundary is fixed. The file holds only what both comparisons share. What only F-21 needs (its bar rules, its seen-set check, and its verdict) stays in `benchmark/augment/`. Other plans can call only what the data contract below names: the three read functions, `PRIVATE_NAMES`, and the schema number. Everything else in the file is internal and can change.
  - So the first unit amends the F-21 plan and both indexes before any harness code exists. F-21 then keeps only its private set, its results, its bar rules, and its verdict in `benchmark/augment/`.
  - Until that unit lands, the F-21 plan still describes its own harness and the folder `eval/augment/`. Do not build from that text.
  - Two reasons support that answer. The F-21 plan removes `benchmark/augment/` before the repo is public, and a public benchmark needs a harness that stays. One loader, one loop, and one set of adapters are also less code than two.
- **What carries over from F-21, and what differs.** These rules carry over:
  - questions come from merged pull requests, and the drafting session has no MCP servers;
  - questions use plain words, and each has one to three expected files;
  - one commit is pinned, and the run uses a clean clone outside both repos;
  - a hit is by file, at a depth of five distinct files, and each tool returns what it chooses;
  - each question is asked once, and a call stops after 120 seconds;
  - a parser gap stops the run, and the harness counts the text that the model reads.

  These rules differ. The first unit writes each one into the F-21 plan (decided on 2026-11-10):
  - The set header holds `repo` and `commit`.
  - A call that is not `ok` is a miss here. F-21 scores the hits of a failed Map call. The record keeps the paths of that call, so the F-21 bar rules can still score it.
  - A Map tool error during the timed loop is a failed call here, and the run goes on. F-21 stops the run today.
  - This record has no verdict.
  - Tokens are a count for each answer, or they are absent. F-21 keeps its calibrated ratio for Miela.
- **No verdict here.** F-21 answers "does Map meet the Augment bar". This record reports numbers for each tool and nothing more. So the Augment bar rules and the pass or fail text do not run on the public record.
- **Five tools on the run list.** Map, Augment's context engine, a ripgrep words baseline, Semble, and Zilliz claude-context. Augment and claude-context run only after David's decisions. Every other tool is in the feature table only, with "not run" and a reason. The screen below gives the evidence. A tool that joins after the first run needs a full new run (see "Run again").
- **Each tool runs as its own docs say.** The harness uses the documented start command and default settings. It adds a flag only to name the repo or to wait for the index. It never adds a flag that changes ranking or answer size, and that includes Map. It records each tool's version. A start command that fetches a package names an exact version, never `latest`. Each call sends only the question, plus the repo path where the tool needs one. The page prints each start command.
- **Augment is the one tool with added flags.** Its documented line is `auggie --mcp --mcp-auto-workspace`. The help of the installed `auggie` 0.36.0 does not list the second flag. So the harness starts `auggie --mcp -w <clone> --wait-for-indexing`, as the F-21 plan does. Both flags are in the help. The first names the repo, and the second waits until the index is complete. Neither changes ranking or answer size. The warm-up confirms them, and the page states the exception.
- **The ripgrep words baseline is a fixed rule.** Take the question's words of three or more letters that are not stopwords. For each word, ask `rg` for the files that hold it as a whole word, without case. Rank a file by how many different words it holds, then by its match count, then by its path. The answer is the first five files, each with its first three matching lines. It runs in the harness with no MCP transport, and the record says so. The page prints this rule and calls it a floor, not a product.
- **The baseline's stopword list is fixed in this plan.** The list is: `a an and are as at be by can do does for from how in is it of on or that the this to what when where which who why with`. It is one constant in the harness. It is not imported from Map's own list in `src/converse_map/search.py`. The page prints it with the rule. A change to the list after the set is drafted needs David's word.
- **The public repo is `rubygems/rubygems.org`, at commit `3ae440b41da32e3e4b07da52d2cfe4ccf8251891`.** It is a real Rails app under the MIT license. It is the same kind of app as Miela. It has a steady flow of merged pull requests. Ruby comes first because Map's chunker reads only Ruby by syntax. The screen below compares the candidates.
- **Thirty questions.** The reasons are the same as in F-21. One question is about three percent of the score. A median over thirty calls is stable. David can review thirty entries in one sitting. Thirty questions keep the paid calls few.
- **The set is frozen before any tool answers it.** The set waits on the branch `eval/f24-questions`, approved and not merged, until the run. David approves one commit of the set with a comment that names that commit. The record names the set's commit and its SHA-256, the harness commit, and the Map source commit. The Map source commit is the newest commit that changes `src/`, `pyproject.toml`, or `uv.lock`.
- **"Seen set" comes from a run log, not from memory.** `benchmark/public/runs.jsonl` is append-only, and it is committed. `run` adds a `started` line before the first timed call. It adds a `completed` line after it writes the record. Each line holds the date, the set hash, the Map source commit, and the tools.
  - A run says "seen set" when the log holds an earlier `completed` line for the same set hash.
  - A run also says "seen set" when an earlier `started` line for that hash names another Map source commit.
  - Every other run says "unseen set".

  So a parser fix between a stopped run and the next run keeps the set unseen. A change to Map does not.
- **One pass, as in F-21.** Each question goes to each tool once, after one untimed warm-up call. The tool order rotates from one question to the next. A tool's query time has two medians. One is over its calls that answered, which is the speed rule of F-21. One is over all its calls, where a failed or timed-out call counts with its elapsed time. The page shows both, the number of calls that answered, and the slowest of all calls. So a tool with many timeouts and one quick answer cannot show a fast time. The record keeps every raw time. The set header holds `hit_depth = 5`, written before any run.
- **One failure rule for all tools.** A setup fault on a named tool stops the run, and no record is written. A setup fault is a tool that cannot start, is not signed in, or has no ready index. Answer text that the parser cannot read is one too. A Map result whose vector lens is `skipped` is one too, because Map then answers from keywords alone. During the run, each call gets one status:
  - `ok`: the tool answered. For Map, every lens also says `answered`.
  - `failed`: an answer arrived, and a Map lens says `failed` or `timeout`.
  - `error`: a tool error or a transport error.
  - `timeout`: no answer in 120 seconds.

  A call that is not `ok` is a miss, and the run goes on. A tool with any such call shows that count beside its numbers. So an answer from Map's keyword lens alone never counts as a normal answer (hard rule 8).
- **Tokens come from Anthropic's count endpoint, or they are absent.** Anthropic calls that count an estimate. So David decides whether it meets shared decision 5, under "Decisions for David".
  - Until David says yes, the page shows characters only, and each token cell says "not counted".
  - On yes, the count is opt-in for each run. It needs a flag and an Anthropic key in the environment.
  - The set header then holds `token_model`. It is the one model id that counts for all tools. It is written before David approves the set.
  - The page prints one label under the table: tokens as reported by Anthropic's count endpoint for that model, which Anthropic calls an estimate.
  - Characters are recorded in every case. Characters divided by four is never shown.
  - F-21 keeps its own calibrated ratio, because Miela's code should not go to another party.
- **Index build is one sample for each tool, and a person starts it.** The harness has three commands: `build`, `run`, and `render`.
  - A person runs `build` on the clean clone, in a terminal. `build` is not the Map `index` tool: it builds indexes for many tools. No agent starts it, also not on request (shared decision 4). It runs each named tool's first-index step once and times it. The table "The adapter contract" names each step.
  - `build` deletes nothing. When an index for the clone already exists, it refuses that tool, names the index, and says how the person clears it.
  - Semble never touches the person's own cache. Its child gets `SEMBLE_CACHE_LOCATION`, set to a folder inside the scratch folder.
  - `run` never builds an index. It refuses a tool that has no build sample (shared decision 4).
  - A sample holds its own date, tool version, and command. It keeps three fields of the tool's own report: seconds, tokens, and cost.
  - Index cost is recorded only when the tool or its provider reports it. Map reports it when OpenRouter reports it. When a tool gives no cost, the cell says "not reported". That holds for Map too.
- **One scratch folder for a run.** `build` and `run` take the path of a scratch folder. It is outside this repo and outside the clone. It holds the build samples, the Semble cache, and any answer that the parser cannot read.
- **Three fixed phrases for an empty benchmark cell.** Each one comes with its reason.

  | Phrase | Meaning |
  |---|---|
  | "not run" | The tool was not named for the run. |
  | "not counted" | No token count was made for this run. |
  | "not reported" | The tool ran, and it gives no such figure. |

  A feature cell with no source says "not verified". No cell is blank. No cell holds 0 for a value that was not measured.
- **Two data files, one renderer, one drift test.** `benchmark/public/features.toml` holds the feature table. `benchmark/public/record.json` holds the benchmark. `benchmark/compare.py render` writes the tables into `docs/COMPARISON.md` and into two README regions, each between two marker comments. A test fails when a committed table differs from the data. The site of F-25 (the project site) reads the same two files through the functions under "The data contract".
- **The record holds no snippet, no local path, and no key.** It holds repo-relative paths, statuses, counts, characters, tokens, and times, as in F-21. So this repo does not copy another project's code. Each recorded command names `<clone>` and `<repo>` in place of a local path. The machine facts are the chip, the memory, and the OS version only. One helper scans every string that the harness writes or prints for the value of each key it was given.
- **Streams and exit codes follow docs/plans/INDEX-phase-1.md.** Results go to stdout. Progress lines and errors go to stderr. Each failure ends with one line that names the next step. Exit 0 means done. Exit 1 means that the command started and could not finish. Exit 2 means bad use or bad setup, and no question was asked.
- **A loss looks like a win.** Rows follow the order in `features.toml`, which is by tool name. The loader checks that order. No cell is bold, colored, or marked as best. The summary sentence above the table is written by hand, and the reviewer checks that it reports Map's losses.
- **No new dependency.** The `mcp` client, `tomllib`, `json`, `urllib`, and `subprocess` do the work.
- **Not a public retrieval benchmark.** Sets such as CodeSearchNet score single functions against docstrings. They cannot be put to a hosted tool over MCP, and they do not match an agent's "where is this handled" question. A vendor's score on such a set is a vendor claim (risk R1, vendor quality claims).

### Tool screen

Each tool was checked on 2026-11-10. The Sources section holds the links.

| Tool | Can a script call it fairly? | Free to run? | Terms on publishing results | Result |
|---|---|---|---|---|
| Map (`search` over MCP) | Yes. `conv-map serve`. | No. It pays for embeddings through OpenRouter. | No benchmark clause found in the OpenRouter or Voyage terms. | Run |
| Augment context engine (`codebase-retrieval` over MCP) | Yes. `auggie --mcp`, after `auggie login`. It indexes the workspace when the server starts. | No. A paid plan, billed for each query. | No benchmark clause found. Section 1.6(d) bars use of the output to "inform any product or service that is competitive with the Solution". Section 5.3 makes the Solution confidential. Not verified: David or a lawyer must check. | Run after David clears the terms. Until then, not run. |
| ripgrep words baseline | Yes. A fixed rule in the harness calls `rg`. | Yes. | None. ripgrep is open source. | Run |
| Semble | Yes. An MCP `search` tool and a CLI. It builds its index at the first search. | Yes. Local, with no key. | None. MIT. | Run |
| Zilliz claude-context | Yes. An MCP `search_code` tool, after `index_codebase`. | The code is free. Its README setup needs an embedding key and a vector store account. Its FAQ documents a local setup with no account. | MIT code. The Zilliz Cloud and OpenAI terms are not verified: David or a lawyer must check. | Run after David chooses a setup. Else not run. |
| Serena | No. Its tools take a symbol name or a pattern, not a plain question. | Yes. | None found. Open source. | Table only |
| Sourcegraph (MCP server, `src`, Cody, Amp) | Only on an Enterprise instance. | No. | No benchmark clause found. Use is for internal business purposes. Not verified for publishing: David or a lawyer must check before any run. | Table only |
| Cursor Agent search (Instant Grep and the Explore subagent) | No. It answers inside an agent loop, not as one retrieval call. A direct call from its CLI or its SDK: not verified. | Not verified. | Section 1.5(vii) allows benchmark results only with every detail needed to repeat the test. | Table only |
| Aider repo map | No. It is a map sent with each request, not a query tool. | Yes. | None. Apache-2.0. | Table only |
| Continue | No. Its `@Codebase` provider is deprecated. | Yes. | None. Apache-2.0. | Table only |
| JetBrains Context (`jbcontext`) | Not verified. Its help page says that the CLI indexes and searches code, and that agents query it after setup. It names no search command. | Not verified. It needs a JetBrains AI subscription, and it is in early access. | Not verified: David or a lawyer must check before any run. | Table only for the first run. David decides whether to screen it further. |

These candidates are not assessed, and they have no row in the feature table:

- Greptile. Its docs describe code review only, and its terms page was not found.
- An agent with grep and read tools. It is a model loop, not a tool with a license and setup steps. The limits section names it.
- GitHub Copilot's code search, and the codebase index of Kilo Code and of Roo Code. A review named them, and they were not screened: not verified. A row under "Decisions for David" asks whether they get a screen.

Stars are a weak signal, and they are used only to pick among servers that accept a plain question. Among the servers checked, Semble and claude-context are the two most starred of that kind. mgrep, grepai, ck, code-index-mcp, and probe have fewer stars, and they are not listed. A later tool needs one adapter and one table entry.

### Public repo screen

Counts come from the GitHub API on 2026-11-10, at the head of each default branch. "Ruby files" are `.rb`, `.rake`, `.gemspec`, and `.ru` files. The number in brackets is the `.rb` files outside test and spec folders. "Merged" counts pull requests merged since 2026-02-01, without Dependabot and Renovate.

| Repo | License | Files | Ruby files | Merged | Notes |
|---|---|---|---|---|---|
| `rubygems/rubygems.org` | MIT | 1,934 | 1,458 (891) | 345 | One Rails app. 218 ERB views. Last push 2026-11-09. Recommended. |
| `lobsters/lobsters` | A BSD-style text. GitHub does not classify it. | 821 | 514 (363) | 150 | A small Rails app. Cheap to index. Fewer pull requests to draw from. |
| `solidusio/solidus` | BSD-3-Clause | 3,844 | 2,174 (1,241) | 223 | Rails engines in one repo. About twice the files of the recommended repo. |

Also seen: `mastodon/mastodon` (AGPL-3.0, 10,130 files, 912 JavaScript and TypeScript files), `chatwoot/chatwoot` (license not classified, 2,483 JavaScript and Vue files), and `basecamp/once-campfire` (MIT, 320 Ruby files, 102 merged).

Miela has 1,261 tracked files and 484 Ruby files (INDEX-phase-1). `rubygems/rubygems.org` is the same kind of app. It is larger: 1,934 files, and about three times the Ruby files. Three of four files there are Ruby, so Map's syntax chunker does the work, and line windows matter little. The pinned commit is the head of `master` on 2026-11-09. A new pin needs a new set.

### High-Level Technical Design

The data flows one way. The harness writes the record. The renderer reads the two data files and writes the page and the two README regions.

```mermaid
flowchart TB
  C[Clean clone at the pinned commit] --> B[build, started by a person: one first-index sample for each named tool, written to the scratch folder]
  B --> P
  Q[benchmark/public/questions.toml, frozen] --> P
  P[run, preflight: set loads, clone at the commit, expected files present, src and benchmark clean, keys set, each named tool installed, each named tool has a build sample, the Map and Semble indexes are ready] -->|a check fails| X[Exit 2, no question is asked]
  P --> S[Start each named tool]
  S -->|a tool cannot start, or is not signed in| Y[Exit 1, no record]
  S -->|claude-context says that its index is not ready| X
  S --> W[One untimed warm-up call to each tool, to read its answer format]
  W -->|a parser gap, or a Map vector lens that is skipped| Y
  W --> L[One pass: each question to each tool, order rotates, each call timed and capped at 120 seconds]
  L -->|a parser gap, a Map vector lens that is skipped, or Ctrl-C| Y
  L --> T[Count the tokens of each answer, when David allowed it and the flag is set]
  T --> J[benchmark/public/record.json, and a completed line in benchmark/public/runs.jsonl]
  F[benchmark/public/features.toml] --> R[benchmark/compare.py render]
  J --> R
  R --> D[docs/COMPARISON.md]
  R --> M[README.md, two marked regions]
  F --> V[F-25, the project site]
  J --> V
```

What each number means. The first five numbers are the ones in the Summary. Characters and failed calls support them:

| Number | Computed as | When the cell holds a fixed phrase |
|---|---|---|
| Hits | Questions where the call is `ok` and an expected file is among the first five distinct files of the answer. Shown as a count, such as "22 of 30". | "not run": the tool was not named for the run. |
| Query time | The median over the tool's calls that answered, with the count of those calls, such as "22 of 30 answered". Beside it: the median over all calls, and the slowest of all calls. A failed or timed-out call counts with its elapsed time, so a timeout counts as 120 seconds. | "not run": the tool was not named for the run. |
| Tokens returned | The tokens of the whole answer text, from Anthropic's count endpoint, for the model in the set header. Shown as the median for each answer and the sum. | "not counted": David did not allow the count, the flag was not set, or the endpoint failed. |
| Characters returned | The characters of the same text. | "not run": the tool was not named for the run. |
| Index build time | The wall time of the tool's first-index step on the clean clone. One sample, with its own date, version, and command. | "not reported": the tool builds no index, or a cold build cannot be forced. The cell gives the reason. |
| Index cost | What the tool or its provider reports for that build. | "not reported": the tool gives no cost for a build. |
| Failed calls | Calls with the status `failed`, `error`, or `timeout`. | "not run": the tool was not named for the run. |

A tool that is in `features.toml` and not in the record renders as "not run", with the reason that `features.toml` holds. The loader rejects a table-only tool that has no reason.

#### The data contract

F-25 (the project site) reads these two shapes. So the field names are fixed here, and they do not change in the build. Both files hold `schema = 1`. A reader rejects another schema with a message that names the file and the value. A later change of shape raises the number.

One entry of `benchmark/public/features.toml`, with an invented tool:

```toml
schema = 1

[[tool]]
slug = "example-tool"
name = "Example tool"
on_run_list = false
not_run_reason = "Its tools take a symbol name, not a plain question."

[tool.does]
text = "Finds code by symbol name."
source = "https://example.com/docs"
checked = 2026-11-10

[tool.cost]
text = "not verified"
```

The eight column keys are `does`, `lenses`, `index_location`, `leaves_machine`, `cost`, `license`, `mcp`, and `setup`. Each one holds `text`, and it holds `source` and `checked` unless the text is "not verified". `not_run_reason` is required when `on_run_list` is false.

A `source` has one of two forms. It is an `https://` address, or it is a path from the repo root, such as `README.md#what-leaves-the-machine`. It is never an `https://` address of this repo, because `docs/install-lines.json` holds the only copy of the repo URL (shared decision 2). `render` writes a path relative to the file that it renders into. The site of F-25 (the project site) joins a path to `repo_url`.

The keys of `benchmark/public/record.json`:

```text
schema        1
run           date, command, harness_commit, map_source_commit, machine (chip, memory_gb, os), network_note
repo          name, commit
set           commit, sha256, question_count, hit_depth, drafted_with, seen (true or false)
token_basis   null, or method and model
tools[]       slug, version, start_command, transport ("mcp" or "in-process"),
              hits, failed_calls, time_ms (median, median_all, slowest, answered, of), characters (median, sum),
              tokens (null, or median and sum),
              index (status, reason, seconds, tokens, cost_usd, date, version, command)
questions[]   slug, and for each tool slug: status, paths, hit, rank, characters, tokens, ms
```

`tools[].slug` is the `slug` of the same tool in `features.toml`. `index.status` is "measured" or "not reported". A value that is absent is `null`, never 0.

The harness has three read functions. The renderer uses them, and the site build of F-25 (the project site) calls the same three:

- `load_features(path)` returns the checked feature table.
- `load_record(path)` returns the checked record. It returns `None` when the file does not exist, which means that no run is published.
- `benchmark_rows(features, record)` returns one row for each tool, in the order of the table. Each cell holds a value with its version, date, and command, or one of the three fixed phrases with its reason.

The shape of a row is part of this contract. A row holds `slug`, `name`, and one cell for each measure: `hits`, `time_ms`, `tokens`, `characters`, `index_seconds`, `index_cost_usd`, and `failed_calls`.

A measured cell holds five fields:

- `values`: the raw numbers, each under its name. The table below fixes the names.
- `text`: the same numbers as the page prints them, such as "22 of 30".
- `version`, `date`, and `command`: the proof of the number. For the two index cells, they come from the index sample.

| Cell | Names in `values` |
|---|---|
| `hits` | `count`, `of` |
| `time_ms` | `median` (calls that answered), `median_all` (all calls), `slowest` (all calls), `answered`, `of` |
| `tokens` | `median`, `sum` |
| `characters` | `median`, `sum` |
| `index_seconds` | `seconds` |
| `index_cost_usd` | `usd` |
| `failed_calls` | `count` |

A cell with no number holds `phrase` and `reason`, and its `values` is `None`. The `phrase` is one of the three fixed phrases. When the record is `None`, each cell holds "not run". The reason is the tool's own `not_run_reason`, or that no run is published. The site of F-25 (the project site) draws its charts from `values`. It never parses `text`.

The harness file also holds one constant, `PRIVATE_NAMES`. It is the one deny list of private names. The private-data test of this plan reads it. The site check of F-25, `scripts/check_site.py`, reads the same constant. A match ignores letter case. The names on the list are David's call, under "Decisions for David".

Each function raises one error type with a message that names the file and the field. `benchmark/compare.py` imports only the standard library when it loads. The `mcp` client loads inside `run`. So a script outside pytest loads the file by its path with `importlib`, as `tests/test_live_check.py` loads `scripts/openrouter_live_check.py`.

#### The adapter contract

An adapter holds these parts: the start command, the tool name, the argument builder, the path reader, and the "nothing found" wording. It also holds the version command, the installed check, the key names, the transport, the first-index step, and the index-ready probe.

| Tool | Start command | First-index step, run by `build` | Index-ready probe in `run` | Keys, by name |
|---|---|---|---|---|
| Map | `uv run --project <repo> conv-map serve --repo <clone>` | `conv-map index --json` in the clone. `build` refuses a clone that holds `.conv-map/`. | `conv-map status --json` shows `ready` and the expected model. | `OPENROUTER_API_KEY` |
| Augment | `auggie --mcp -w <clone> --wait-for-indexing` | The server start, then one first call. The index is hosted, so a cold build cannot be forced. The build time is "not reported". | It cannot be probed. The build sample is the proof, and the start flag waits for the index. | None. Its login is found through `HOME`. |
| ripgrep words baseline | None. A local function calls `rg`. | None. It builds no index. | `rg` is on the PATH. | None |
| Semble | As its installation docs say, with an exact version of its package. The child gets `SEMBLE_CACHE_LOCATION`, set to a folder in the scratch folder. | The first search on that empty cache folder. `build` refuses a cache folder that is not empty. | The cache folder in the scratch folder is not empty. | None |
| Zilliz claude-context | `npx` with an exact version of its package, as its README says. | `index_codebase` for the clone, then `get_indexing_status` until it is done. `build` refuses when the status shows an index. The person clears it with `clear_index` for that clone. | After the server starts, `get_indexing_status` for the clone says that the index is complete. | `OPENAI_API_KEY`, `MILVUS_ADDRESS`, and `MILVUS_TOKEN`, for the README setup. The local setup of its FAQ needs no key. David chooses the setup under "Decisions for David". |

For Augment and Semble, the tool itself builds the index when it starts or at the first search. So `build` is the person's first start of that tool on the clone. `run` exits 2 for any tool with a first-index step and no build sample for this clone and commit.

### Assumptions

- This run had no person to ask. Each choice below is a recommended default, and David can change it.
- The units carry a plain title and a board id, with no plan-local ids. The repo rule in AGENTS.md wins over the planning skill's default.
- The F-21 question set is not drafted yet, so its two header names can still become `repo` and `commit`.
- The Augment fact in INDEX-phase-1 still holds for the installed `auggie`. The warm-up confirms the flags and the answer format.
- Semble's `search` and claude-context's `search_code` return file paths in a form a parser can read. The warm-up confirms each format and each tool's input names.
- Semble's MCP server obeys `SEMBLE_CACHE_LOCATION`, as its README says for its saved indexes. The trial by hand confirms that the person's own cache folder does not change.
- claude-context's `get_indexing_status` and `clear_index` take the path of one codebase. The trial by hand confirms the input names.
- David answered the two questions that gated the first part on 2026-11-10.
- `rubygems/rubygems.org` has enough behavior-bearing pull requests before the pinned commit for thirty questions. The count above supports this.
- The costs in this plan are planning estimates, for David's go or no-go. They never appear on the page.
- F-18 does not change the `search` tool's result shape.

### What starts now and what waits

| Work | Starts | Waits for |
|---|---|---|
| The amendment of the F-21 plan and both indexes | Now | Nothing. David answered both questions on 2026-11-10 |
| F-24 table, harness, and page | After the amendment commit | No other feature. EP-03 (the local index) and EP-05 (the agent connection) are merged. |
| F-24 question set, on its own branch | Now | David's choice of repo |
| F-24 run and record | Later | F-18 (symbol lookup) merged. The record of F-21 (the Augment comparison) committed. David's decisions on terms, accounts, spend, and tokens. |
| Anything public | Later | David's typed confirm for that target (shared decision 1) |

The first part waited for two answers, for two reasons. An implementer who reads only the F-21 plan would build a second harness. A folder rename after the run would make the recorded commands wrong. David gave both answers on 2026-11-10.

The run waits for F-18 so that the Map version in the record is the complete Phase 1 build. The run waits for the F-21 record for two reasons. Any sentence about the F-21 verdict needs that verdict first (shared decision 6). And a public result must not tempt a change to Map before the F-21 record exists, which is a stop condition in the F-21 plan.

The chain between the two plans: the amendment comes first, then this plan's harness units. F-21 part two uses that harness (decided on 2026-11-10). This plan's run comes after the F-21 record.

### Run again

- Run again when a Map release changes search, chunking, or the index. The chunk fingerprint in `src/converse_map/chunk.py` and the constants in `src/converse_map/search.py` are the signals.
- Run again when the embedding model changes, or when a tool on the run list ships a major version.
- A new run asks every tool on the run list, in one session, on one machine. A run of one tool alone never enters the record.
- So a tool that joins after the first run needs a full new run. On the same set, that run says "seen set" for every tool. Unseen numbers for the new tool need a fresh set of thirty questions.
- A new run on the same set says "seen set". For unseen numbers, draft a fresh set from pull requests merged after the old pin, with a new pin.
- A new run replaces the record. The earlier record stays in git history, and the run log keeps its line.
- A completed run is the record. If a completed run must be thrown away, stop and ask David.
- Check each tool's terms again before a new record is made public.

### Risks and Dependencies

| Risk | Mitigation |
|---|---|
| Augment's terms may not allow a competing tool to publish a comparison | Augment runs only after David clears the terms. The harness, the table, and the page work without it. |
| Someone tunes Map to the public set | The set waits on its own branch until the first run. The run log names each run and its Map source commit. Later runs say "seen set". A fresh set comes from later pull requests. |
| The public run weakens F-21 | The public run waits for the F-21 record. F-21 keeps its private set and its verdict. |
| A second harness is built from the old F-21 plan | The first unit amends that plan and both indexes before any harness code exists. |
| A tool's answer format changes | Versions are pinned. The warm-up shows the format. A parser gap stops the run with no record, and the answer is saved outside the repo. |
| Network noise skews the times | The median over thirty calls, a rotating order, a timeout, and every raw time in the record. |
| A tool caches a repeated question | Each question is asked once. The warm-up question is not in the set. |
| Map answers from keywords alone, and the record calls it a normal answer | A `skipped` vector lens stops the run. A `failed` or `timeout` lens makes the call a miss and a failed call. |
| Local tools answer in milliseconds, and Map calls the network | The page shows it as measured. A loss looks like a win. |
| The questions favor meaning search over grep | The plain-words rule is the same for every tool. The limits section says that exact-name lookups are not measured. |
| A hosted tool reuses an earlier upload, so a cold index build cannot be forced | The index build cell says "not reported", with that reason. |
| The token count depends on one model's tokenizer, and Anthropic calls it an estimate | David decides whether to show it. The record names the method and the model. The page prints the label. Characters are always shown. |
| `build` or a trial harms the person's own tool data | `build` deletes nothing. Semble gets its own cache folder. A trial uses a public repo only. |
| The record leaks a local path, a user name, or a key | Commands hold placeholders. A sample keeps three named fields of a tool's report. One helper scans every output. Tests cover each case. |
| The README ships with the package and holds a number from Miela | The first part removes that number. The last row under "Decisions for David" names the package registry. |
| A vendor disputes a number | Each number names the version, the date, and the command. David can give vendors notice before a release. The page says how to report an error. |
| The run leaves a copy of the public repo at another party | The repo is public, so the copy holds no private code. The run unit has a cleanup step, and David does it. |
| The data and the page drift apart | One renderer and a drift test. |
| Terms change after the check | Each cell holds its check date. The terms are checked again before each release. |
| A third-party server runs on the machine with the user's rights | Exact versions, a child environment with only the keys that tool needs, and a scratch clone. David can run the benchmark in a container. |
| The F-21 record never comes, for example because Augment's terms stop that run too | The run then waits on a decision by David, listed below. The first two parts do not wait. |

Dependencies: EP-03 and EP-05, both merged, for the package and the server. F-18 and the F-21 record, for the run. `rg` on the PATH for the baseline. Each named tool installed by the person who runs the benchmark.

### System-Wide Impact

- **F-21 (the Augment comparison).** The first unit changes its plan and docs/plans/INDEX-phase-1.md. Its part two builds on `benchmark/compare.py` (decided on 2026-11-10). The sentence "Only F-21 calls Augment" changes, because the F-24 run can call Augment too.
- **F-25 (the project site).** It reads `benchmark/public/features.toml` and `benchmark/public/record.json` through the three functions under "The data contract". It keeps no copy of a number. Its sample files follow the shapes in that section. It links `docs/COMPARISON.md`. Three more points bind both plans:
  - It draws each chart from the `values` of a cell. It never parses page text.
  - It joins a `source` that is a repo path to `repo_url`.
  - Its private-data check reads `PRIVATE_NAMES` from the harness file. So one list serves the page and the site.

  These files are a contract between the two plans (shared decision 13). A pull request that changes a key, a path, a field name, or the schema number also changes the site and its sample files.
- **F-26 (setup and usage skills).** It reads none of these files. If a skill ever cites a benchmark number, it reads the record, or a test proves its copy (shared decision 7).
- **F-23 (install in one step).** Three points touch its plan:
  - Both plans edit README.md. Shared decision 12 names the owner of each part. This plan edits "First index", adds "How Map compares" after "What leaves the machine", and adds a Docs row. It edits no other README part.
  - The new README section holds no code block. So the install-line test of F-23 does not read it.
  - Map's `setup` cell in the feature table has the source `README.md#install`. It holds no install line and no command. The file `docs/install-lines.json` of F-23 (install in one step) is the one source of that line (shared decision 7).
- **The package.** `pyproject.toml` names README.md as the package description. So a package publish also publishes the README table and the "First index" text.
- **The repo layout.** `benchmark/` is new. The existing `evals/` folder holds the hand-run code-intel comparison and does not change. David chose the name `benchmark/` on 2026-11-10, because `eval/` and `evals/` differ by one letter.
- **Publication.** The F-21 plan removes `benchmark/augment/` and its record before the repo is public. Every file of this plan is made to stay. Three things are open, and this plan assumes no answer for them:
  - A commit that removes a file keeps it in git history and in the merged pull request. That holds for the F-21 data with its Miela paths, and for the Miela build figures that this plan takes out of the README.
  - `PRIVATE_NAMES` itself holds the private names, in a file that is made to stay.
  - The plan files under `docs/plans/` hold vendor claims, cost estimates, and Miela figures.

  The section "Before the repo is public" in docs/plans/INDEX-release.md owns the first two. Its lines 2 and 3 are the names and the git history. The third is a row under "Decisions for David".
- **The README.** Its "First index" section quotes a build measured on Miela. The first part removes that number. The run adds the public repo's measured build, rendered from the record. So no public page carries a Miela number (shared decision 5).
- **The test guards.** The guard in `tests/conftest.py` removes every key name that the harness reads, not only `OPENROUTER_API_KEY`.

### Output Structure

```text
benchmark/
  compare.py               the one harness: loaders, adapters, scoring, timed run, token count, record, render
  public/
    features.toml          the feature table, one source
    questions.toml         the public set: on the branch eval/f24-questions until the run
    record.json            the benchmark record, one source: written by the run
    runs.jsonl             the run log, append-only: written by the run
  augment/                 F-21 only: its private set, its results, and the Augment bar rules
tests/
  test_compare.py          synthetic data and stub servers only
  conftest.py              the key guard covers every key name of the harness
docs/
  COMPARISON.md            the page: tables rendered from the two data files, method, limits
README.md                  two marked regions: the short table, and the first-build sample
```

The scratch folder of a run is not in this tree. It is outside the repo.

---

## Implementation Units

**F-24 table, harness, and page.** One pull request. It needs no other feature. Waits on: nothing. David answered the harness question and the folder question on 2026-11-10.

### Amend the F-21 plan and both indexes (F-21, F-24)

- **Goal.** The F-21 plan and the two indexes say what this plan builds, before any harness code exists.
- **Requirements.** The guard on F-21. Hard rule 11 (shared labels). The rule in both indexes that a plan and an index agree in the same commit.
- **Dependencies.** None for the start. David answered the harness question and the folder question on 2026-11-10. The unit uses his answers on the list-price row and on the token row, if he gave them.
- **Files.** `docs/plans/2026-09-28-006-feat-f-21-augment-comparison-plan.md`, `docs/plans/INDEX-phase-1.md`, `STATUS.md`. On David's yes to a quoted fact or to the token count also: `docs/plans/INDEX-release.md` (shared decision 5 only). For the folder name `benchmark/` (decided on 2026-11-10), the paths in the F-21 plan change. No change is needed in this plan or in the source table of `docs/plans/2026-11-10-004-feat-f-25-project-site-plan.md`.
- **Approach.** One commit, at the head of the pull request. No harness unit starts before this commit exists.
  - In every case:
    - docs/plans/INDEX-release.md already holds the three F-24 worklist lines. docs/plans/INDEX-phase-1.md already points to shared decision 12 for the README sections. This unit checks that both still match this plan. It changes them only as the lines below say.
    - In docs/plans/INDEX-phase-1.md and in the F-21 plan, "Only F-21 calls Augment" becomes "Only F-21 and the F-24 run call Augment".
  - David said yes to the shared harness on 2026-11-10. So also change the F-21 plan:
    - The harness is `benchmark/compare.py`, and its tests are in `tests/test_compare.py`.
    - `benchmark/augment/` keeps the private set, the results, and one small file. That file holds the Augment bar rules, the seen-set check, the token calibration, and the verdict.
    - The set header holds `repo` and `commit`, not `miela_repo` and `miela_commit`.
    - The pytest path holds `benchmark`. F-21 adds `benchmark/augment` for its rules file.
    - A Map tool error during the timed loop is a failed call, and the run goes on. The verdict still fails on any failed call.
    - The bar rules score a failed Map call from the paths that the record keeps.
    - docs/plans/INDEX-phase-1.md already says that the line "F-21 run and record" needs "F-24 table, harness, and page". Check that it still does.
  - The folder is `benchmark/` (decided on 2026-11-10). Change each `eval/` path in the F-21 plan. This plan and the source table of the F-25 plan already use `benchmark/`.
  - Shared decision 5 (a number is measured or it is absent) waits for David. This unit changes it in docs/plans/INDEX-release.md only on his yes:
    - On his yes to the list-price row, add this sentence: "A quoted fact, such as a list price, a documented limit, or a license, names its source and its check date." The title of the decision becomes "A number is measured, or it is quoted with its source."
    - On his yes to the token row, add this sentence: "A token count from a named count endpoint for a named model can be shown, with a label that names the endpoint, the model, and the word "estimate"."
    - With no answer, shared decision 5 does not change. No cell then holds a list price, and no page shows a token count.
    - If an answer comes after this commit, the pull request that first shows such a value makes the change.
  - Update STATUS.md.
- **Test expectation: none.** This unit changes docs only.
- **Verification.** The F-21 plan, both indexes, and this plan agree. A search of `docs/plans/` finds no line that names a second harness. No harness file exists before this commit.

### The feature table as one data file (F-24)

- **Goal.** Commit the feature table as data, with a source and a check date on every cell.
- **Requirements.** The feature table requirements. Shared decision 5 (a number is measured or it is absent) and shared decision 7 (one source for each fact).
- **Dependencies.** "Amend the F-21 plan and both indexes". EP-03 (the package, pytest, and `pyproject.toml`).
- **Files.** `benchmark/public/features.toml`, `benchmark/compare.py` (`load_features`), `tests/test_compare.py`, `pyproject.toml` (add the pytest `pythonpath` key with the value `benchmark`, so the default suite can import the harness; the key does not exist today).
- **Approach.**
  - One entry for each tool in the tool screen, in order of tool name. The loader rejects another order. The candidates that are not assessed get no entry.
  - Each entry follows the shape under "The data contract".
  - Each fact holds its text, its source, and its check date. A fact with no source holds the words "not verified".
  - Each `source` has one of the two forms under "The data contract". The loader accepts an `https://` address, or a relative path with forward slashes and no `..` part. It does not read the file system for this check, so the sample files of F-25 (the project site) still load. No source is an `https://` address of this repo. The loader cannot know that address, so the reviewer checks it.
  - Each entry says whether the tool is on the run list. A table-only entry holds the "not run" reason.
  - Map's entry states its own costs and limits in the same words as the README section "What leaves the machine". It says that Map parses only Ruby by syntax.
  - Map's `leaves_machine` cell has the source `README.md#what-leaves-the-machine`. That section is the source of the fact, and the cell is a short copy. A pull request that changes the section changes this cell in the same commit (shared decision 7).
  - Map's `setup` cell has the source `README.md#install`. It holds no install line and no command.
  - Start from the facts in the Sources section. Check each one again on its page before the commit.
  - Leave out every vendor claim that the Sources section names. The loader rejects a cell that holds one of these: `percent`, `%`, `faster`, `fewer`, `per query`, or `each query`. They mark a performance claim or a cost estimate for one query.
  - A cost cell says in words how the tool bills, and it links the price page. It holds a list price only after David's yes on the list-price row.
  - Before the commit, read each cell against its source. No cell holds a number that its source does not state as a price or a documented limit.
- **Patterns to follow.** TOML for data a person reviews by hand, as the F-21 plan chose for its set.
- **Test scenarios.**
  - The committed table loads.
  - An entry with a fact that has no source and no "not verified" text fails, and the message names the tool and the column.
  - A table-only entry with no reason fails.
  - Two entries with one slug fail.
  - Two entries that are not in order of tool name fail, and the message names the second one.
  - A check date that is not a date fails.
  - A `source` with another scheme, a leading `/`, or a `..` part fails, and the message names the tool and the column.
  - Each path source in the committed table names a file that exists in this repo. The part after `#` is not checked.
  - A cell that holds "40 percent fewer tokens" fails, and the message names the tool and the column.
  - A table with `schema = 2` fails, and the message names the file and the value.
- **Verification.** The table loads in the default suite. Every row of the tool screen has an entry.

### The set loader, the scoring, and the record (F-24)

- **Goal.** Pure functions that load a question set, read paths out of answers, score hits at the set's depth, build the record, and read it back.
- **Requirements.** The benchmark requirements. The record requirements. The guard that a skip is not a pass.
- **Dependencies.** "The feature table as one data file", for the harness file and the pytest path. EP-03 (the package and pytest).
- **Files.** `benchmark/compare.py`, `tests/test_compare.py`, `tests/conftest.py`.
- **Approach.**
  - The set loader applies the F-21 checks:
    - `drafted_with` is present;
    - `hit_depth` is a positive whole number;
    - each entry has its required fields, and slugs are unique;
    - each entry has one to three expected paths, relative, with forward slashes;
    - no question holds an expected file's base name.
  - The header holds `repo` and `commit`. It can hold `token_model`.
  - Each tool has one path reader. It strips the clone root and a leading `./`, and it keeps first-seen order without repeats.
  - The rank of the first right file comes from the paths, whatever the status of the call.
  - A hit means that the call is `ok` and an expected file is among the first `hit_depth` distinct paths.
  - The status of a call follows "One failure rule for all tools". For a Map result, the reader also reads `lenses[]`:
    - a `skipped` vector lens is a setup fault;
    - a lens that says `failed` or `timeout` gives the status `failed`;
    - the paths of a `failed` call stay in the record.
  - The record builder computes each number as the table in "High-Level Technical Design" says. It writes the shape under "The data contract".
  - The builder never writes a snippet or an environment value. It writes `<clone>` and `<repo>` in place of each local path.
  - The builder takes three named fields from a tool's index report: seconds, tokens, and cost. It drops every other field.
  - The machine facts are the chip, the memory, and the OS version. The host name and the user name are never read.
  - One helper scans a text for the value of each key that the command was given. The builder scans the record text before the write. A match stops the write, and the message names the key by name only.
  - The harness holds one list of the key names that it reads. The guard in `tests/conftest.py` removes every name in that list.
  - `load_record` checks what the page needs:
    - the run has a date and a command;
    - each tool with a number has a version and a start command;
    - each measured index sample has its own date, version, and command.
  - The `seen` field follows the run-log rule under "Key Technical Decisions". The function takes the path of the run log, so tests use a temporary file.
- **Patterns to follow.** Pure functions with synthetic inputs, like the fusion test in EP-04 (search). The result shape in docs/plans/INDEX-phase-1.md for Map's hits and lenses.
- **Test scenarios.** All inputs are synthetic. No scoring test reads `benchmark/public/questions.toml`.
  - A valid set loads.
  - Each of these fails, and the message names the entry or the field: a duplicate slug; four expected files; an absolute path; a question that holds its expected file's base name; a missing `drafted_with`; a `hit_depth` of 0.
  - A Map text block yields its hit paths in order, without repeats.
  - An expected file at the sixth distinct path is not a hit, and its rank is 6. A repeated path counts once.
  - A question with a `timeout` call is a miss, and the tool's failed-call count is 1.
  - A Map result whose vector lens says `failed`, with keyword hits that hold the expected file. The status is `failed`, and the question is a miss. The failed-call count is 1, and the paths are in the record.
  - A Map result whose vector lens says `skipped` is a setup fault, and no record is built.
  - A Map result with every lens `answered` is `ok`. No answer from the keyword lens alone is ever `ok`.
  - Query time: with answered times of 10, 30, and 500 milliseconds for three questions, the answered median is 30. A failed call is left out of that median. Add a fourth call that times out at 120 seconds. The answered median stays 30, the median over all calls is 265, the slowest call is 120,000, and the count says 3 of 4 answered.
  - Tokens: with no token basis, each token value is `null`, and the characters are present.
  - A record built from fake answers that hold code text holds none of that text.
  - A record whose text would hold a fake key's value is not written, and the message names the key by name only.
  - A record built with a clone under a fake home folder holds no absolute path, and it holds `<clone>` in each command.
  - A fake index report with a `repo` path and an `index` path: the sample keeps seconds, tokens, and cost only.
  - `load_record` fails for each of these, and the message names the field:
    - a tool with hits and no version;
    - a tool with no start command;
    - a run with no date, or with no command;
    - a measured index sample with no date of its own.
  - `load_record` returns `None` for a path with no file. A record with `schema = 2` fails, and the message names the file and the value.
  - The run log: an earlier `completed` line with the same set hash gives "seen set". A new hash gives "unseen set".
  - The run log: an earlier `started` line with the same hash and the same Map source commit gives "unseen set". The same line with another Map source commit gives "seen set".
  - The key guard, on an environment that holds every key name of the harness, removes each one.
- **Verification.** `uv run pytest` passes with no key and no network. A change to the depth rule makes a test fail. A change to the lens rule makes a test fail.

### Tool adapters and the timed run over MCP (F-24)

- **Goal.** The preflight, one adapter for each tool on the run list, the one-pass loop, the index build sample, and the token count.
- **Requirements.** The benchmark requirements. The guards on keys, on first indexes, on other tools' data, and on failed calls.
- **Dependencies.** "The set loader, the scoring, and the record". EP-05 (`conv-map serve --repo PATH` and its `search` tool).
- **Files.** `benchmark/compare.py`, `tests/test_compare.py`.
- **Approach.**
  - The three commands follow one table:

    | Command | stdout | stderr | Exit 0 | Exit 1 | Exit 2 |
    |---|---|---|---|---|---|
    | `build` | One summary line for each tool | Progress lines and errors | Each named tool has a sample in the scratch folder | A first-index step started and failed | A tool is not installed. An index already exists. The clone is not at the set's commit. A key is missing. The scratch folder is inside the repo or the clone. |
    | `run` | The summary table. Problems come first. | One progress line for each question, and errors | The record is written | A tool cannot start. A parser gap. A Map vector lens is `skipped`. Ctrl-C. | A preflight check fails. No question is asked. |
    | `render` | Nothing | Errors | The page and the two README regions are written | Does not apply | A marker pair is missing or repeated. A data file fails its loader. Nothing is written. |

  - Each failure ends with one line that names the next step for the person.
  - Each adapter follows "The adapter contract".
  - `build` takes the path of the clone, the path of the scratch folder, and the list of tools.
    - It runs each named tool's first-index step once and times it.
    - It writes the samples to `samples.json` in the scratch folder.
    - It deletes nothing. When an index for the clone exists, or the tool already has a sample, it refuses that tool. The message names the index and says how the person clears it.
    - For Map the step is `conv-map index --json`. The sample keeps its `seconds`, `tokens`, and `cost_usd`.
  - `run` takes the path of the clone, the path of the scratch folder, the list of tools, a network note, and the opt-in token flag.
    - It has no option for the output path. The record is always `benchmark/public/record.json`, and the run log is always `benchmark/public/runs.jsonl`.
    - Its functions take those paths as arguments, so tests write to a temporary folder.
    - With `--set` and a set file other than the committed one, the run is a trial. A trial prints the summary. It writes no record and no log line.
  - The preflight exits 2 before any question is asked when one of these holds:
    - the set fails the loader;
    - the clone is not at the set's commit, or an expected file is missing;
    - `git status --porcelain -- src/ pyproject.toml uv.lock benchmark/` in this checkout is not empty;
    - a needed key is not set, or a named tool is not installed;
    - the scratch folder is inside this repo or inside the clone;
    - a named tool with a first-index step has no sample for this clone and commit;
    - an index-ready probe of "The adapter contract" fails;
    - the token flag is set, and the set header holds no `token_model`.
  - The probe for claude-context runs after its server starts and before the warm-up. It also exits 2.
  - One helper builds the environment of every child. It covers each server, each first-index step, and `rg`. A child gets the SDK's minimal environment plus the keys that its adapter names. No other key reaches it.
  - One helper scans every string that the harness prints or writes for a key value. It covers the samples, the summary, each progress line, the record, the run log, and a saved answer. A match stops the command with exit 1, and the message names the key by name only.
  - The harness captures each child's error output. It prints that output only after the scan.
  - Before the first call, `run` prints how many calls each tool gets.
  - One untimed warm-up call goes to each tool, with a neutral question that is not in the set.
  - The loop takes the ask functions and a clock as arguments, so tests pass fakes. It asks each question once and rotates the tool order for each question. It caps each call at 120 seconds.
  - A tool that cannot start stops the run with exit 1 and no record.
  - On a parser gap, the run stops with exit 1 and no record.
    - The harness writes the answer that it cannot read to a file in the scratch folder.
    - It prints the path, the tool, and the question slug on stderr.
    - It prints how many calls each tool answered, so the spend so far is known.
  - On Ctrl-C, the children stop, no record is written, and the exit code is 1. The `started` line stays in the run log.
  - With the token flag, each answer goes once to Anthropic's count endpoint, with the model id in the set header. If the endpoint fails for any answer, no token count is recorded for any tool. Each token cell then says "not counted" with that reason, and the summary says so first.
  - The run records each tool's version, the machine facts, the network note, the date, and the command with placeholders.
  - `run` prints a summary table. It exits 0 when the record is written.
- **Execution note.** Try each server by hand with a throwaway set before the real run. Use a public repo that is not the pinned repo, because a trial can send the repo to another party. A person starts `build` for a trial too, in a terminal (shared decision 4). Never commit that set, and never use the frozen set for a trial.
- **Patterns to follow.** The child-server shape in EP-05, `Client(StdioServerParameters(command, args, env, cwd))`. The in-memory `Client(server)` for tests. The F-21 plan's preflight and loop. The exit-code table in docs/plans/INDEX-phase-1.md.
- **Test scenarios.**
  - A stub MCP server with a `search` tool, on the in-memory client. The Map adapter sends only the question. It reads the paths and the lens statuses from the JSON text.
  - A stub MCP server with a `codebase-retrieval` tool: the Augment adapter sends `information_request` and `directory_path`.
  - A stub server whose tool raises: the call is `error`, it is a miss, and the loop goes on.
  - A fake ask function that never returns: the call is `timeout` with its elapsed time, and the loop goes on.
  - A stub server that returns text with no paths and no "nothing found" wording: the run stops with exit 1, and no record is written. The answer is in a file in the scratch folder, and stderr names that path, the tool, and the slug.
  - A stub Map server whose vector lens says `skipped`: the run stops with exit 1, and no record is written.
  - With three tools and four questions, the first tool changes from one question to the next. Each tool is first at least once. Each tool gets one call for each question.
  - The ripgrep baseline, on a temporary folder of small files: the file that holds two question words ranks above the file that holds one. A stopword in the question reaches no `rg` call. The test is skipped, and the skip names ripgrep, when `rg` is not installed.
  - The preflight, on temporary git repos, exits 2 before any ask function runs, for each of these:
    - a commit mismatch, or a missing expected file;
    - a change in `src/`, or a change in `benchmark/compare.py`;
    - a missing key, or a tool that is not installed;
    - a scratch folder inside the repo;
    - a named tool with no build sample.
  - Without the token flag, the fake counter is never called, even when a key is set. With the flag and no key, the preflight exits 2. With the flag and no `token_model`, the preflight exits 2.
  - A fake counter that fails on one answer: the record holds no token count for any tool, and the summary says so first.
  - The environment that the helper builds holds only the keys that the adapter names. This holds for a server, for a first-index step, and for `rg`.
  - The Semble adapter's environment sets `SEMBLE_CACHE_LOCATION` to a folder inside the scratch folder.
  - A fake child that prints a fake key's value on its error output. The harness prints none of it. It exits 1 and names the key by name only. The same holds for a fake first-index report in `build`.
  - A tool that is not named for the run is absent from the record.
  - `build`, with a fake first-index step: the sample holds the wall time, the date, the tool version, the command with placeholders, and the three report fields.
  - `build` on a clone that holds `.conv-map/` refuses Map, names the folder, and exits 2.
  - `build` with a fake adapter whose index already exists refuses that tool, calls no clear step, and deletes nothing.
  - `run` never calls a first-index step. With no sample for a named tool, it exits 2 and says to run `build`.
  - A trial with `--set` and another set file writes no record and no log line.
  - A fake interrupt during the loop. No record is written, and the exit code is 1. The log holds a `started` line with no `completed` line.
  - Each command: its result goes to stdout, and its progress and errors go to stderr.
- **Verification.** The tests pass in the default suite with no key and no network. The first real start of each server happens in the run unit.

### The page and the README section, rendered from the data (F-24)

- **Goal.** A page and two README regions whose tables come from the two data files, with the method and the limits written by hand.
- **Requirements.** The record and the page requirements. Shared decision 5 (a number is measured or it is absent), shared decision 6 (no early claim about Augment), and shared decision 7 (one source for each fact).
- **Dependencies.** "The feature table as one data file" and "The set loader, the scoring, and the record".
- **Files.** `benchmark/compare.py` (the `render` command, `benchmark_rows`, and the constant `PRIVATE_NAMES`), `docs/COMPARISON.md`, `README.md` ("First index", "How Map compares", and the Docs table), `AGENTS.md` (a row in the doc table), `STATUS.md`, `tests/test_compare.py`.
- **Approach.**
  - `render` builds the tables from `load_features`, `load_record`, and `benchmark_rows`. It writes each one between two marker comments.
  - It exits 2 and writes nothing when a marker pair is missing or repeated, or when a data file fails its loader.
  - `benchmark_rows` returns the row shape under "The data contract". The page prints the `text` of each cell. The `values` are for the site of F-25 (the project site).
  - The feature table has one row for each tool. The text of a cell is the link to its source. A source that is a repo path becomes a link relative to the file that `render` writes. A cell with no source says "not verified" and has no link. Each row ends with one "Checked" column, which holds the oldest check date of the row.
  - The benchmark table lists only the tools in the record. Under it, a "Not run" list names every other tool, each with its reason.
  - Before the first run there is no record. The page then says that no run is published yet. Each tool on the run list is in the "Not run" list with that reason.
  - Rows keep the order of `features.toml`. No cell is marked as best.
  - Under the benchmark table, the page prints the facts of the run. They are the run date, the harness command, the repo and its commit, and the set's commit and hash. They are also "seen set" or "unseen set", the machine, the network note, and the token label. For each tool, they are its version and its start command. For each index sample, they are its date, its version, and its command.
  - `docs/COMPARISON.md` has ten parts, in this order:
    1. What this page is, in two lines, with the fixed Augment sentence.
    2. The summary sentence, written by hand.
    3. The benchmark table, then the facts of the run.
    4. The "Not run" list.
    5. How to read the table, with the limits right after it.
    6. The feature table.
    7. The method.
    8. The ripgrep baseline rule, with its stopword list.
    9. How to run it again.
    10. When it is run again, and how to report an error. A vendor or a reader opens an issue in this repo. The line holds no address, because the repo URL has one source (shared decision 2).
  - The limits say what the benchmark does not show:
    - one repo, and one language, where Map parses by syntax (it uses line windows elsewhere);
    - thirty questions, in plain words only, so exact-name lookups are not measured;
    - hits by file at depth five, not by line;
    - one call, not an agent loop, so an agent with grep and read tools is not measured;
    - exact search and symbol lookup are not compared;
    - times from one machine and one network, and one index build sample;
    - one tokenizer, and default settings for every tool, so default answer sizes differ;
    - expected files are never tests or docs. Map ranks test and Markdown chunks a little lower by design, and Semble's README says that it ranks test files lower too. A tool that returns test files spends part of its five files on answers that cannot be hits. That rule works against the ripgrep baseline, because a large share of the Ruby files in the pinned repo are tests;
    - Map's weight for test and Markdown chunks was set on an earlier set of questions, which is not public (`src/converse_map/search.py`). No other tool on the list was tuned by this project;
    - with thirty questions, a gap of a few hits between two tools can be chance;
    - for a hosted tool, the record names the version of the client only. The service behind it can change with no new version.
  - These limit lines carry no count of their own. The counts behind them are planning facts: 553 of the 1,444 `.rb` files at the pinned commit are in test and spec folders, the earlier set had 43 questions, and one question is about three percent of the score.
  - The limits state Map's gaps. Syntax chunks miss Rails magic such as callbacks and `send` (risk R2). A language server is thinner than RubyMine (risk R6). Map needs a paid key, and it sends code to OpenRouter.
  - The page carries one fixed sentence: "This page does not say that Map replaces Augment, because only the Augment comparison (F-21 in docs/PRD.md) decides that." No other sentence on the page or in the README regions holds both "replace" and "Augment".
  - The README gains a section "How Map compares". It sits after "What leaves the machine" and before "Stack" (shared decision 12 names the place). It holds a short table and a link to the page, and no code block. The Docs table gains a row.
  - The short table has four columns: the tool, the hits, the median query time over all calls, and the characters returned. A fifth column holds the tokens, only when a count was made. With no record, the section says that no run is published yet.
  - In the README section "First index", replace the sentence that quotes the Miela build. The new text holds no number. It says that a first build sends the repo's code to OpenRouter and costs money. It says that the summary shows the real tokens and cost.
  - Add a second marker pair in "First index" for the first-build sample. `render` leaves it empty until the record holds a measured Map index sample.
- **Patterns to follow.** The doc-table rows in README.md and AGENTS.md. The What, Why, How opening of the other docs. The README table test in `tests/test_walk.py`, which proves that a README copy matches the code.
- **Test scenarios.**
  - The committed page and the committed README regions equal the render of the two committed data files. A changed number in the record makes the test fail.
  - With no record, the page says that no run is published yet, and each run-list tool is in the "Not run" list.
  - A tool that is in the table and not in the record is in the "Not run" list with the table's reason. It has no row in the benchmark table.
  - A tool with a failed-call count of 2 shows that count beside its hits.
  - Two tools swap their numbers: the rendered rows keep their order and their format, and only the numbers move.
  - A missing token basis renders as "not counted" in the token column of the page, never as 0 and never as blank. The README short table then has no token column.
  - An index sample with the status "not reported" renders those words with its reason.
  - Each tool's version and start command, the run date, and the harness command are on the rendered page. Each index sample's date, version, and command are there too.
  - The first-build region of the README holds the Map sample's seconds, tokens, and cost, with its date, version, and command. With no record, the region is empty.
  - The rendered page holds the fixed Augment sentence. A page with another sentence that holds "replace" and "Augment" fails the test. The test reads the whole README section "How Map compares" too, with its hand-written lines. A line there, other than the fixed sentence, that holds "replaces" and "Augment" fails.
  - A feature cell marked "not verified" renders those words with no link. A sourced cell renders as a link. The "Checked" column holds the oldest date of the row.
  - A feature cell with the source `README.md#install` renders in `docs/COMPARISON.md` as a link to `../README.md#install`.
  - `benchmark_rows`, on a synthetic record: a measured `hits` cell holds `values` with `count` and `of`, the `text` "22 of 30", and its version, date, and command. A token cell with no count holds `values` of `None`, the phrase "not counted", and a reason. With a record of `None`, each cell holds "not run".
  - The headings of the committed page are in the order of the ten parts.
  - A page with a missing marker: `render` exits 2 and changes no file.
  - No private name is in the page, the README regions, `features.toml`, the record, the run log, or the question set. The test reads each of these files that exists. It reads the deny list from `PRIVATE_NAMES` in the harness file, and it keeps no list of its own. The match ignores letter case. It also fails on a home folder path.
- **Verification.** The page reads top to bottom with no number that the data files do not hold. The drift test passes. The README section "First index" holds no number from a private repo.

**F-24 question set.** One pull request. Waits on: David's choice of repo. It is its own pull request because the answer key stays unmerged until the run, as in F-21.

### Draft the public question set from merged pull requests (F-24)

- **Goal.** Commit thirty questions with their expected files on the branch `eval/f24-questions`. The set is pinned to one commit of the public repo. David approves it before any tool answers it.
- **Requirements.** The benchmark requirements. The guard against tuning.
- **Dependencies.** David's choice of the public repo and its commit (see "Decisions for David"). None in code. The loader checks the file's shape later.
- **Files.** `benchmark/public/questions.toml`, on the branch `eval/f24-questions`. `STATUS.md`.
- **Approach.**
  - Draft in a session with no MCP servers connected, as the F-21 plan describes. Use git, the GitHub CLI, and file reads only. Ask no tool on the run list about the repo.
  - This machine has user-scope MCP servers for two tools on the run list: `auggie` and `semble` (checked on 2026-11-10). A normal session loads both. The empty MCP config of the F-21 plan shuts out both. Before the first question, confirm that the session lists no MCP server.
  - A plain `git grep` or `rg` for a known name is allowed, to confirm an expected file. The words baseline rule is never run on a question.
  - Use a clean clone of `rubygems/rubygems.org` at the pinned commit.
  - List the merged pull requests up to that commit. Skip dependency bumps, and skip pull requests that change only docs, tests, CI, or config.
  - Pick pull requests whose goal names behavior that lives in code and still exists at the pin. Spread the picks across areas and across months. Take at most one question from one pull request.
  - Write each question as an agent asks it while planning, in plain words. A question never holds an expected file's base name, or the main class or method name from the diff.
  - Name the one to three files that hold the behavior, confirmed by reading the code at the pin. Tests, migrations, schema dumps, lockfiles, and generated files are never expected files.
  - Each entry holds a slug, the question, the expected files, the source pull request number, and one line on why those files hold the behavior.
  - The header holds `repo`, `commit`, `drafted_on`, `drafted_with`, and `hit_depth = 5`. It holds `token_model` when David allowed the token count.
  - Commit on the branch and open a pull request. David reviews and edits the set there. He does not merge it yet.
  - David approves with a comment on the pull request that says: "Approved at" and the full id of the head commit. David types that comment himself. No agent writes it.
  - A commit after that comment needs a new approval comment.
  - When "F-24 table, harness, and page" is merged, run the set loader of the harness on the file, with one `uv run python` line. Do it before David approves, if the harness exists by then. Put the output in the pull request text. A fix after the approval needs a new approval comment. This step adds no command to the harness.
- **Test expectation: none.** This unit is data. The set loader checks its shape in this pull request when the harness exists, and again in the run's preflight.
- **Verification.** The pull request holds David's approval comment for its head commit, and it is not merged. Every entry has one to three expected files that exist at the pin. No question holds an expected file's base name. When the harness exists, the pull request text holds the result of the set loader.

**F-24 run and record.** One pull request. Waits on: "F-24 table, harness, and page" merged, the approved question set, and F-18 (symbol lookup) merged. It also waits on the record of F-21 (the Augment comparison), and on David's decisions on terms, accounts, spend, and tokens. It is its own pull request because the harness and the table can exist before the run can.

### Run on the public repo and commit the record (F-24)

- **Goal.** Run the harness once, in one session, and commit the question set, the record, the run log, and the rendered page.
- **Requirements.** All requirements of the Product Contract.
- **Dependencies.** All units above. F-18 (symbol lookup) merged. The record of F-21 (the Augment comparison) committed.
- **Files.** `benchmark/public/questions.toml` (merged from `eval/f24-questions`), `benchmark/public/record.json`, `benchmark/public/runs.jsonl`, `benchmark/public/features.toml` (facts checked again), `docs/COMPARISON.md`, `README.md`, `docs/PRD.md` (F-24 links the page), `docs/plans/INDEX-release.md` (the worklist lines), `STATUS.md`.
- **Approach.**
  - Merge `eval/f24-questions` into this branch. Put the link to David's approval comment in the pull request text.
  - Make a scratch folder outside this repo. Clone the public repo at the pinned commit into it.
  - Name the tools for the run. A tool that David has not cleared is left out, and it says "not run" with that reason.
  - David starts `build` once on the clean clone, in his own terminal, with the keys in that shell. No agent starts `build` (shared decision 4).
  - `build` deletes nothing. If it refuses a tool, the person clears that index and starts `build` for that tool again.
  - Run the harness, with the token flag if David allowed the count.
  - If the run stops on a parser gap, read the saved answer and fix the parser. Commit the fix and the run log, then start again. A parser is not Map, so the set stays unseen.
  - Do not change Map between the first answer and the commit of the record. The run log shows it, because a new Map source commit makes the next run say "seen set".
  - A completed run is the record. If it must be thrown away, stop and ask David.
  - Check that the set commit in the record equals the commit that David approved.
  - Render the page and the two README regions. Write the summary sentence by hand. It reports each number where Map is behind.
  - The first-build region in the README section "First index" now holds the public repo's measured build, from the record.
  - Check each feature cell and each tool's terms again, and update the check dates.
  - Keep the fixed Augment sentence in every case. A sentence that states the F-21 verdict is David's call, and it never carries a number from Miela (shared decision 5).
  - Record the spend of the run in the pull request text: Map's index cost from its report, and any vendor charge that the vendor shows.
  - After the record is committed, clean up the copies at other parties. David does each step, because each one deletes data, and the harness deletes nothing.
    - claude-context: `clear_index` for the clone removes its collection.
    - Augment: a step that removes an uploaded index is not verified. If its docs give none, the pull request text says that the copy stays.
    - The scratch folder, with the Map index and the Semble cache, is the person's own to remove.
- **Test expectation: none.** This unit is a run and a document. The units above test its logic.
- **Verification.** The set, the record, the run log, and the page are committed in one pull request. The numbers on the page equal the record. The record names every version, the date, and the command. The set commit in the record equals the approved commit. No file of this pull request holds a snippet, a local path, a private name, or a key value. Nothing was made public.

---

## Verification Contract

| Check | When | What it proves |
|---|---|---|
| `uv run pytest` | Every commit | The loaders, the scoring, the adapters with stub servers, the loop, and the render work with no key and no network |
| The drift test, inside the suite | Every commit | The page and the README regions match the two data files |
| The proof test, inside the suite | Every commit | Each number on the page has its tool version, its date, and its command. A record without them does not load. |
| The fixed-phrase tests, inside the suite | Every commit | A tool that was not run says "not run". No cell is blank, and no cell holds a guess. |
| The private-data tests, inside the suite | Every commit | No snippet, local path, private name, or key value is in the record, the run log, the page, the README regions, or the table |
| The Augment sentence test, inside the suite | Every commit | The page holds the fixed sentence, and no other sentence claims that Map replaces Augment |
| The key and index guards, inside the suite | Every commit | A child gets only its own keys. `build` deletes nothing. `run` starts no first index. |
| The review gate in AGENTS.md | On each pull request head | The change passed the repo's review lenses |
| The harness preflight | At the start of the run | The set, the clone, this checkout, the keys, the tools, and the build samples are what the record will claim |
| The harness run on the public clone | Once, in the run unit | The committed record comes from the frozen set and the recorded versions |
| A read of the page by David | Before the run's pull request merges | A loss is shown, the limits are stated, and no line claims that Map replaces Augment |

The harness never runs in CI. It needs keys, paid calls, and the network.

Each acceptance sentence of F-24 in docs/PRD.md has a unit and a check:

| Acceptance sentence | Unit | Check |
|---|---|---|
| "A feature table and a benchmark record are committed." | "The feature table as one data file". "Run on the public repo and commit the record". | The committed table loads in the suite. The run's pull request holds the record. |
| "The benchmark uses a public repo, so the questions and the expected files can be published." | "Draft the public question set from merged pull requests". "Run on the public repo and commit the record". | The preflight checks the clone against the set's repo and commit. The private-data tests pass. |
| "Each number names the tool version, the date, and the command that produced it." | "The set loader, the scoring, and the record". "The page and the README section, rendered from the data". | The proof test. |
| "A loss for Map is shown the same way as a win." | "The page and the README section, rendered from the data". | The swap test in the render tests. David's read of the page. |
| "A tool that was not run says "not run", never a guess." | "The page and the README section, rendered from the data". | The fixed-phrase tests. |
| "No private repo's paths or code appear." | "The set loader, the scoring, and the record". "The page and the README section, rendered from the data". | The private-data tests. |
| "The page does not say that Map replaces Augment until the F-21 record meets the bar." | "The page and the README section, rendered from the data". | The Augment sentence test. David's read of the page. |

---

## Definition of Done

- The F-21 plan and both indexes agree with this plan. That commit exists before any harness file.
- `benchmark/public/features.toml` has an entry for every tool in the tool screen. Each fact has a source and a check date, or says "not verified". No cell holds a vendor's performance claim or a cost estimate for one query.
- `benchmark/compare.py` is the harness of F-24. Its tests use synthetic data and stub servers, and the default suite passes with no key and no network.
- The question set has thirty entries, a pinned commit, `drafted_with`, and `hit_depth`. David approved one commit of it, with a comment, before any tool answered it.
- `benchmark/public/record.json` comes from one run of every named tool. It names each version, the date, the command, the machine, and the set's commit and hash. Each index sample names its own date, version, and command.
- `benchmark/public/runs.jsonl` names each run that asked a question, and the record's "seen set" or "unseen set" follows from it.
- `docs/COMPARISON.md` and the two README regions match the data files, and the drift test proves it.
- A tool that was not run says "not run" with its reason. Every other empty cell says "not counted" or "not reported", with its reason.
- The page has the method, the ripgrep baseline rule with its stopword list, the rule for a new run, one line on how to report an error, and the limits. It states risks R2 and R6. It carries the fixed Augment sentence.
- No committed file of this plan holds a snippet, a local path, or a key value. No such file holds a private name, with one exception: the deny list `PRIVATE_NAMES` in the harness file. The README section "First index" holds no number from Miela.
- `build` deletes nothing, and `run` starts no first index. A test proves each one.
- Nothing is public. docs/PRD.md, docs/plans/INDEX-release.md, and STATUS.md link the page.
- The diff holds no debug code and no abandoned attempts.

---

## Open Questions

- **Blocks the run, not the first part: Augment's terms.** See "Decisions for David".
- **Blocks the run, not the first part: accounts and spend for claude-context and Augment.** See "Decisions for David".
- **Blocks the run, not the first part: the token count and its model.** See "Decisions for David". Until David answers, the page shows characters only.
- **Blocks the run, not the first part: what happens if the record of F-21 (the Augment comparison) never comes.** See "Decisions for David".
- **Blocks the question set: the choice of repo.** See "Decisions for David".
- **Blocks nothing: list prices in the feature table.** See "Decisions for David". Until David answers, a cost cell holds words and a link.
- **Blocks the public repo, not any part of this plan: private names, git history, and the plan files.** See "Decisions for David", and "Before the repo is public" in docs/plans/INDEX-release.md.
- **Blocks the run, not the first part: a screen of three more tools.** They are GitHub Copilot's code search, and the codebase index of Kilo Code and of Roo Code. See "Decisions for David".
- **Deferred to the trial by hand: answer formats and input names.** The trial and the warm-up confirm three things for Augment, Semble, and claude-context. They are the answer format, the "nothing found" wording, and the input names. Planning calls no tool.
- **Deferred to the trial by hand: the documented Augment flag.** The help of `auggie` 0.36.0 does not list `--mcp-auto-workspace`. The trial shows whether the installed version accepts it. The harness does not use it.
- **Deferred to the run: a cold index build on a hosted tool.** Augment's index is hosted, so its index build cell says "not reported", with that reason.
- **Closed in part: which Ruby files Semble reads.** `semble file-types` on version 0.7.3 lists `.rb`, `.rbs`, and `.erb` as code. It does not list `.rake`, `.gemspec`, or `.ru`. One point stays open: whether its tree-sitter chunks follow Ruby syntax. The feature table says "not verified" for that point.

---

## Decisions for David

Decided on 2026-11-10:

- Part two of F-21 (the Augment comparison) uses this plan's harness. The first unit amends the F-21 plan and docs/plans/INDEX-phase-1.md before any harness code exists.
- The folder is `benchmark/`: `benchmark/compare.py`, `benchmark/public/`, and `benchmark/augment/` for F-21. This plan and the F-25 plan already use that name. The first unit changes each path in the F-21 plan.

Each open row below is David's call. Each row says what waits for it.

| Decision | Recommendation | Why |
|---|---|---|
| May Augment's results be run and published for this comparison? Section 1.6(d) of its terms bars use of the output to inform a competing product. Section 5.1 defines Confidential Information. Section 5.2 forbids its disclosure without written consent. Section 5.3 says that the Solution is such information. The same clauses may bear on F-21 (the Augment comparison). | Ask Augment in writing, or ask a lawyer, and answer yes or no before the first public run. If the answer comes later, Augment needs a full new run. On the same set, that run says "seen set" for every tool, and unseen numbers need a fresh set of thirty questions. | The terms have no benchmark clause, so the general clauses decide, and a plan cannot read them for you. F-24 names Augment first, so a first run without it loses the main comparison. |
| Which public repo, and which commit? This gates the question set. | `rubygems/rubygems.org` at `3ae440b41da32e3e4b07da52d2cfe4ccf8251891`. | It is an MIT Rails app of the same kind as Miela, with 345 merged pull requests to draw questions from. |
| Which tools run? | Map, the ripgrep words baseline, and Semble for certain. Augment after the terms are cleared. claude-context after you choose its setup in the next row. Fix the list before the first run. A tool that joins later needs a full new run, and a fresh set for unseen numbers. | These are the tools that a script can call fairly with a plain question. |
| With which setup does claude-context run? Shared decision 9 is about a user of Map. An account of your own for one benchmark run is your decision. There are three choices. (a) Its README setup, with an OpenAI key and a new Zilliz Cloud account. The run sends the public repo's code to both, and a reader who runs the benchmark again needs both too. (b) The local setup of its FAQ, with Milvus in Docker and Ollama for embeddings. It needs no account and no key. (c) "not run". | Choice (a), if you accept one free vector store account and a few cents of embeddings. Else choice (c). The page names the setup that ran. | Choice (a) is the setup that its README gives first, so it is the tool as most people run it. Choice (b) uses another embedding model than the README default. So it tests a setup that the vendor does not lead with. It was not tried on this machine. The cost is a planning estimate, not measured. |
| Does JetBrains Context get a further screen for a later run? | Not for the first run. Keep it in the feature table, with "not run". Screen it again when its call interface and its terms are known. | It is the same kind of tool as Map. But it is in early access, it needs a JetBrains AI subscription, and no call that a script can make was found. |
| Do GitHub Copilot's code search and the codebase index of Kilo Code and of Roo Code get a screen? | Not before the first part. Screen them before the run, when the tool list is fixed. Until then they have no row, and the tool screen says that they were not screened. | A review named them, and nobody checked them. A tool that is absent with no reason looks like a choice, so the screen must happen before the numbers are public. |
| How much may a run spend? | Approve about 32 Augment calls: one in `build`, one warm-up, and thirty questions. Augment's own estimate puts that at about $1 to $2. Approve about $1 of OpenRouter embeddings. | Each question is asked once. Both sums are planning estimates, not measured, and they never appear on the page. Miela's first build cost $0.29 (README.md, read on 2026-11-10). |
| May the feature table quote a list price or a documented limit, with its source and its check date? Shared decision 5 says that a number is measured or it is absent. | Yes. The first unit then adds one sentence to shared decision 5. Until you answer, shared decision 5 does not change, a cost cell says in words how the tool bills, and it links the price page. The same question is in the "Decisions for David" table of docs/plans/INDEX-release.md, because F-23 (install in one step) and F-25 (the project site) show quoted facts too. | The F-24 story asks what each tool costs. A list price is a quoted fact, not a measurement, so the shared decision must say that it is allowed. |
| May the page show token counts from Anthropic's count endpoint? Anthropic calls that count an estimate, and shared decision 5 rules estimates out. The harness would send answers from the public repo to Anthropic. | Yes, with the label that names the endpoint, the model, and the word "estimate". Shared decision 5 then gains one sentence on token counts. Until you answer, shared decision 5 does not change, and the page shows characters only. | The endpoint is free, and the code is public. A count from a named tool for a named model can be run again. Characters alone do not show what an agent pays. |
| Which model id counts the tokens? | The Claude model that your agents use for planning when the set is drafted. Write its exact id in the set header before you approve the set. | The count for the same text changes by about 30 percent between model generations, so the model must be fixed before any run. |
| Do vendors get notice before a release of the numbers? | Yes. Send each vendor on the run list the record and the command one week before. | It costs little, and it lowers the risk of a dispute. A vendor's reply is not quoted on the page. |
| If the F-21 record never comes, may the public run go ahead without it? | Yes, after F-18 (symbol lookup), with Augment shown as "not run" and the fixed Augment sentence kept. Augment can then join only through a full new run, with a fresh set for unseen numbers. | The other tools can still be compared, and no claim about Augment is made. |
| After an F-21 pass, may the page state that verdict? | One sentence, with no number and no path from Miela. | Shared decision 5 keeps Miela's numbers out of public pages. Shared decision 6 allows the claim only after the bar is met. |
| Which names are on the one list of private names? The list is `PRIVATE_NAMES` in the harness file. The test of this plan and the site check of F-25 (the project site) both read it. | Start with "Miela", "miela_app", and "Ablefy". Add each other name that must stay off a public page. This row does not gate the first part, because you can add a name at any time. | With one list, a name that you add reaches both checks. The list itself holds those names in a file that stays, so it is part of line 2 of "Before the repo is public" in docs/plans/INDEX-release.md. |
| What happens to git history before the repo is public? A commit that removes a file keeps it in history and in the merged pull request. That holds for the F-21 data with its Miela paths, and for the Miela build figures that this plan takes out of the README. | Decide it with line 3 of "Before the repo is public" in docs/plans/INDEX-release.md, when you plan the public date. The two choices are a private repo for the F-21 set and results, or a rewrite of the history. This plan assumes no answer. The row gates the public repo, and no part of this plan. | The acceptance of F-24 says that no private repo's paths appear. Shared decision 5 says that the F-21 paths are not republished. A removal commit alone does not meet either one. |
| Do the plan files under `docs/plans/` go public with the repo? This plan holds vendor claims, cost estimates, and Miela figures. | Decide it with line 2 of "Before the repo is public". If the plans stay, remove the Miela figures and the vendor estimates from this plan first. The row gates the public repo, and no part of this plan. | A plan is not the comparison page, and no test reads it. So nothing stops a vendor claim or a Miela number in a plan from going public. |
| When do the page and the README table become public? They go out with three targets: the repo, the package registry (the README is the package description), and the site of F-25 (the project site). | The repo first, then the site. The package is a follow-up of F-23 (install in one step), at any time after the repo. Each target needs your typed confirm. Before the repo, each line of "Before the repo is public" in docs/plans/INDEX-release.md is true, or you say that it can stay. | Shared decision 1 names each target, and each one needs its own confirm. The site needs only a public repo. |
