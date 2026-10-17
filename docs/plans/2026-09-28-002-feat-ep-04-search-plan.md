---
title: EP-04 Search - Plan
type: feat
date: 2026-09-28
origin: docs/PRD.md
artifact_contract: ce-unified-plan/v1
artifact_readiness: implementation-ready
product_contract_source: legacy-requirements
execution: code
---

# EP-04 Search - Plan

## Goal Capsule

- **Objective.** `codegrasp index` embeds each changed chunk through OpenRouter and records the model. `codegrasp search QUESTION` returns paths, line ranges, and snippets from a keyword lens and a vector lens, merged into one list. The default test suite passes with no API key and no network.
- **Authority.** AGENTS.md first, then docs/PRD.md and docs/EPICS.md, then the shared decisions in docs/plans/INDEX-phase-1.md, then this plan.
- **Execution profile.** One branch from `main` after EP-03 (the local index) has merged, and one pull request. The units land in order, one commit each. Each commit carries its own tests and its own doc changes. The live check runs first, by hand, with a real key.
- **Stop conditions.** Stop and ask David when any of these happens:
  - The live check shows OpenRouter rejects `voyageai/voyage-code-4`, or returns vectors whose length changes between calls.
  - The live check shows OpenRouter cannot route this model with no data collection. Then no Miela code is sent until David decides (the one open decision in the INDEX).
  - The work needs a change to the shared decisions in the INDEX.
  - EP-03's store, index, or chunk interfaces differ from the Assumptions below in a way that changes these units.
- **Tail ownership.** The implementer runs the Verification Contract and the review gate in AGENTS.md, then opens the pull request. David merges.

---

## Product Contract

### Summary

This plan adds meaning search to CodeGrasp. `codegrasp index` embeds every changed chunk through OpenRouter with `voyageai/voyage-code-4`, and stores each vector on its chunk row, next to a keyword table, in the same SQLite file. `codegrasp search` answers a plain question with file paths, line ranges, and snippets, merged from both lenses.

### Problem Frame

After EP-03, the chunks sit in SQLite, but nothing can ask them a question. The planning stage of a lifecycle needs to ask "where is this handled" and get a file and lines back (PRD goal G3). Meaning search needs vectors. A precise name needs keywords. Either one alone misses, so F-10 (hybrid search) merges both.

This epic also brings the first paid API and the first secret into the code. A missing key, a rate limit, or a changed model must fail in a way the person can see and fix. A failure must never leave an index that silently mixes two models, or a file whose hash claims vectors it does not have.

### Requirements

**Embeddings (F-9, embeddings)**

- Vectors come from OpenRouter with the model id `voyageai/voyage-code-4` (F-9; EP-04 story "Embed chunks through OpenRouter. Tests stub the HTTP call.").
- Chat completions are never used to embed, and the repo is never sent to a chat model (F-9 acceptance; PRD constraint 5).
- The key comes from `OPENROUTER_API_KEY` only. It is never printed, logged, stored in the index, or shown in an error (F-9 acceptance; PRD constraint 6; AGENTS.md hard rule 5, secrets stay out).

**Index flow (F-9, EP-04)**

- With no key, `index` exits 2 and leaves no index and no `.codegrasp/` folder (F-9 acceptance; EP-04 story "If the API key is missing, exit 2 and do not leave a half-written index"; EP-04 done-when "a missing key does not create the index").
- A second run embeds only the chunks of files whose hash changed (F-8 acceptance, SQLite index; the Phase 1 exit line "A one-line edit does not re-embed the rest of the repo").

**Model record (F-9; PRD constraint 4; AGENTS.md hard rule 6, one embedding model per index)**

- The index records the model id and the vector length. A different model is refused on `index`, on `search`, and in `status`, never mixed (EP-04 story "Record the model name and refuse to mix two models in one file").

**Search (F-10, hybrid search)**

- Keyword search runs over the same SQLite file (EP-04 story).
- Keyword hits and vector hits are merged. Each hit returns a path, a start line, an end line, and a snippet, and keyword-only and vector-only hits can both appear (EP-04 story; F-10 acceptance).
- A stubbed embedding test returns a known fixture line for a plain question (EP-04 done-when).
- Search never changes the index (AGENTS.md hard rule 9, least surprise). Its read-only open may create SQLite's `-wal` and `-shm` files (INDEX, the index and the target repo).
- A lens that cannot run is named with a reason. A skip is never a pass (PRD goal G2; AGENTS.md hard rule 8; INDEX result shape).

**Status (F-11 acceptance, MCP server)**

- Status reports the model id and the time of the last index. EP-05 (the agent connection) returns the same data from its `status` tool.

**Docs (PRD constraint 8)**

- AGENTS.md, docs/PRD.md, docs/EPICS.md, and the README name the exact model id, describe `search`, and say what leaves the machine, in the same commits as the code.

Vendor quality claims for the model are not the pass rule. F-21 (the Augment comparison) is, per risk R1 (vendor quality claims) in docs/PRD.md.

### Scope Boundaries

- Not in this plan: rerank (F-13), the MCP server (EP-05), exact search (F-17), symbol lookup (F-18), the Augment comparison (F-21, its own plan), spec queries (F-12), and documents outside the target repo.
- No live call in the default test suite (EP-04 out-of-scope line).
- No `--model` flag. See Key Technical Decisions.
- No keyword-only index built without a key. F-9 requires `index` to exit 2 with no key.
- No file watcher. The index updates when someone runs `index`.

#### Deferred to Follow-Up Work

- numpy or sqlite-vec for the vector scan, once an index passes about 30,000 chunks or F-21 shows search is too slow.
- Parallel embedding requests, if first builds become slow.
- A cache of query vectors in the long-running MCP server. EP-05 may decide.
- 512-dimension vectors, if search speed ever needs them.
- Splitting identifiers inside chunk bodies for keyword search. This plan splits only the header.

### Open Questions

One is deferred. It does not block the start of the work.

1. **Data collection.** If OpenRouter cannot route this model with no data collection, may CodeGrasp still send Miela's code? David decides (the INDEX lists this as the one open decision). Until then, CodeGrasp sends the no-collection field only when the live check shows it works, and the implementer stops before any Miela code is sent without it. The README states what leaves the machine.

Settled in the INDEX on 2026-09-28: `skipped` appears only inside a multi-lens result. So a failed keyword lens with no key gives `failed` plus `skipped`, with no lens answered, and exit 1. This plan prints that result as it is.

### Sources

- docs/PRD.md: F-8, F-9, F-10, F-11, section 5 (Data), section 6 (constraints 4, 5, 6, and 8), section 7 (risk R1).
- docs/EPICS.md: EP-04 stories, "Done when", and "Out of scope".
- docs/plans/INDEX-phase-1.md: shared decisions, and the facts checked on 2026-09-28.
- OpenRouter embeddings API: https://openrouter.ai/docs/api/api-reference/embeddings/submit-an-embedding-request (fields `model`, `input`, `encoding_format`, `dimensions`, and `provider` routing with `data_collection`).
- OpenRouter model page: https://openrouter.ai/voyageai/voyage-code-4 (lists `input_type` and `dimensions`; $0.12 per million tokens; one provider, Voyage AI by MongoDB).
- OpenRouter errors: https://openrouter.ai/docs/api_reference/errors-and-debugging (402 no credits, 408 timeout, 429 rate limit, 502 model down or bad response, 503 no provider; body `{"error": {"code", "message", "metadata"}}`).
- Voyage embeddings docs: https://docs.voyageai.com/docs/embeddings (1,000 texts and 320,000 tokens per request for `voyage-code-4`; `input_type` adds a fixed prefix; truncation is on by default; the docs do not promise unit-length vectors).
- Reciprocal rank fusion: Cormack, Clarke, and Buettcher, "Reciprocal Rank Fusion outperforms Condorcet and individual rank learning methods", SIGIR 2009 (k = 60).
- SQLite FTS5: https://www.sqlite.org/fts5.html (bm25 ranking, the porter tokenizer, query syntax and quoting).
- Checked on this machine on 2026-09-28 (INDEX facts): a plain-Python dot-product scan ranks 8,000 vectors of 1,024 floats in about 0.23 seconds, and 30,000 in about 0.84 seconds. A `mode=ro` open of a WAL index works and may create `-wal` and `-shm` while the main file stays unchanged. FTS5 `porter unicode61` splits `compute_total` but keeps `InvoiceTotal` as one token, so the split-words header line is needed. A raw FTS5 operator string is a syntax error, while quoted runs of letters and digits parse.

---

## Planning Contract

### Key Technical Decisions

- **Standard-library HTTP.** The client uses `urllib`. The AGENTS.md dependency rule holds, because one JSON POST needs no HTTP library.
- **Always add Voyage's documented prefix; never send `input_type`.** Voyage documents `input_type` as a fixed text prefix: "Represent the query for retrieving supporting documents: " for a question, and "Represent the document for retrieval: " for a chunk. The client prepends that text itself and never sends the flag. The vectors are the documented ones whether or not OpenRouter forwards the flag, and there is no stored mode to mismatch. The live check records, as a fact, how the hand-added prefix compares with the flag.
- **No-collection routing when it works.** The live check sends one request with `provider: {"data_collection": "deny"}`. If it succeeds, every request carries that field, so OpenRouter only routes to providers that do not keep inputs. If it fails, the field stays off, and the implementer stops before any Miela code is sent (Open Questions).
- **No `--model` flag.** The PRD pins one model. A flag would invite an index built one way and searched another. Changing the model is a code change plus `codegrasp index --rebuild`, as the docs/ROADMAP.md "Revisit when" table says.
- **The model identity is the model id and the vector length.** A difference found on open exits 2 with a rebuild message that states the size of the job: "run `codegrasp index --rebuild` (re-embeds about N chunks; costs cents)". N comes from the index when it can be read. A difference found in a vector returned to `index` also exits 2, and the message says the run stopped partway and what it spent. A difference found in a vector returned to `search` fails only the vector lens, and the keyword hits stay. There are no migrations. Schema version 2 replaces EP-03's version 1 by rebuild. The version stays where EP-03 keeps it, in SQLite's `PRAGMA user_version`.
- **The key check comes before any write.** `index` checks `OPENROUTER_API_KEY` after the repo check and before it creates `.codegrasp/`, so it also runs before `--rebuild` deletes an old index. A rebuild that cannot start never destroys a working index.
- **One test seam.** The embed module makes its one HTTP call through `urlopen`, and tests replace that call with a fake OpenRouter transport. There is no embedder parameter in the product code. The core builds the real client from `OPENROUTER_API_KEY` when it needs it. The fake transport is needed anyway to test the client's parsing and retries, so a second seam would have no caller.
- **A vector lives on its chunk row.** `chunks` gains a `vector` column that is NOT NULL. A chunk and its vector are written in one insert, so a chunk without a vector cannot exist, and the plan needs no coverage count. Whether the last run finished comes from EP-03's `run_state`.
- **Files commit whole.** Chunks, vectors, keyword rows, and the file hash for one file commit in one transaction. Requests still batch across files: the index packs up to 64 chunk texts from several files into one request. A file commits only after the request that carries its last chunk succeeds. If a request fails, every file whose chunks are not all embedded keeps its old rows, and files that finished in earlier requests stay committed. Miela needs about 125 requests this way, instead of about 1,261 with one request per file.
- **Failures are classified once.** The client raises three failure kinds: key rejected (HTTP 401 or 403), timed out (no answer within the request timeout, after retries), and call failed (everything else after retries, including an unreachable host). The table in High-Level Technical Design maps each outcome to a retry choice, an index exit code, and a search lens status. A rejected key during `index` exits 2, because the setup is wrong. Every other failure after retries exits 1, because the run started and could not finish.
- **An unfinished run says how far it got.** The exit-1 error carries the count of changed files committed and the count left: "stopped after 40 of 120 changed files: HTTP 503 from OpenRouter after 5 attempts; run `codegrasp index` again to resume". An exit-2 stop after work has started (a rejected key, or a new vector length) says the run stopped partway and names the files finished, the chunks embedded, the tokens, and the cost. With `--json`, stdout holds the partial summary. EP-05 puts the same text in its tool error.
- **A standalone FTS5 table.** Its rowid is the chunk id, and it uses the `porter unicode61` tokenizer. It is written in the same transaction as the chunk, so it cannot drift from the chunks the way an external-content table with triggers can.
- **One header, two texts.** Each chunk gets a short header with its path and its symbol or heading path, from EP-03's situated-text builder. The embedding text is the header plus the chunk's source lines, and the client prepends the document prefix. The keyword text also spells the header's identifiers as plain words, so "invoice total" can match `InvoiceTotal`. The snippet is always the source lines, never the header or the prefix.
- **Keyword queries cannot break, and they say what they dropped.** A word is a run of letters and digits. A short fixed stoplist of question words and articles (such as "where", "is", "the", "how") is dropped. Each remaining word is quoted, and the words are joined with OR. When words are dropped, the keyword lens `note` names them: "left out the question words: where, is". When no word is left, the lens answers with zero hits and the note "no search words left after dropping question words". The word "where" matters most here: Rails code is full of `.where` calls.
- **A plain-Python vector scan.** Vectors are stored normalized, as little-endian float32 blobs, so a dot product is the cosine. Search scans every vector. A `# NOTE:` comment names the ceiling (about 30,000 chunks, measured) and the upgrade path (numpy or sqlite-vec).
- **Reciprocal rank fusion.** Each lens gives its top 50. Fusion adds 1 / (60 + rank) per lens, and ties break by path, then start line. Rank fusion needs no score-scale tuning, while mixing bm25 and cosine scores would. (Updated 2026-10-15: a Markdown or test chunk's share is now multiplied by 0.95; see the notes and tests weight in the knobs table below.)
- **Search is read-only and cheap.** Search opens SQLite with `mode=ro`, embeds only the question, and gives the query call a smaller retry budget than indexing, because an agent is waiting. The read-only open works on the WAL index and may create `-wal` and `-shm`; the "search does not change the index" test compares the main file's hash and size only.
- **Search tells the reader when the index is partial.** When EP-03's state is `incomplete`, each answered lens carries the note "an index run stopped early; results may miss files". When the state is `indexing`, the note is "an index run is in progress; results may miss files it has not reached yet". A lens with two notes joins them into one sentence with a semicolon.
- **Exit codes follow the INDEX.** Search exits 0 when at least one lens answered. It exits 1 when no lens answered, which happens only when the keyword lens failed or timed out and the vector lens did not answer. Bad use and bad setup exit 2 before any lens runs.
- **Text output follows the INDEX rule.** A shared text printer in `src/codegrasp/cli.py` prints lens problems and notes first, then each hit as `path:start-end` with its snippet indented by two spaces, a cut marker line for a cut snippet, and `no hits` when there are none. F-17 (exact search) and F-18 (symbol lookup) reuse it.

Start values for the tuning knobs. Each one is a named constant in its module. None of them may be tuned against the F-21 questions.

| Knob | Start value | Why |
|---|---|---|
| Texts per request | 64 | Voyage allows 1,000 texts and 320,000 tokens per request. 64 chunks of at most 6,000 characters (EP-03's cap) stay far under the token limit, and a smaller request fails and retries cheaply. |
| Index retries | 5 attempts, backoff 1, 2, 4, 8 seconds, cap 30, honoring `Retry-After` | A first build must survive a short rate limit. |
| Index request timeout | 60 seconds | A batch of 64 chunks is well under a minute. |
| Search retries | 2 attempts, 15-second timeout | An agent is waiting on the answer. |
| Candidates per lens | 50 | Enough for fusion, small enough to stay fast. |
| Fusion constant k | 60 | The value from the original paper. |
| Notes and tests weight (added 2026-10-15) | 0.95 | A Markdown or test chunk keeps 95% of its fused score, so code wins a close call. Measured on 43 questions written separately from F-21: code answers in first place rose from 14 to 19 of 26, and note answers did not change. |
| Default `--limit` | 8, allowed 1 to 50 | Hits cost tokens, and tokens are part of the F-21 bar. |
| Snippet cap | 30 lines and 2,000 characters | The same token budget. |

`Retry-After` holding a whole number is seconds. Any other form, such as an HTTP date, falls back to the backoff. Either way the wait is capped at 30 seconds.

### High-Level Technical Design

The data model after this plan. EP-03 owns `files`, `chunks`, and `meta`. This plan adds the `vector` column, the `chunks_fts` table, and two `meta` rows.

```mermaid
erDiagram
  files ||--o{ chunks : "has"
  chunks ||--o| chunks_fts : "rowid is chunk id"
  files {
    text path PK
    text sha256
    text skip_reason "null when indexed"
  }
  chunks {
    int id PK
    text path FK
    int start_line
    int end_line
    text kind
    text symbol "code chunks"
    text heading "Markdown chunks"
    text text
    blob vector "NOT NULL, little-endian float32, unit length"
  }
  chunks_fts {
    int rowid "chunk id"
    text keyword_text
  }
  meta {
    text key PK
    text value "model and dimensions (this plan); run_state and index times (EP-03)"
  }
```

The schema version is not a `meta` row. It lives in `PRAGMA user_version`, as EP-03 set it up. A hit's `name` field comes from the chunk's `symbol` or `heading` column.

The index flow. Its order is the contract.

```mermaid
flowchart TB
  A[codegrasp index] --> R{inside a git repo?}
  R -- no --> X2r[exit 2, nothing written]
  R -- yes --> B{key set?}
  B -- no --> X2[exit 2, nothing written]
  B -- yes --> C[create .codegrasp/ and its .gitignore]
  C --> L{run lock free?}
  L -- no --> X2l[exit 2, another run holds the index]
  L -- yes --> D{--rebuild?}
  D -- yes --> DEL[delete the old index files]
  D -- no --> E[open or create the index]
  DEL --> E
  E --> F{schema 2 and same model?}
  F -- no --> X2b[exit 2, rebuild message with the job size]
  F -- yes --> S[run_state running]
  S --> G[walk and hash files]
  G --> H[delete rows of removed files]
  H --> I[pack the chunks of changed files into requests of up to 64]
  I --> J[embed one request, with retries]
  J -- key rejected --> X2c[exit 2]
  J -- other failure --> X1[exit 1, finished files stay, error names files done and left]
  J -- ok --> K[commit every file whose last chunk is now embedded]
  K --> M{more requests?}
  M -- yes --> J
  M -- no --> N[run_state complete, last index time, print tokens and cost]
  N --> X0[exit 0]
```

The search flow, and how each lens reports.

```mermaid
flowchart TB
  S[codegrasp search QUESTION] --> O{index exists?}
  O -- no --> E2[exit 2, no index yet message]
  O -- yes --> P{schema 2 and same model?}
  P -- no --> E2b[exit 2, rebuild message]
  P -- yes --> KW[keyword lens: FTS5 with bm25, top 50]
  P -- yes --> VQ{key set?}
  VQ -- no --> VS[vector lens skipped, with the key reason]
  VQ -- yes --> VE[embed the question with the query prefix]
  VE -- timed out --> VT[vector lens timeout]
  VE -- other failure --> VF[vector lens failed]
  VE -- wrong length --> VF
  VE -- ok --> VD[dot product over all vectors, top 50]
  KW --> M[reciprocal rank fusion]
  VD --> M
  VS --> M
  VT --> M
  VF --> M
  M --> R[cut to the limit, attach bounded snippets, add partial-index notes]
  R --> OUT[hits and lens statuses, exit code from lens outcomes]
```

Every API outcome, and what it does.

| Outcome | Retried | During `index` | During `search` |
|---|---|---|---|
| Key not set | No call made | Exit 2, nothing written | Vector lens `skipped` |
| HTTP 401 or 403 (key rejected) | No | Exit 2 | Vector lens `failed` |
| HTTP 402, no credits | No | Exit 1 | Vector lens `failed` |
| HTTP 400 or 404 | No | Exit 1 | Vector lens `failed` |
| HTTP 408, 429, 500, 502, 503, or 504 | Yes | Exit 1 when retries run out | Vector lens `failed` when retries run out |
| No answer within the request timeout (timed out) | Yes | Exit 1 when retries run out | Vector lens `timeout`, with the seconds |
| Connection refused or dropped, or a DNS failure | Yes | Exit 1 when retries run out, cause "could not reach openrouter.ai" | Vector lens `failed`, with the same cause |
| HTTP 200 with a malformed body | Yes, like a 502 | Exit 1 when retries run out | Vector lens `failed` |
| Vector length differs from the index | No | Exit 2, the message says the run stopped partway and what it spent | Vector lens `failed`, rebuild message; keyword hits stay |

The two texts built from one chunk. This is a sketch of the shape, not the exact format. The client adds the document prefix to the embedding text when it sends it. The keyword text never carries a prefix.

```text
embedding text                          keyword text

path: app/models/invoice.rb             path: app/models/invoice.rb
symbol: Invoice#total (method)          symbol: Invoice#total (method)
def total                               words: app models invoice invoice total method
  lines.sum(&:amount)                   def total
end                                       lines.sum(&:amount)
                                        end
```

### Alternatives Considered

- **numpy or sqlite-vec for the vector scan.** Rejected for now. Plain Python measured 0.23 seconds at Miela's size, and AGENTS.md allows a dependency only when the standard library cannot do the job.
- **An FTS5 external-content table kept in sync by triggers.** Rejected. It saves a few megabytes, but it can drift from the chunks. A standalone table written in the same transaction cannot.
- **A separate `vectors` table.** Rejected. It lets a chunk exist without a vector, which then needs coverage counts and notes. A NOT NULL column on the chunk row makes that state impossible.
- **One embedding request per file.** Rejected. Miela would need about 1,261 requests instead of about 125.
- **Weighted fusion of bm25 and cosine scores.** Rejected. The two scores live on different scales and need tuning. Rank fusion needs none.
- **Sending `input_type` when OpenRouter forwards it.** Rejected. The documented prefix gives the same vectors whether or not OpenRouter forwards the flag, and it removes a stored mode that could mismatch.
- **An injected embedder parameter for tests.** Rejected. The fake transport is needed anyway to test the client, so a second seam has no caller.

### Assumptions

These are bets made without David's confirmation. Check each one when the unit that depends on it starts.

- EP-03 delivers `src/codegrasp/store.py` for SQLite work only: open with the version check in `PRAGMA user_version`, the run lock, a per-file replace that upserts the `files` row with `INSERT ... ON CONFLICT DO UPDATE`, removal of a file, rebuild, and a read-only open.
- EP-03 delivers `src/codegrasp/index.py` with the index run and the status report. The run writes a `run_state` row in `meta` (`running` at the start, `complete` at the end). The status report gives `state` (`missing`, `indexing`, `incomplete`, `needs_rebuild`, or `ready`, with a reason) and a counts-only index report. This plan extends both.
- EP-03 delivers one error type that carries a message and an exit code, which the CLI maps to exit 2 or exit 1.
- EP-03's chunk rows carry the kind, the `symbol` or `heading`, the line range, and the raw source lines. EP-03's chunk module has the situated-text builder (a `path:` line, a `symbol:` or `section:` line, then the raw text). This plan uses that builder for the embedding text and adds no second header.
- EP-03's `tests/conftest.py` holds the fixture helper and the autouse guards: the key removed, socket connects blocked, and name lookups blocked.
- EP-03 caps chunks at 6,000 characters, far under the model's 32,000-token context, so Voyage never truncates a chunk.
- OpenRouter accepts 64 inputs in one request for this model. OpenRouter does not document its own per-request limit.
- The `cost` field, or the `usage` field, can be missing from a response. The summary then says "unknown", not zero.
- David has an OpenRouter key with credits for the live check and the smoke run. Both cost cents.
- The knob start values are good enough for Phase 1. F-21 measures the outcome. Nobody tunes the knobs on the F-21 questions.

### Risks

| Risk | Mitigation |
|---|---|
| Voyage changes its documented prefixes | The live check compares the hand-added prefix with the flag, and it is rerun whenever the pinned model changes. |
| OpenRouter routes the code to a provider that keeps it | The live check tests no-collection routing. Without it, no Miela code is sent until David decides. The README states what leaves the machine. |
| A rate limit or empty credits in the middle of a build | Retries with backoff and `Retry-After`. A 402 fails fast with a clear message. Whole-file commits let the next run resume, and the error says how far the run got. |
| OpenRouter renames or removes the model | A clear exit with the API's message. Change the constant and rebuild. |
| Query latency against the Augment bar | The scan takes about 0.23 seconds. The query call dominates. F-21 measures both. |
| The key leaks through an error body or a traceback | The key's value is replaced with `[redacted]` in every message. A sentinel test covers every failure path. |
| A question breaks FTS query syntax | Words are runs of letters and digits, and every word is quoted. A test sends FTS operators and special characters. |
| This Python's SQLite lacks FTS5 | Schema creation exits 2 and names the problem. |
| Vendor quality claims (risk R1) | Ignored. F-21 is the only pass rule. |

### System-Wide Impact

- EP-05 (the agent connection) calls the same index, search, and status functions. They return data. Only the CLI layer prints to stdout, and progress goes to stderr, so the stdio MCP stream stays clean. EP-05 builds its server from the repo alone, and its tests use the same fake transport.
- F-17 (exact search) and F-18 (symbol lookup) reuse the result shape, the lens status rules, the shared text printer in `cli.py`, and the snippet cut helper in `search.py`.
- F-21 (the Augment comparison) counts the tokens that search returns. The default limit and the snippet caps set here drive that count. Its preflight reads the `state` from `status`.
- F-19 (the shared index, Phase 3) inherits the little-endian float32 blobs and the model record.
- Target repos: indexing sends the text of every indexed file to OpenRouter, and OpenRouter passes it to Voyage AI. EP-03's deny list keeps secrets out. A search sends only the question.

### Sequencing

The live check comes first, because it confirms the vector length, the response fields, and no-collection routing. Then the client, schema version 2, the index flow, and search, in that order. The status unit's code needs only schema version 2, but its tests build an index with the fake transport, so it lands after the index flow.

---

## Output Structure

```text
scripts/
  openrouter_live_check.py   new: manual live check, never in the suite
src/codegrasp/
  embed.py                   new: the OpenRouter client
  search.py                  new: keyword lens, vector lens, fusion, snippets, the snippet cut helper
  chunk.py                   changed: keyword text builder
  store.py                   changed: schema version 2
  index.py                   changed: embedding in the index run; status fields and lens entries
  cli.py                     changed: index output, search, the shared text printer
tests/
  conftest.py                changed: the fake_openrouter fixture
  test_embed.py              new
  test_index_embed.py        new
  test_search.py             new
  test_store.py              changed
  test_index.py              changed: EP-03's index tests use fake_openrouter; status tests
```

Docs changed: README.md, AGENTS.md, docs/PRD.md, docs/EPICS.md.

---

## Implementation Units

### Live check of the OpenRouter call (F-9)

**Goal.** Settle the facts the client rests on with real calls before the client exists: the vector length, what a response carries, whether OpenRouter can route with no data collection, and how the hand-added prefix compares with the `input_type` flag.

**Requirements.** F-9 (embeddings). The EP-04 out-of-scope line "A live call in the default test run" keeps this check out of the suite.

**Dependencies.** None inside this plan.

**Files.**

- Create `scripts/openrouter_live_check.py`.

**Approach.**

- A standalone standard-library script. It reads `OPENROUTER_API_KEY`, exits 2 with a clear message when the key is missing, and never prints the key.
- It sends only fixed, made-up text: one short Ruby method and one question. It never reads a repo, so no private code leaves the machine.
- It makes three small calls. First, the method with the document prefix and the question with the query prefix, with no flag. Second, the same texts without the prefix, with `input_type: "document"` and `input_type: "query"`. Third, the prefixed method with `provider: {"data_collection": "deny"}`.
- It prints a short report: the vector length, whether `usage` and `cost` are present, the cosine between each prefixed vector and its flagged twin, and whether the no-collection call succeeded.
- The cosine result is recorded as a fact, not as a mode. The client always adds the prefix. A cosine near 1 means OpenRouter forwards the flag and the documented equivalence holds. Anything else is noted in the pull request.
- If the no-collection call succeeds, every request carries that field. If it fails, the field stays off, and the implementer stops before any Miela code is sent.
- The outcome goes in the pull request description. The next unit records it in the README.
- The script stays in the repo. It is the check to rerun when the pinned model changes.

**Execution note.** Run it by hand, with a real key, before starting the embedding client. It costs well under one cent.

**Test scenarios.** Test expectation: none. This is a manual check against the live API, and the EP-04 out-of-scope line keeps live calls out of the default suite. pytest must not collect it: it lives outside `tests/` and its name does not start with `test_`.

**Verification.** The pull request description holds the report: the vector length, the response fields, the prefix comparison, and the result of the no-collection call.

### Embedding client (F-9)

**Goal.** One small standard-library client that turns a list of texts into vectors through OpenRouter, with bounded retries and no path by which the key can leak.

**Requirements.** F-9. The EP-04 story "Embed chunks through OpenRouter. Tests stub the HTTP call." PRD constraints 5 and 6. AGENTS.md hard rules 5 (secrets stay out) and 6 (one embedding model per index).

**Dependencies.** Live check of the OpenRouter call.

**Files.**

- Create `src/codegrasp/embed.py`.
- Create `tests/test_embed.py`.
- Modify `tests/conftest.py`.
- Modify `README.md`, `AGENTS.md`, `docs/PRD.md`, `docs/EPICS.md`.

**Approach.**

- Constants: the endpoint `https://openrouter.ai/api/v1/embeddings`, the model id `voyageai/voyage-code-4`, Voyage's two documented prefixes, and the batch, timeout, and retry knobs from Key Technical Decisions.
- One call: embed a list of texts as either documents or a query. The client prepends the matching prefix to each text. It returns the vectors in input order, plus the summed tokens and cost when every response reports them.
- The request body holds the model id, the input list, and the no-collection field when the live check allowed it. It never holds `input_type`.
- The client reads `OPENROUTER_API_KEY` when it is built. The core builds it only when it needs to call the API.
- Response check: the `data` list has one entry per input, its `index` values are unique and run from 0 to one less than the input count, entries are placed by that field, and every vector has the same length and holds only numbers. Anything else counts as a provider error and is retried like a 502.
- Retry and failure rules follow the outcome table in High-Level Technical Design. Backoff doubles from 1 second up to a 30-second cap. A whole-number `Retry-After` is seconds; any other form falls back to the backoff; the wait is capped at 30 seconds.
- Three failure kinds leave the module: key rejected (401 or 403), timed out (with the seconds), and call failed (everything else, after retries). Each names the HTTP status or the cause, and the API's own `error.message` when there is one. An unreachable host gives the cause "could not reach openrouter.ai".
- Cost and tokens: when any response in a batch of calls lacks `cost`, the total cost is unknown. When any lacks `usage`, the total tokens are unknown. Unknown is null in JSON and "unknown" in text, never zero.
- Before any message leaves the module, every occurrence of the key's value is replaced with `[redacted]`. The Authorization header is built per request and never logged.
- Each vector is normalized to length 1. Voyage's docs do not promise unit length, and normalizing makes the dot product the cosine.
- The client calls `urllib.request.urlopen` through the module, so a test replaces it in one place.
- `tests/conftest.py` keeps EP-03's autouse guards (the key removed, socket connects and name lookups blocked) and gains the `fake_openrouter` fixture:
  - It sets a dummy key and installs the fake transport in place of the embed module's `urlopen`.
  - The fake removes Voyage's two fixed prefixes, then hashes each lowercased word into a small vector (64 numbers), so similar text gets similar vectors. An optional synonym map lets a test make two different words land together.
  - It records every request's URL and body, and a test can script its answer to any chosen request: an HTTP status with an optional `Retry-After`, a timeout, a refused connection, a malformed body, a wrong number of vectors, a vector of another length, a response with no `cost` or no `usage`, and an error body that echoes a given string. It can also hold a chosen request open until the test releases it, which EP-05's client-timeout test uses.
- Docs, in this commit:
  - AGENTS.md hard rule 6 names `voyageai/voyage-code-4`, the OpenRouter id.
  - docs/PRD.md: F-9, the section 5 Data table, and a v1.6 changelog line name the id.
  - docs/EPICS.md: EP-04 "How" names the id.
  - The README stack table names the id. The README section "What leaves the machine" says that indexing sends the text of every indexed file to OpenRouter and Voyage AI, that files on the deny list never leave, and that a search sends only the question. It records the live check's outcome: the prefix comparison, and whether no-collection routing is on.

**Patterns to follow.** The "Secrets and money" and "Tests" shared decisions in docs/plans/INDEX-phase-1.md. AGENTS.md "Stub the embedding HTTP client."

**Test scenarios.** All in `tests/test_embed.py`, with the `fake_openrouter` fixture unless a scenario says otherwise.

- Three texts embedded as documents make one request. The body names `voyageai/voyage-code-4`, holds a list of three strings that each start with the document prefix, and holds no `input_type`. The call returns three unit-length vectors in input order, even when the fake response lists `data` out of order.
- A question embedded as a query starts with the query prefix, and the body holds no `input_type`.
- Every request the fake saw went to `https://openrouter.ai/api/v1/embeddings`, and to no other URL. This covers the F-9 line that chat completions are never used to embed.
- 150 short texts make three requests, of 64, 64, and 22 texts.
- Tokens and cost are summed across three requests. When one of the three responses omits `cost`, the total cost is unknown (null), and the tokens are still summed. When one omits `usage`, the total tokens are unknown.
- A 429 with `Retry-After: 2`, then a 200, succeeds after two requests, and the patched sleep saw a 2-second wait. `Retry-After: 120` waits 30 seconds. A `Retry-After` that holds an HTTP date waits the backoff value.
- A 503 on every attempt raises "call failed" after five requests. The message names HTTP 503 and the API's message.
- A timeout twice, then a 200, succeeds. A timeout on every attempt raises "timed out" with the seconds.
- A refused connection on every attempt raises "call failed" with the cause "could not reach openrouter.ai". This is the offline case.
- A 200 whose `data` has two entries for three inputs is retried, then raises "call failed" and names the count mismatch.
- A 401 raises "key rejected" after exactly one request.
- A 402 raises "call failed" after exactly one request, and the message says the account has no credits.
- A 400 raises after exactly one request.
- A response whose second vector has a different length raises "call failed".
- A response that repeats an `index` value, or leaves one out, raises "call failed".
- With the key set to a sentinel value, and a fake error body that echoes the sentinel, the raised message holds `[redacted]` and not the sentinel. The captured logs hold no sentinel.
- Without the fixture, with a dummy key set, no fake transport, and the sleep patched, a call fails with EP-03's network guard as its cause, and no socket opens. This proves the client goes through the one patched call. (Unpatched, the five retries would wait about 15 seconds.)

**Verification.** The tests pass with no key and no network. Every doc that names the model uses `voyageai/voyage-code-4`.

### Schema 2: vectors, keyword rows, and the model record (F-9, F-10)

**Goal.** Store one vector on each chunk row and one keyword row per chunk, and the model identity, in the same SQLite file. Refuse any index the current code cannot trust.

**Requirements.** F-8 acceptance (the file lives only under `.codegrasp/`). EP-04 stories "Record the model name and refuse to mix two models in one file" and "Keyword search over the same SQLite file". PRD constraint 4. AGENTS.md hard rule 6. The INDEX rule that a schema change or a model change needs `codegrasp index --rebuild`.

**Dependencies.** Embedding client, for the model id constant.

**Files.**

- Modify `src/codegrasp/store.py`.
- Modify `src/codegrasp/chunk.py` (the keyword text builder, next to EP-03's situated-text builder).
- Modify `tests/test_store.py`.

**Approach.**

- The schema version becomes 2, in `PRAGMA user_version`. Opening an index of any other version is a usage error with the rebuild message.
- `chunks` gains a `vector` column: a NOT NULL blob of little-endian float32 numbers. The code asserts the machine is little-endian. Both supported platforms are.
- A new standalone FTS5 table holds one row per chunk. Its rowid is the chunk id, and it uses the `porter unicode61` tokenizer.
- Two new `meta` rows: the model id, and the vector length. The vector length is set from the first stored vector, never assumed.
- EP-03's per-file replace grows. It upserts the `files` row, deletes the file's old chunks and keyword rows, and inserts the new chunks with their vectors and their keyword rows, all in one transaction.
- The chunk module builds the two texts per chunk (see High-Level Technical Design). The embedding text comes from EP-03's situated-text builder. The keyword text comes from a sibling function in the same module, which adds the split-words line. The header's identifiers split on `/`, `_`, `::`, `#`, `.`, and changes of case.
- A model check compares the stored model id with the code's constant. A difference is a usage error with the rebuild message, which names the index's chunk count when the index can be read. `status` and `search` run that check on open, and it is read-only. A stored vector length that differs from a new vector is the same usage error during `index`. During `search` it fails only the vector lens.
- If this Python's SQLite has no FTS5, creating the table is a usage error that says so.

**Patterns to follow.** EP-03's store module and its transaction style.

**Test scenarios.** In `tests/test_store.py`.

- A fresh index has schema version 2, and `meta` holds the model id. The vector length is absent until the first vector is stored. After one file is written, it equals 64, the fake's length.
- Writing a file with three chunks creates three chunk rows, each with a vector, and three keyword rows. Rewriting it with two chunks leaves exactly two of each, and no orphan keyword rows. The count after the rewrite is two, not zero.
- Deleting a file leaves no chunk or keyword rows for it.
- Inserting a chunk row without a vector is refused by the NOT NULL constraint.
- Writing a vector whose length differs from the stored length raises, and nothing from that file is committed.
- A stored model id that differs from the code's raises a usage error that names `codegrasp index --rebuild` and the index's chunk count.
- A version 1 index raises a usage error that names the rebuild command.
- The keyword text for `Billing::InvoiceTotal#compute_total` contains the words "billing", "invoice", "total", and "compute".
- The embedding text holds the header and the source lines, but not the split-words line and not a prefix. The stored snippet source has no header.

**Verification.** A fixture index has matching counts of chunks and keyword rows after writes, rewrites, and deletes, and every chunk has a vector.

### Index with embeddings (F-9)

**Goal.** `codegrasp index` embeds changed chunks and commits each file whole. It never writes when the key is missing, it says how far it got when it stops, and it resumes cleanly after a failure.

**Requirements.** F-9 acceptance (no key: exit 2, no partial index). EP-04 done-when ("a missing key does not create the index"). F-8 acceptance (a second run re-embeds only changed files). The Phase 1 exit line on one-line edits. The INDEX exit codes.

**Dependencies.** Embedding client. Schema 2.

**Files.**

- Modify `src/codegrasp/index.py`, where EP-03's index run lives.
- Modify `src/codegrasp/cli.py`.
- Create `tests/test_index_embed.py`.
- Modify `tests/test_index.py`: EP-03's index tests now use the `fake_openrouter` fixture, because `index` needs the key, and their stderr checks allow the progress lines.
- Modify `README.md`.

**Approach.**

- The flow follows the index diagram in High-Level Technical Design. Its order is the contract: the repo check, the key check, creating `.codegrasp/`, the run lock, any rebuild deletion, the open, the version and model check, `run_state` running, the walk, the removals, the grouped embedding, the per-file commits, and `run_state` complete.
- `index` needs the key even when nothing changed. F-9 says "No key: the index command exits 2", and one simple rule surprises less than a rule with an exception.
- Chunks from changed files are packed into requests of up to 64 texts, in file order. After each successful request, every file whose last chunk is now embedded commits in its own transaction. A file whose chunks span two requests commits only after the second one succeeds.
- A "key rejected" failure exits 2. Any other failure after retries stops the run and exits 1. Files already committed stay. Every file whose chunks were not all embedded keeps its old rows. `run_state` stays `running`, so `status` shows `incomplete` once the lock is free. The next run embeds only what is left.
- On exit 1, the reason and how far the run got go to stderr, for example "stopped after 40 of 120 changed files: HTTP 503 from OpenRouter after 5 attempts; run `codegrasp index` again to resume". The error type carries the counts, so EP-05 can reuse the same text. With `--json`, stdout also holds the partial summary. An exit-2 stop after work has started uses the same partial summary, and its message says the run stopped partway and what it spent.
- The summary keeps EP-03's report fields and names, counts only, and adds `chunks_embedded`, `tokens`, and `cost_usd`. When the API reports no cost, the text says "unknown" and the JSON holds null. The same holds for tokens.
- Before the first request, the command prints to stderr how many chunks it will embed. Progress also goes to stderr, one line per request. stdout holds only the summary.
- The no-key message uses the INDEX wording: "OPENROUTER_API_KEY is not set in the environment that started CodeGrasp; export it in your shell and run the command again, or export it in the shell that starts the agent and restart the agent".
- README, in this commit: "First index" says `index` needs the key, a first build of Miela costs cents, and the summary shows the real cost. "Commands and exit codes" says a model change needs `--rebuild`.

**Test scenarios.** In `tests/test_index_embed.py`, with the `fake_openrouter` fixture unless a scenario has no key.

- In a fresh fixture repo with no key, `codegrasp index` exits 2. There is no `.codegrasp/` folder, stdout is empty, and stderr names `OPENROUTER_API_KEY`. This is the EP-04 done-when.
- On an existing index, `codegrasp index --rebuild` with no key exits 2, and the old index file is byte-for-byte unchanged.
- A first build exits 0. Every chunk has a vector, the summary counts match the rows, and `status` shows `ready`.
- After a one-line edit in one file, the second run sends only that file's chunk texts. The other files' chunk rows keep their ids. This is the Phase 1 exit line.
- With no change, the second run sends nothing, and the summary says zero chunks were embedded.
- When the third request fails with 503 on every attempt, the command exits 1. Files that finished in the first two requests are committed. Files not yet finished are absent. stderr names the files done and the files left. With `--json`, stdout holds the partial summary. `status` shows `incomplete`. A rerun with a healthy fake embeds only the missing files, exits 0, and `status` shows `ready`.
- With the texts-per-request knob patched to 2, a file with three chunks spans two requests. When the second request fails, that file is absent. A rerun embeds it.
- A 401 on the first request exits 2, and no file is committed.
- A different model id in `meta` exits 2, names `codegrasp index --rebuild` and the chunk count, and sends no request.
- With `--json`, stdout holds exactly one JSON object with EP-03's fields plus `chunks_embedded`, `tokens`, and `cost_usd`. Progress appears only on stderr.
- With the key set to a sentinel value, on the no-key, 401, and 503 paths, the sentinel appears in no stdout, stderr, log record, or index file byte.

**Verification.** A build on the fixture repo, then an edit, then a failed run and its resume, then a rebuild, all behave as above with no network.

### Hybrid search (F-10)

**Goal.** `codegrasp search QUESTION` returns the best chunks from the keyword lens and the vector lens, merged, in the INDEX result shape, and it never changes the index.

**Requirements.** F-10 acceptance. EP-04 stories on keyword search and the merge. EP-04 done-when (a known fixture line for a plain question). AGENTS.md hard rules 8 (a skip is not a pass) and 9 (least surprise). The INDEX result shape, text output, and exit codes. PRD goal G3.

**Dependencies.** Index with embeddings.

**Files.**

- Create `src/codegrasp/search.py`.
- Modify `src/codegrasp/cli.py` (the `search` command and the shared text printer).
- Create `tests/test_search.py`.
- Modify `README.md`.

**Approach.**

- Open the index read-only. No index exits 2 with the INDEX message: "no index yet: a person builds the first index in a terminal with `codegrasp index` (it sends this repo's code to OpenRouter)". A version or model mismatch exits 2 with the rebuild message.
- The question is trimmed. An empty question exits 2. `--limit` accepts 1 to 50 and defaults to 8. Any other value exits 2.
- The keyword lens builds its query as described in Key Technical Decisions, runs an FTS5 match ranked by bm25, and keeps the top 50. Its `note` names any dropped question words. An SQLite error makes the lens `failed`, with the error text as the reason.
- The vector lens is `skipped` when the key is not set, with the INDEX key wording as the reason. Otherwise it embeds the question with the query prefix and the search retry budget, then scans every stored vector and keeps the top 50. A timeout makes the lens `timeout` with the seconds. Any other failed call makes it `failed` with the cause. A query vector of another length makes the vector lens `failed` with the rebuild message, and the keyword hits stay.
- When EP-03's state is `incomplete` or `indexing`, each answered lens carries the partial-index note from Key Technical Decisions.
- Fusion follows Key Technical Decisions. Each hit lists the lenses that found it in `found_by`, and the list is cut to the limit.
- Each hit's path goes through EP-03's `deny_match` before it is returned. A file that a newer deny list covers stays out of results until the next index run deletes its rows.
- Each hit has the five base fields (`path`, `start_line`, `end_line`, `snippet`, `found_by`) plus `kind`, `name`, and `truncated`, on every hit. `name` is the symbol path for code, the heading path for Markdown, and null for plain line windows. The snippet is the chunk's stored source lines, cut to 30 lines and 2,000 characters. `truncated` is true when the snippet was cut and false otherwise. The line range always stays the chunk's full range.
- The snippet cut is one small helper in `search.py`. F-18 (symbol lookup) reuses it for definition snippets.
- Exit codes follow Key Technical Decisions. When the keyword lens fails and the vector lens does not answer, the command exits 1 and still prints the result, so both lens reasons are visible.
- Text output goes through the shared text printer: lens problems and notes first, one line each; then each hit as `path:start-end` with its snippet indented by two spaces; a cut snippet ends with the line `(snippet cut; the hit covers lines A to B)`; `no hits` when there are none. `--json` prints one object.
- Search never embeds a document and never changes the index. The test compares the main file's hash and size, because the read-only open may create `-wal` and `-shm`.
- README, in this commit: the "Search" section, with the command, its flags, the result shape, and what each lens status and note means.

**Test scenarios.** In `tests/test_search.py`, with the `fake_openrouter` fixture unless a scenario has no key.

- The EP-04 done-when: after indexing the fixture repo, a plain question that shares words with a known fixture method returns that method's path and start line as the first hit.
- The F-10 acceptance: in a small repo with the per-lens depth set to 2, and the fake's synonym map set, the result holds one hit whose `found_by` is only `keyword` and one whose `found_by` is only `vector`.
- A fusion unit test with two hand-made ranked lists gives the fused order worked out by hand. Ties break by path, then start line.
- With no key, search exits 0. The vector lens is `skipped` with the INDEX key wording, and keyword hits are present.
- With no index, search exits 2. stdout is empty, and stderr holds the INDEX no-index message, which names `codegrasp index`.
- With a different model id in `meta`, search exits 2, gives the rebuild message, and makes no network call.
- The question `"foo" AND (bar OR baz*) NEAR/2 -qux: ^` exits 0, and the keyword lens is `answered`.
- The question "where is the" gives a keyword lens `answered` with zero hits and the note "no search words left after dropping question words", and the vector lens still runs.
- The question "where is the invoice total" gives a keyword lens note that names "where", "is", and "the".
- By default, search returns at most 8 hits. `--limit 0` and `--limit 51` exit 2.
- A 100-line Markdown section gives a snippet of at most 30 lines, `truncated` true, and the full section as its line range. In text mode, that snippet ends with the cut marker line.
- A 503 on every query attempt exits 0. The vector lens is `failed` with a reason that names 503, and keyword hits are present. A timeout gives `timeout` with the seconds. A refused connection gives `failed` with "could not reach openrouter.ai".
- A keyword lens that fails (the SQLite call patched to raise) while the key is missing leaves no lens answered. Search exits 1 and prints the result with both lens reasons.
- After a run that stopped early (`run_state` running, lock free), every answered lens carries the note "an index run stopped early; results may miss files".
- The index main file's hash and size are the same before and after a search.
- A chunk stored for a path that the deny list matches (written straight into the fixture index) never comes back as a hit.
- In `--json` output, every hit has the five base fields plus `kind`, `name`, and `truncated`. Every lens entry has `name` and `status`. Every entry that did not answer has a `reason`. An answered entry has a `note` only when it has something to say.
- In text mode with no key, the first line is the vector lens line, before any hit. An empty result prints `no hits`.
- With the key set to a sentinel value and a 401 on the query call, the sentinel appears nowhere in the output.

**Verification.** On the fixture repo, a plain question returns the expected file and line range, and a second search returns the same answer from an unchanged index.

### Status: model and lens entries (F-9, F-11)

**Goal.** `codegrasp status` reports the model id, the vector length, the time of the last index, the index `state`, and the `keyword` and `vector` lens entries, all without a network call.

**Requirements.** F-11 acceptance ("Status reports the model name and the time of the last index"). EP-05 returns this same data from its tool. F-9 acceptance (the key is never printed). The INDEX status shape, and the rule that `status` exits 0 in every state.

**Dependencies.** Schema 2, and Index with embeddings for the test scenarios.

**Files.**

- Modify `src/codegrasp/index.py`, where EP-03's status report lives.
- Modify `tests/test_index.py` (the status tests).
- Modify `README.md`.

**Approach.**

- Add `model` and `dimensions` to EP-03's status report.
- Status runs the same schema and model check as search, read-only. A model or schema mismatch gives `state` `needs_rebuild`, with the rebuild message as its reason.
- Start the `lenses` list from the INDEX status shape, with two entries. Each entry has `name`, `available` (true or false), and a `reason` when false.
  - With `missing` or `needs_rebuild`, both entries are unavailable, with the state's reason.
  - Otherwise, `keyword` is available. `vector` is available when the key is set, and unavailable with the INDEX key wording when it is not.
  - With `indexing` or `incomplete`, both stay available. Search adds its partial-index note.
- `available` means the lens can be asked. Status calls nothing and starts nothing to find out. F-17 and F-18 add their entries to the same list.
- The key's value never appears. There is no separate key field, because the vector entry's reason names the key.
- README, in this commit: the new status fields, in "Commands and exit codes".

**Test scenarios.** In `tests/test_index.py`.

- After a build with the fake transport, status shows the model `voyageai/voyage-code-4`, a vector length of 64, a last index time, `state` `ready`, and both `keyword` and `vector` available.
- With the key removed after a build, `vector` is unavailable, its reason uses the INDEX key wording, and `keyword` stays available.
- With a changed model id in `meta`, `state` is `needs_rebuild` with the rebuild message, both lens entries are unavailable with that reason, and the command exits 0.
- With no index, status exits 0, `state` is `missing`, the model fields are null, and both lens entries are unavailable with the no-index reason.
- With the key set to a sentinel value, the sentinel appears in neither the text nor the JSON output.

**Verification.** `codegrasp status --json` on the fixture repo holds every new field, with the values above.

---

## Verification Contract

| Gate | Command | When |
|---|---|---|
| Default suite, offline | `env -u OPENROUTER_API_KEY uv run pytest` | Before every commit |
| Live check | `uv run python scripts/openrouter_live_check.py`, with a real key | Once, before the embedding client, and again whenever the pinned model changes |
| Smoke on a real repo | `codegrasp index --repo <checkout>`, then `codegrasp search "<plain question>" --repo <checkout>` | Once, before opening the pull request, and only after the no-collection result allows sending that repo's code |
| Review gate | `/ce-code-review`, then `/ie-review`, then `/cubic-loop` in local mode | On the exact commit that becomes the pull request head |

The suite must pass with the key unset and no network. EP-03's guards make any unstubbed network call, including a name lookup, fail the run, so a green suite proves it stayed offline.

---

## Definition of Done

- Every test scenario above exists and passes, offline and with no key.
- The live check has run. Its outcome is in the pull request description and the README.
- The client always adds Voyage's documented prefix and never sends `input_type`.
- AGENTS.md hard rule 6, docs/PRD.md (F-9, the section 5 table, and a v1.6 changelog line), docs/EPICS.md (EP-04 "How"), and the README all name `voyageai/voyage-code-4`, in the same commits as the code.
- The README describes `index` with the key, the "Search" section, the status fields, the cost, and "What leaves the machine", in the INDEX section order.
- The EP-04 done-when holds: a stubbed test returns a known fixture line for a plain question, and a missing key does not create the index.
- The Phase 1 exit line holds for this epic: a one-line edit re-embeds only that file.
- No code from abandoned attempts is left in the diff.
- The review gate in AGENTS.md passes on the pull request head.

| Unit | Done when |
|---|---|
| Live check of the OpenRouter call | The report is in the pull request description, with the vector length, the response fields, the prefix comparison, and the no-collection result. |
| Embedding client | The client tests pass offline, every request went to the embeddings URL, and every doc names the full model id. |
| Schema 2 | Every chunk has a vector, chunk and keyword row counts always match, and a mismatched index refuses with the rebuild message. |
| Index with embeddings | No key creates nothing, a one-line edit re-embeds one file, a file that spans two requests commits whole, and a failed run says how far it got and resumes. |
| Hybrid search | The known fixture line comes back first, both lens-only hit kinds appear, dropped words and partial indexes are noted, and the index is unchanged after a search. |
| Status | The status JSON shows the model, the vector length, the state, and the `keyword` and `vector` lens entries, and a model change shows `needs_rebuild`. |
