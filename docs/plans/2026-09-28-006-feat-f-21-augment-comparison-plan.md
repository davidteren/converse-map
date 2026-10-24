---
title: F-21 The Augment comparison - Plan
type: feat
date: 2026-09-28
origin: docs/PRD.md
artifact_contract: ce-unified-plan/v1
artifact_readiness: implementation-ready
product_contract_source: legacy-requirements
execution: code
---

# F-21 The Augment comparison - Plan

## Goal Capsule

- **Objective:** Commit a record that says, with numbers, whether CodeGrasp's `search` tool meets the Augment bar on Miela. This record is the F-21 (the Augment comparison) evidence that hard rule 7 in AGENTS.md waits for.
- **Authority:** AGENTS.md first, then docs/PRD.md, then the shared decisions in docs/plans/INDEX-phase-1.md, then this plan.
- **Execution profile:** Two parts. Part one, the question set, needs no code. It lands on the branch `eval/f21-questions` with a pull request that David approves but does not merge yet. Part two, the run and the record, lands last in Phase 1, after F-18 (symbol lookup). Its one pull request merges the question-set branch together with the harness, the results, and the record.
- **Stop and ask David when:** an expected file cannot be confirmed at the pinned Miela commit; the Augment server or its answers differ from this plan in a way the harness cannot handle; a result tempts a change to CodeGrasp before the record is committed; or the run would need clearly more than about 31 Augment calls.
- **Tail ownership:** David approves the question set in its pull request. David merges the part-two pull request, which carries the set, the harness, the results, and the record. Any switch away from Augment is David's decision, outside this repo.

---

## Product Contract

### Summary

Part one drafts thirty "where is this handled" questions from merged Miela pull requests, each with its expected files, pinned to one Miela commit and scored at a fixed depth of five files. The set waits on its own branch, approved but unmerged, so nobody who builds CodeGrasp reads it.

Part two runs both tools on that commit over MCP with one small harness, from this checkout. It scores them against the Augment bar with one failure rule for both tools, and commits the data and a record that opens with a pass or fail verdict.

### Problem Frame

Augment is the context tool today. docs/PRD.md says CodeGrasp does not replace it until a written, same-question comparison shows CodeGrasp is equal or better on hits, query time, and tokens returned. Vendor numbers do not count (risk R1, vendor quality claims; rule 4 in docs/CONTEXT.md). Without a fixed question set and a scripted run, any claim about CodeGrasp's quality is a guess. A guess could drop a working tool too early, or keep paying for one too long.

The comparison is only worth its verdict if the verdict cannot drift toward pass. So the answer key stays out of reach of the people and agents who build CodeGrasp, the failure rules treat both tools the same, and the record says which code answered and how it read each phrase of the bar.

### Requirements

**The question set**

- The first set is on Miela, and the right file for each question is written down before either tool is run (the Augment bar in the docs/PRD.md overview).
- The questions come from merged Miela pull requests, and David approves the list before any tool runs (INDEX decision 3, the question source).
- The question list and the expected files are committed (F-21 acceptance).

**The run**

- The same questions run on the same repo against Augment context retrieval and against CodeGrasp (F-21 story; the EP-04 story "Run the same questions against Augment and CodeGrasp").
- For each question, the record holds whether the right place is in the top results, how long the answer took once the index exists, and how many tokens came back (the Augment bar; F-21 acceptance).
- The first full index build is not part of the timing (the Augment bar).
- CodeGrasp answers through MCP, the way an agent calls it (goal G1, replace Augment through MCP only after the bar is met).

**The bar and the record**

- CodeGrasp hits at least as many questions as Augment. On the questions both hit, it does not return more tokens for a weaker answer. Its query is not slower (the Augment bar).
- The results and the verdict are committed. A build that has not run this comparison is not the Augment replacement (F-21 acceptance).
- Augment stays the context tool until the record meets the bar (hard rule 7 in AGENTS.md; the Phase 1 exit line in docs/ROADMAP.md).
- The pass rule is this comparison, not a vendor claim (risk R1; docs/CONTEXT.md rule 4).

**Guards**

- No one tunes CodeGrasp against these questions. The set stays on its own branch until the run, so the builders of EP-03 (the local index) to F-18 never read it.
- A pass counts as the Augment bar only on a set that no earlier CodeGrasp run has scored. A rerun on a seen set says so in its verdict.
- A run with a failed call on either side cannot pass.
- The record names the code that answered: the CodeGrasp commit and version, started from this checkout.
- Only F-21 calls Augment. The default suite runs with no key and no network (INDEX shared decisions; the Tests section of AGENTS.md).
- `OPENROUTER_API_KEY` comes from the environment and never appears in output or in a file (hard rule 5, secrets stay out). The same holds for an Anthropic key used for token calibration.
- CodeGrasp writes only `.codegrasp/` in the repo it indexes (hard rule 4, no writes into a target repo's source).
- A failed call, a timeout, a parser gap, and a skipped lens each get their own report line, never a quiet pass (hard rule 8, a skip is not a pass).

### Scope Boundaries

- The comparison scores CodeGrasp's `search` tool against Augment's `codebase-retrieval` tool. Exact search (F-17) and symbol lookup (F-18) answer different questions and are not compared. The record says so.
- A hit is scored at the file level, at a fixed depth of five distinct files. Whether an expected file appears anywhere in the answer, and the rank of the first right file, are recorded but not scored.
- One repo: Miela. More than one repo has no feature id.
- Pointing the planning skills at CodeGrasp after a pass is David's decision, outside this repo.
- The harness is not part of the `codegrasp` package, and it never runs in CI.

#### Deferred to Follow-Up Work

- A fresh question set, if CodeGrasp changes after a failing run.
- Line-range or rank-weighted scoring, if file-level hits at depth five stop telling the tools apart.
- A comparison of the one context call in docs/CONTEXT.md, once docs/PRD.md gives that call a feature id.

### Sources

- docs/PRD.md: the Augment bar in the overview, F-21, goal G1, risk R1.
- docs/EPICS.md: the EP-04 comparison story.
- docs/ROADMAP.md: the Phase 1 exit line.
- AGENTS.md: hard rules 4, 5, 7, and 8, and the Tests section.
- docs/plans/INDEX-phase-1.md: decision 3, the checked facts for auggie and the MCP SDK, the MCP tool rule (one compact JSON text block, which is what the model reads; `structuredContent` repeats it for client code), the result shape (`found_by` on hits), and the status shape (`state`).
- Miela, checked on 2026-09-28: 297 merged pull requests that are not dependency bumps, since 2026-02-08, and 204 of them are feat, fix, or refactor. One feature pull request (number 754) touched more than twenty files.

---

## Planning Contract

### Key Technical Decisions

- **Thirty questions.** Each question is then about three percent of the score, so a gap of two or three questions shows. A median over thirty timings is stable. David can review thirty entries in one sitting, and thirty Augment calls keep the credit cost small. Ten questions would swing too far on one miss. A hundred would cost review time and credits for little gain.
- **Questions drafted with no MCP servers.** The drafting agent uses git, the GitHub CLI, and file reads only, in a session with no MCP servers connected. For Claude Code, that is `claude --strict-mcp-config --mcp-config` with a file that holds an empty `mcpServers` object. So neither tool shapes the answer key. The set carries a required header field `drafted_with`, for example "git, gh, file reads; no MCP servers". The loader checks it, and the record quotes it.
- **The answer key waits on a branch.** The set is committed on the branch `eval/f21-questions`, with a pull request that David approves but does not merge. The builders of EP-03 to F-18 work from `main` and never see it. Part two merges the branch. The record names the EP-04 (search) merge commit and the question-set commit, so a reader can see that the set existed before search was finished and before any run.
- **Expected files hold the behavior.** Each question names one to three files where the behavior lives. A feature pull request can touch twenty files, and most of them are not the answer. Tests, migrations, schema dumps, lockfiles, and generated files are never expected files.
- **Plain words in questions.** A question never contains an expected file's base name as written, such as `invoice_keys_controller`. It also avoids the main class or method name from the diff. Domain words are fine. Otherwise the run measures exact text matching, not meaning.
- **One pinned Miela commit.** The set records the Miela commit where each expected file was confirmed. The run uses a clean clone of Miela at that commit, in a scratch folder outside both repos. The answer key stays true while Miela moves on. CodeGrasp's `.codegrasp/` folder lands in the clone, not in David's working checkout.
- **A fixed hit depth of five.** The PRD asks whether the right place is "in the top results". The set holds `hit_depth = 5`, written before any run. A hit means an expected file is among the first five distinct files of an answer, for both tools. The same depth makes answers of different sizes comparable, and five files is about what an agent opens before it acts. Whether an expected file appears anywhere in the answer, and the rank of the first right file, are recorded as unscored columns.
- **TOML for the set, JSON for the results.** The standard library reads both (`tomllib` and `json`). TOML is easy for David to review and edit by hand.
- **One harness, both tools over MCP, CodeGrasp from this checkout.** One script starts `auggie --mcp` and CodeGrasp as child servers through the `mcp` client and calls each tool the same way. The same client times both, so transport cost is equal. CodeGrasp starts as `uv run --project <this repo> codegrasp serve --repo <clone>`, so the code that answers is the code in this checkout, not whatever `codegrasp` is on the PATH. The harness adds no dependency.
- **The auggie flags are constants.** The harness starts `auggie --mcp -w <clone> --wait-for-indexing`. The implementer checks these flags by hand against `auggie --help` at the warm-up. A wrong flag fails the start, which stops the run before any timed call.
- **Count what the model reads.** CodeGrasp returns one compact JSON text block. `structuredContent` repeats that object for client code and is not a second copy for the model (EP-05, the agent connection). The harness counts the text block. It parses CodeGrasp's hits from that same text. It records raw characters for every call.
- **Calibrate tokens only when asked.** Characters divided by four is rough, and JSON and prose tokenize differently. With `--calibrate` and an Anthropic API key in the environment, the harness counts the two warm-up answers once with Anthropic's token-counting endpoint, stores each tool's characters per token, and computes each tool's tokens with its own ratio. The warm-up answers hold Miela code, so the flag is the opt-in: without it, nothing goes to Anthropic, even when a key is set. Without calibration, tokens are characters divided by four, and the token rule then needs a 15 percent margin. The results say which basis was used.
- **Each tool returns what it chooses.** CodeGrasp answers with its own default limit, and Augment decides its own answer size. The harness does not cap either tool. The depth rule scores hits, and the token rule prices a longer answer.
- **The token rule uses a total.** The rule compares the sum of tokens over the questions both tools hit. A per-question rule would fail on one long method even when CodeGrasp is leaner overall. The per-question numbers stay in the table.
- **The speed rule uses the median.** Both tools call remote services, so single calls can stall. The median over the calls that answered resists that. The results keep every raw time.
- **Fair call order.** Each question calls both tools, and the order alternates from one question to the next. Neither tool always gets the warmer network.
- **A per-call timeout of 120 seconds.** It is one named constant. A call that passes it gets the status `timeout`, with the elapsed time. A hung call cannot stall the run.
- **One failure rule for both tools.** The run stops only on a CodeGrasp setup fault: a tool error (the text is not a result), or a vector lens that is `skipped` (no key or no vectors). Every other failure is recorded and the run goes on. An Augment call that errors or times out is a failed call. A CodeGrasp call is a failed call when it times out, or when any lens in its result is `failed` or `timeout`; its returned hits are still scored. The verdict passes only when no call on either side failed. Otherwise it is fail, with the reason "incomplete run: N Augment and M CodeGrasp calls failed".
- **Parser gaps stop the run.** An Augment answer with no paths that says nothing was found counts as an empty answer. The warm-up confirms that wording. Any other non-empty Augment answer with no paths means the parser is wrong, so the run stops with no results file.
- **A seen set cannot give the bar.** Before it scores, the harness looks in `eval/augment/results/` for an earlier run with the same `miela_commit` and the same hash of the set file. If one exists, a pass is recorded as "pass on a seen set: not the Augment bar". Only a pass on an unseen set says the bar is met.
- **A binary verdict, first.** Pass needs every rule to hold, and at least one question that both tools hit, so the token rule has evidence. Equal hit counts pass. Anything else is fail, with the reason. The harness summary and the record both open with the verdict and its one-line reason, then both hit counts, then the questions neither tool hit.

### High-Level Technical Design

The harness runs in this order. Every stop happens before a results file is written.

```mermaid
flowchart TB
  P[Preflight: set loads with drafted_with and hit_depth; clone at the pinned commit; expected files present; this checkout clean for src, pyproject.toml, uv.lock; key set; status state ready with the expected model] -->|a check fails| X[Exit 2, no call is made]
  P --> S[Start auggie and CodeGrasp from this checkout as child MCP servers]
  S -->|a server fails to start| Y[Exit 1, no results file]
  S --> W[One untimed warm-up call to each tool; token calibration when asked]
  W --> Q[Each question: call both tools, order alternates, each call timed and capped at 120 seconds, one progress line]
  Q -->|CodeGrasp tool error, CodeGrasp vector lens skipped, or an Augment parser gap| Y
  Q --> R[Score the rules at depth five]
  R --> V[Check for an earlier run on the same set]
  V --> O[Write the results JSON, print the verdict first, exit 0]
```

The rules:

| Rule | Computed as | Holds when |
|---|---|---|
| Complete run | Calls that failed or timed out, on either side | There are none |
| Hits | Questions where an expected file is among the first five distinct files a tool returned | The CodeGrasp count is at least the Augment count; equal passes |
| Tokens | Sum of tokens over the questions both tools hit, from each tool's calibrated ratio, or from characters divided by four | Calibrated: the CodeGrasp sum is at most the Augment sum. Uncalibrated: the CodeGrasp sum is at most 85 percent of the Augment sum. At least one question counts. |
| Speed | Median time over the calls that answered | The CodeGrasp median is at most the Augment median |

How this record reads the bar. The record carries this table under the same heading, so a reader sees each reading next to the PRD's words.

| PRD phrase | The rule this run uses |
|---|---|
| "whether the right place is in the top results" | An expected file is among the first five distinct files of the answer. The depth is fixed in the set before any run. Scoring is by file, not by line. |
| "CodeGrasp must hit at least as many questions as Augment" | The CodeGrasp hit count is at least the Augment count. Equal passes. |
| "how many tokens of snippet were handed back" | The tokens of the whole text a tool returns to the model. For CodeGrasp, that is its one JSON text block. |
| "it must not return more tokens for a weaker answer" | On the questions both tools hit, the CodeGrasp token sum does not exceed Augment's, with a 15 percent margin when tokens are not calibrated. Both hits count as equal answers, because scoring is by file, so this is stricter than the PRD's words: CodeGrasp may not cost more tokens even for an equal answer. |
| "how long the answer took once the index already exists" and "The query must not be slower than Augment" | The wall time of each MCP call from the same client, after an untimed warm-up. The median CodeGrasp time is at most the median Augment time. The first index build is not timed. |

### Assumptions

- The CodeGrasp `search` tool takes a `question` argument. It returns the INDEX result shape as one compact JSON text block, with `found_by` on each hit and a status for each lens. The harness sends only the question.
- `codegrasp status --json` reports `state` and `model` (EP-03 and EP-04). `state` is `ready` only when the last index run completed.
- auggie 0.36.0 accepts `--mcp -w <clone> --wait-for-indexing`, and its answer names files in a form the parser can read. The warm-up confirms both, and the "nothing found" wording.
- The auggie child finds its login through `HOME`, which the MCP client passes by default. The harness passes `OPENROUTER_API_KEY` to the CodeGrasp child only.
- One run costs about 31 Augment calls, and a few cents of OpenRouter embeddings to index Miela. With `--calibrate`, calibration makes two small calls to Anthropic's token-counting endpoint.
- A thirty-entry set is reviewable by David in one sitting.

### Open Questions

- **Deferred, not blocking:** The PRD says CodeGrasp must not return more tokens "for a weaker answer". With file-level hits at a fixed depth, both answers are equal on the questions both hit, so this plan compares tokens on exactly those questions. David can ask for a rank-aware rule instead. The results keep the rank, so a later record can use it.
- **Deferred to the run:** Augment's text format and its "nothing found" wording are confirmed at the warm-up, not now. Planning must not call Augment.

### Sequencing

Part one starts now and needs nothing built. Its pull request stays open, approved, until part two. Part two needs EP-03 (the local index), EP-04 (search), EP-05 (the agent connection), F-17 (exact search), and F-18 (symbol lookup) merged, and it runs as the last item in docs/plans/INDEX-phase-1.md. The part-two branch merges `eval/f21-questions`, so its one pull request carries the question set, the harness, the results, and the record. The question-set pull request closes as merged with it. Units "Score and verdict rules", "Live runner over MCP", and "Run on Miela and commit the record" share that pull request. Each pull request opens with What, Why, and How, as AGENTS.md asks.

### Risks

| Risk | Mitigation |
|---|---|
| Augment's text format differs from what the parser expects | The warm-up shows the format. The parser test uses a synthetic answer in that format. The run stops on an unparsed answer. |
| Network noise skews the speed rule | The median, the alternating order, the per-call timeout, and every raw time in the results. |
| Question text leaks names and favors keyword search | The loader rejects a question that holds an expected file's base name. David reviews the class and method names. |
| Characters divided by four misprices JSON against prose | Calibration with a real tokenizer, when David runs with `--calibrate`. Without it, the token rule needs a 15 percent margin. |
| CodeGrasp's text block is verbose and costs tokens | An agent pays that cost, so the harness counts it. EP-05 returns one compact JSON block. |
| A failure on one side quietly helps the other | One failure rule for both tools. A run with any failed call cannot pass. |
| The recorded commit is not the code that answered | CodeGrasp starts from this checkout through `uv run`. The preflight refuses a checkout with changes in `src/`, `pyproject.toml`, or `uv.lock`. The results record the version and the commit. |
| Private Miela data sits in this repo | The results hold paths, flags, times, and counts, never snippets. The record says the eval data comes out before this repo is made public. |
| Someone tunes CodeGrasp to the set | The set waits on its own branch until the run. A rerun on a seen set cannot claim the bar. |

### Output Structure

```text
eval/augment/
  augment_compare.py     the harness: loader, rules, calibration, run loop, MCP shell
  questions.toml         part one: on the branch eval/f21-questions until part two
  results/
    <date-time>.json     part two: one file per run
tests/
  test_augment_compare.py   synthetic data only
docs/
  AUGMENT-COMPARISON.md  the record, verdict first
```

---

## Implementation Units

### Draft the question set from merged Miela pull requests (F-21)

- **Goal:** Commit thirty questions with their expected files, pinned to one Miela commit, on the branch `eval/f21-questions`, and get David's approval before either tool answers any of them.
- **Requirements:** The question set requirements; INDEX decision 3; the guard that keeps the answer key from the builders.
- **Dependencies:** None. This is part one.
- **Files:** `eval/augment/questions.toml`, on the branch `eval/f21-questions`.
- **Approach:**
  - Draft in a session with no MCP servers connected (see Key Technical Decisions). Do not ask Augment or CodeGrasp about Miela.
  - Pin the head of Miela's default branch at drafting time as `miela_commit`.
  - List merged pull requests. Skip dependency bumps and pull requests that change only docs, tests, CI, or config.
  - Pick pull requests whose goal names behavior that lives in code and still exists at the pinned commit. Spread the picks across areas (models, controllers, interactors, jobs, library code, views) and across months. Take at most one question per pull request.
  - Write each question as an agent would ask it while planning, in plain words. Follow the plain-words decision.
  - Name the one to three files that hold the behavior, confirmed by reading the code at the pinned commit.
  - Give each entry a slug, the question, the expected files, the source pull request number, and one line on why those files hold the behavior. Do not number the entries.
  - Set the header: `miela_repo`, `miela_commit`, `drafted_on`, `drafted_with`, and `hit_depth = 5`.
  - Commit on `eval/f21-questions`, push, and open a pull request. David reviews and edits the set there and approves it. He does not merge it yet.
- **Patterns to follow:** INDEX decision 3 for the source. Read-only `git` and `gh` commands against Miela. The plain-words decision for each question.
- **Technical design:** The directional shape of the file, with an invented entry, not Miela content:

  ```toml
  miela_repo = "davidteren/miela_app"
  miela_commit = "<full commit sha>"
  drafted_on = 2026-09-28
  drafted_with = "git, gh, file reads; no MCP servers"
  hit_depth = 5

  [[question]]
  slug = "example-soft-delete"
  question = "Where does the app hide a removed record but keep its history?"
  expected = ["app/models/example.rb"]
  source_pr = 123
  why = "The scope that hides removed rows and the delete guard live here."
  ```

- **Test expectation:** none. This unit is data. The loader in "Score and verdict rules" checks its shape before any run.
- **Verification:** The pull request on `eval/f21-questions` is approved and not merged. Every entry has one to three expected files that exist at the pinned commit. No question holds an expected file's base name. The header holds `drafted_with` and `hit_depth`.

### Score and verdict rules (F-21)

- **Goal:** Pure functions that load the set, read the paths out of both tools' answers, compute the rules at depth five, check for a seen set, and produce the verdict with its reason.
- **Requirements:** The bar and the record requirements; the guards on failed calls, seen sets, and parser gaps.
- **Dependencies:** EP-03 (the package, pytest, and `pyproject.toml`). The file shape from "Draft the question set from merged Miela pull requests".
- **Files:** `eval/augment/augment_compare.py`, `tests/test_augment_compare.py`, `pyproject.toml` (the pytest `pythonpath` gains `eval/augment`, so the default suite can import the harness).
- **Approach:**
  - The loader checks: `drafted_with` present; `hit_depth` a positive whole number; required entry fields present; slugs unique; one to three expected paths; paths relative with forward slashes; and no question holding an expected file's base name.
  - Augment path extraction reads the format confirmed at the warm-up. It strips the workspace root and a leading `./`, and keeps first-seen order without repeats. The confirmed "nothing found" wording gives an empty answer.
  - CodeGrasp path extraction parses the one JSON text block and reads `hits[].path` in order, without repeats.
  - A hit means an expected file is among the first `hit_depth` distinct paths. The rank of the first right file and whether one appears anywhere are recorded, unscored.
  - A call's status is `ok`, `error`, `failed`, or `timeout`. A CodeGrasp call with any lens `failed` or `timeout` is `failed`, and its hits still count.
  - Tokens come from each tool's calibrated characters-per-token ratio when calibration ran, or from characters divided by four, rounded up.
  - Scoring follows the rules table. The seen-set check compares `miela_commit` and the SHA-256 of the set file with every earlier results file.
  - The verdict text leads with the result and its one-line reason.
- **Patterns to follow:** Pure functions tested with synthetic inputs, like EP-04's fusion unit test. The INDEX result shape: `hits[].path`, `found_by`, and `lenses[].status`.
- **Test scenarios:** All inputs are synthetic. The tests never read `questions.toml`, so they pass on `main` before the set is merged and after the eval data is removed.
  - A valid set loads. A duplicate slug, no expected file, four expected files, an absolute path, a question that holds its expected file's base name, a missing `drafted_with`, a missing `hit_depth`, and a `hit_depth` of 0 each fail, and the message names the entry or the field.
  - An Augment answer in the confirmed format yields its paths in order, without repeats, with the workspace root stripped.
  - An empty Augment answer, and one in the confirmed "nothing found" wording, yield no paths. Any other non-empty answer with no paths is flagged as unparsed.
  - A CodeGrasp text block yields its hit paths in order.
  - Depth: an expected file at the sixth distinct path is not a hit, and it is recorded as found anywhere with rank 6. A path repeated in an answer counts once toward the depth.
  - Hits: CodeGrasp 20 against Augment 19 holds. Equal counts hold. CodeGrasp 18 against Augment 19 fails.
  - Tokens: only the questions both tools hit count. A question that one tool missed does not change the sums. With no question hit by both, the rule has no evidence and the verdict is fail. On the calibrated basis, equal sums hold. On the uncalibrated basis, a CodeGrasp sum at 90 percent of Augment's fails and one at 80 percent holds.
  - Calibration: with a fake counter, each tool's ratio comes from its own warm-up answer and is applied to its own calls. Without `--calibrate`, the counter is never called, even with a key set.
  - Speed: equal medians hold. A higher CodeGrasp median fails. Failed and timed-out calls are left out of the median.
  - Failures: one Augment `error` call gives fail with the reason "incomplete run: 1 Augment and 0 CodeGrasp calls failed". A CodeGrasp call whose vector lens is `failed` while the keyword lens answered is recorded as `failed`, its hits are scored, and the verdict is fail with the incomplete-run reason.
  - Seen set: with a fake earlier results file that has the same `miela_commit` and set hash, a run that meets every rule is recorded as "pass on a seen set: not the Augment bar". With a different hash, it is a pass.
  - The verdict text starts with "pass" or "fail" and names the rule that broke.
- **Verification:** `uv run pytest` passes with no key and no network. Changing any rule's threshold makes a test fail.

### Live runner over MCP (F-21)

- **Goal:** The run loop and a thin MCP shell that check the setup, start both servers from the right code, ask every question with a timeout, and write the results.
- **Requirements:** The run requirements; the guards on secrets, writes, the recorded code, and failed calls.
- **Dependencies:** "Score and verdict rules". EP-05 (`codegrasp serve --repo PATH` and its `search` tool).
- **Files:** `eval/augment/augment_compare.py`, `tests/test_augment_compare.py`.
- **Approach:**
  - The command takes the path of the Miela clone and an optional `--calibrate` flag, parsed with `argparse`.
  - The preflight exits 2 before any call when: the set is missing or fails the loader; the clone is not at `miela_commit`; an expected file is missing from the clone; `git status --porcelain -- src/ pyproject.toml uv.lock` in this checkout is not empty; `OPENROUTER_API_KEY` is not set; `--calibrate` is set and no Anthropic key is; or `uv run --project <this repo> codegrasp status --repo <clone> --json` does not show `state` `ready` with the expected model id. The index lives in the clone, so status must look there.
  - The shell starts `auggie --mcp -w <clone> --wait-for-indexing` and `uv run --project <this repo> codegrasp serve --repo <clone>` through the `mcp` client. It passes `OPENROUTER_API_KEY` to the CodeGrasp child only, and no key to auggie or to any git command. A server that fails to start stops the run with exit 1 and no results file.
  - Augment gets `codebase-retrieval` with the question as `information_request` and the clone's path as `directory_path`. CodeGrasp gets `search` with the question only.
  - One untimed warm-up call goes to each tool, with a neutral question that is not in the set. With `--calibrate` and an Anthropic key in the environment, the two warm-up answers are counted once for calibration.
  - The loop takes the two ask functions and a clock as arguments, so tests can pass fakes. The call order alternates per question. Each call is capped at 120 seconds. One line per question goes to stderr: the slug and each tool's status and time.
  - The loop stops with exit 1 and no results file on a CodeGrasp tool error, a CodeGrasp vector lens that is `skipped`, or an Augment parser gap. Every other failure is recorded and the loop goes on.
  - The results JSON holds: the run date; the CodeGrasp commit and version; the EP-04 merge commit and the question-set commit; the Miela commit; the set's SHA-256; the hit depth; the model id; the auggie version; and the token basis. Per question it holds, for each tool: status, reason, paths, hit at depth, found anywhere, rank, characters, tokens, and milliseconds. It never holds snippets or environment values.
  - The command prints a markdown summary that opens with the verdict and its reason, then both hit counts, the questions neither tool hit, and the table by slug. It exits 0 when the results are written, whatever the verdict.
- **Patterns to follow:** EP-05's child-server shape, `Client(StdioServerParameters(command, args, env, cwd))`. The exit-code table in the INDEX. `argparse`, as the CLI uses it.
- **Test scenarios:**
  - With fake ask functions and a fake clock, the order alternates, each call is timed, and a raised error becomes an `error` call that counts as a miss.
  - A fake ask function that never returns gives a `timeout` call with its elapsed time, the loop goes on, and the call is left out of the median.
  - A CodeGrasp tool error (text that is not a result) stops the loop, and no results file is written.
  - A CodeGrasp result whose vector lens is `skipped` stops the loop and names that reason.
  - A CodeGrasp result whose vector lens is `failed` is recorded, and the loop goes on.
  - An unparsed Augment answer stops the loop, and no results file is written.
  - The preflight, on temporary git repos standing in for the clone and this checkout, exits 2 on a commit mismatch, on a missing expected file, on a change in `src/`, on a missing key, on `--calibrate` with no Anthropic key, and on a clone whose index is not ready, before any ask function runs.
  - Each question writes one progress line to stderr.
  - A results file written from fake answers holds no snippet text and no key value.
- **Verification:** The tests pass in the default suite. The first real start of both servers happens in "Run on Miela and commit the record".

### Run on Miela and commit the record (F-21)

- **Goal:** Run the harness once on the pinned commit from a clean checkout, and commit the question set, the results, and the record in one pull request.
- **Requirements:** The bar and the record requirements; hard rule 7; the Phase 1 exit line.
- **Dependencies:** All units above. EP-03, EP-04, EP-05, F-17, and F-18 merged.
- **Files:** `eval/augment/questions.toml` (merged from `eval/f21-questions`), `eval/augment/results/<date-time>.json`, `docs/AUGMENT-COMPARISON.md`, `docs/PRD.md` (F-21 links the record), `STATUS.md`, `README.md` (a row in the docs table), `AGENTS.md` (a row in the doc table, and hard rule 7 links the record).
- **Approach:**
  - Merge `eval/f21-questions` into the part-two branch.
  - Clone Miela at the pinned commit into a scratch folder outside both repos.
  - Build the CodeGrasp index there with `codegrasp index`, from this checkout. This build is not timed.
  - Check the auggie flags against `auggie --help`, then run the harness. At the warm-up, confirm Augment's answer format and its "nothing found" wording. If the run stops on a parser gap, fix the parser and run again. The parser is not CodeGrasp, so the set stays unseen.
  - Write the record in this order: the verdict and its one-line reason; both hit counts; the questions neither tool hit; the per-question table; the rules and their results; "How this record reads the bar"; the method (the question source, `drafted_with`, the pinned commit, the hit depth, the token basis, the time statistic, the call order, the timeout); the commits (the EP-04 merge commit, the question-set commit, the CodeGrasp commit and version, the Miela commit); and a link to the results file.
  - State that exact search and symbol lookup were not compared.
  - State that the eval data (`eval/augment/` and the record) comes out before this repo is made public.
  - On a pass on an unseen set, the record says the bar is met and that the switch is David's decision. On a fail, it says Augment stays, and that a changed CodeGrasp needs a fresh set or a rerun label. On a pass on a seen set, it says the bar is not claimed.
- **Patterns to follow:** The doc-table rows in README.md and AGENTS.md. The INDEX doc-fix row for F-21, which puts the verdict first.
- **Test expectation:** none. This unit is a run and a document. Its logic is tested in the two units above.
- **Verification:** The question set, the results, and the record are committed in one pull request. The verdict in the record matches the harness output. docs/PRD.md F-21 and STATUS.md link to the record. The question-set pull request shows as merged.

---

## Verification Contract

| Check | When | What it proves |
|---|---|---|
| `uv run pytest` | Every commit in part two | The loader, the rules, and the loop work with no key and no network |
| The review gate in AGENTS.md: `/ce-code-review`, then `/ie-review`, then `/cubic-loop` in local mode | On each pull request head, in both parts | The change passed the repo's review lenses |
| The harness preflight | At the start of the run | The set, the clone, this checkout, the key, and the index are what the record will claim |
| The harness run on the Miela clone | Once, in "Run on Miela and commit the record" | The committed results and verdict come from the approved set and the recorded code |

The harness never runs in CI. It needs Augment, the network, and the key.

---

## Definition of Done

- Part one: the question set sits on `eval/f21-questions`, pinned to a Miela commit, with `drafted_with` and `hit_depth` in its header. Its thirty entries pass the loader rules. David approved its pull request.
- Part two: the harness and its tests are merged, and the default suite passes with no key and no network.
- The question set, the results file, and the record are committed together. The verdict leads the record and matches the harness output.
- The record names the EP-04 merge commit, the question-set commit, the CodeGrasp commit and version, and the Miela commit. It carries "How this record reads the bar".
- docs/PRD.md F-21, STATUS.md, README.md, and AGENTS.md link the record.
- The record states that exact search and symbol lookup were not compared, the privacy note, and the rerun rule.
- No committed file holds a Miela snippet or a key value.
- No code from abandoned attempts remains in the diff.
