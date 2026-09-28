# dte-deep-reviewer: EP-03 The local index

_2026-09-28. Branch `feat/ep-03-local-index` against `docs/phase-1-plans` (`f2f8a39`). Reviewed at `3652b5b` and `6280942`. The fixes are in `6280942`, `b309648`, and `f2149aa`._

## Verdict

EP-03 is ready for the pre-PR gate. Health: 8 of 10, because this review ran with fewer lenses than planned (see "How much of the review ran").

- The review found 34 issues: 1 high, 11 medium, and 22 low.
- Every high and medium issue is fixed, and so are most of the low ones. Four low issues stay open, each with a reason.
- The suite has 182 tests. For each fix, a mutation check removed the new guard and saw a test fail.

## Findings

Severity: 🔴 high, 🟠 medium, 🟡 low. "Lenses" names every reviewer that raised the issue.

| # | Sev | What | Where | Lenses | Status |
|---|---|---|---|---|---|
| 1 | 🔴 | A repo can commit `.codegrasp` as a link. The index then writes outside the repo, and `--rebuild` deletes files there. | `store.py`, `ensure_folder` | security | Fixed `6280942`: a linked or non-folder `.codegrasp` is refused with exit 2. |
| 2 | 🟠 | A file name that is not UTF-8 (possible on Linux) crashes every index run. | `walk.py`, `index.py` | cubic, correctness, adversarial, security | Fixed `6280942`: counted as skipped, "name not UTF-8", and not stored. |
| 3 | 🟠 | One line over 6,000 characters makes a chunk over the cap, up to 1 MB. | `chunk.py`, `windows` | cubic, adversarial, correctness | Fixed `6280942`: the file is skipped as "line too long". |
| 4 | 🟠 | A doc comment above a body's first method lands in no chunk. | `chunk.py` | correctness | Fixed `6280942`: the comments tree-sitter hangs on the class node are kept. |
| 5 | 🟠 | The opening line of an oversized block lands in no chunk, for example `RSpec.describe Invoice do`. | `chunk.py`, `oversized` | correctness | Fixed `6280942`. |
| 6 | 🟠 | Deny matching depends on letter case, so `.ENV` and `firebaseCredentials.json` are read. | `walk.py`, `deny_match` | security, correctness, adversarial | Fixed `6280942`. The F-17 plan now uses `--iglob`. |
| 7 | 🟠 | The deny list misses `id_ecdsa`, `id_dsa`, `*.ppk`, `.git-credentials`, `.pypirc`, `*.tfstate*`, `.ssh/`, and `config/application.yml`. | `walk.py`, `DENY` | security | Fixed `6280942`. |
| 8 | 🟠 | The Markdown closing-hashes pattern is quadratic. One crafted heading line can stall the run. | `chunk.py` | security | Fixed `6280942`: a linear pattern gives the same titles. |
| 9 | 🟠 | Each file-level magic comment, such as `# frozen_string_literal: true`, becomes a chunk: 223 of Miela's 2,540. | `chunk.py`, `body` | adversarial | Fixed `b309648`. |
| 10 | 🟠 | A damaged index makes `status` crash, and `index` gives "resume" advice that can never work. | `index.py` | predictability | Fixed `f2149aa`: `needs_rebuild` in `status`, exit 2 in `index`. |
| 11 | 🟠 | A failed first write (a read-only index file) exits 1, and `status` still says `ready`. | `index.py`, `_run` | experience, predictability | Fixed `f2149aa`: exit 2 "cannot use the index". Nothing ran, so `ready` is true. |
| 12 | 🟠 | A change to a cap or a chunk rule never re-chunks unchanged files, and `status` says `ready`. | `index.py` | adversarial, predictability | Fixed `f2149aa`: the index stores a fingerprint, and a change asks for `--rebuild`. |
| 13 | 🟡 | Setup errors, such as a read-only checkout, print a Python traceback. | `cli.py`, `index.py` | cubic, correctness, adversarial | Fixed `6280942` and `f2149aa`. |
| 14 | 🟡 | The short lock of a `status` probe can make a real run fail as busy. | `store.py`, `run_lock` | cubic, correctness, adversarial | Fixed `6280942`: the run tries again after 0.1 s. |
| 15 | 🟡 | After SQLite rolls back by itself on a full disk, a second ROLLBACK hides the cause. | `store.py`, `replace_file` | correctness, adversarial | Fixed `6280942`. |
| 16 | 🟡 | A run that starts between two `status` checks reads as `incomplete`. | `index.py`, `status` | correctness | Fixed `6280942`. |
| 17 | 🟡 | `memoize def x` is not a method chunk, though the plan's rule says it is. | `chunk.py`, `definition` | correctness | Fixed `6280942`: any call around one method counts. |
| 18 | 🟡 | `status` says `ready` for an index whose first run stopped before it wrote its state. | `index.py`, `status` | adversarial, predictability | Fixed `b309648`. |
| 19 | 🟡 | A permission, disk, or lock error, and an index from a newer CodeGrasp, all say "run `--rebuild`". That deletes a good index, and after EP-04 a rebuild costs money. | `store.py` | correctness, adversarial, predictability | Fixed `b309648`. |
| 20 | 🟡 | An empty class on two lines lands in no chunk. | `chunk.py`, `namespace` | adversarial, predictability | Fixed `b309648`. |
| 21 | 🟡 | A failed git listing leaves an empty index, and `--rebuild` deletes the old one first. | `index.py`, `run` | predictability | Fixed `b309648`: the run lists files before it touches `.codegrasp/`. |
| 22 | 🟡 | SQLite reuses chunk ids, so a stale row in EP-04's keyword table could point at another file's chunk. | `store.py`, schema | adversarial | Fixed `b309648`. |
| 23 | 🟡 | Three Ruby forms get wrong names: `def Invoice.x` inside Invoice, `class ::Invoice`, and `class << B`. | `chunk.py` | predictability | Fixed `f2149aa`. |
| 24 | 🟡 | The skip rules and the file types depend on letter case (`LOGO.SVG`, `README.MD`, `Invoice.RB`). | `walk.py`, `chunk.py` | predictability | Fixed `f2149aa`. |
| 25 | 🟡 | An empty index file reads as `needs_rebuild`, but a plain `index` accepts it. | `store.py`, `open_readonly` | predictability | Fixed `f2149aa`: it is `missing`. |
| 26 | 🟡 | A git error with two lines breaks the one-line stderr rule. | `walk.py`, `list_files` | predictability | Fixed `f2149aa`. |
| 27 | 🟡 | A read-only checkout prints raw error text, not a message that names the next step. | `store.py`, `ensure_folder` | experience | Fixed `f2149aa`. |
| 28 | 🟡 | `denied: 1 (dependency or build output 1)` is hard to read. | `cli.py`, `_counts` | experience | Fixed `f2149aa`: the count comes first. |
| 29 | 🟡 | `--repo` pointing at a file says "no such folder". | `walk.py`, `repo_root` | predictability | Fixed `f2149aa`: "not a folder". |
| 30 | 🟡 | The README says a pattern with no slash matches a file name (it also matches folders), and says `status` changes nothing (SQLite may add side files). | `README.md` | predictability | Fixed `f2149aa`. |
| 31 | 🟡 | A `def` inside `if` or `unless` at class level stays in a code chunk. The plan's rule says it is a method chunk. | `chunk.py`, `definition` | cubic | Deferred. A `ponytail:` note marks the limit. The text is still indexed. File a GitHub issue when the PR opens. |
| 32 | 🟡 | The run report does not name a file that turned from indexed to skipped. | `index.py`, `_run` | predictability | Deferred. The skipped count shows the file. File a GitHub issue when the PR opens. |
| 33 | 🟡 | Each file is its own transaction, so a run makes one fsync per file. | `store.py` | cubic | Not changed. A full Miela index took 0.75 s with either sync setting. |
| 34 | 🟡 | `chunks` is an object in the `index` report and a number in `status`, and `skipped` is `{}` in the `missing` state. | `index.py` | predictability | Kept. The INDEX contract does not tie the two commands' shapes together. |

## Confirmed vs disputed

**Confirmed by two or more lenses:** #2 (four lenses); #3, #6, #13, #14, and #19 (three lenses); #11, #12, #15, #18, and #20 (two lenses).

**Disputed:**
- **Busy message** (experience lens): the message says "call status to see when it ends", and `status` gives no end time. Kept. EP-05's plan fixes this exact wording, and it holds when an agent polls `status` until the state changes.
- **Long lines** (#3): the adversarial lens preferred cutting the chunk text at the cap. I skip the file instead, so a chunk's text is always whole lines of the file.
- **Name that is not UTF-8** (#2): the correctness lens checks the name before the deny list. I check it after, so a denied name still counts as denied. Neither path stores the name.
- **Rule changes** (#12): the adversarial lens proposed re-chunking everything by itself. I chose `needs_rebuild`, which works like the schema-version rule, so a paid re-embed after EP-04 is always a person's choice.
- **ValueError in the stop net** (adversarial lens): not added. The one known cause (#2) is fixed at its source, and any other ValueError is a bug that must stay loud.
- **`synchronous=NORMAL`** (#33, cubic): measured no gain on this machine.
- **`done` duplicates `files["seen"]`** (simplify pass): a false positive. The two differ on the failure path, where the message uses `done`, and a test now pins that count.

## Residual risks

- `config/database.yml` is anchored at the repo root, so a monorepo's `backend/config/database.yml` is read. The plan made this choice.
- `uv tool install --editable .` does not read `uv.lock`, so a person can get a different tree-sitter patch release than CI tests.
- The deny list covers common secret names. It is a floor, not a guarantee.
- An exception inside the Ruby chunker falls back to text windows, and the report does not count that fallback.
- EP-04 must delete keyword rows when it deletes chunks. Chunk ids are no longer reused, so a stale row now points at nothing.

## How much of the review ran

| Lens | Ran | Notes |
|---|---|---|
| cubic 1.10.5 | Yes | `cubic review -b docs/phase-1-plans`: 10 issues, 6 distinct. |
| ce-code-review | 3 of 11 reviewers | Correctness, security, and adversarial finished. Testing and maintainability stalled. Project standards, performance, API contract, reliability, agent-native, and learnings did not start. Every parallel agent stream in this session stalled or ran slowly: one 17-step task took 105 minutes. |
| Cross-model pass (Codex) | No | It ran twice and gave no output (a 600 s cap, then 300 s idle). The empty result is not a clean pass. |
| ie-review | 2 of 4 lenses as agents | Predictability and experience ran. Simplicity came from the ce-simplify-code pass (`3652b5b`). Convention came from a check against AGENTS.md by hand, which found no gap. |
| Test audit | Yes | `docs/reviews/test-audit-ep-03-2026-09-28.md`. It stands in for the testing reviewer. |
| Performance | By measurement | A full index of Miela (1,091 files, 7,606 chunks) takes about 0.75 s. The deny check costs about 47 microseconds per path. |
| Rails review | Not applicable | This is a Python package. The Ruby files are test fixtures. |
| Front-end lens | Not applicable | No front-end changes. The one `.erb` file is a test fixture. |
| Augment context retrieval | Not used | AGENTS.md hard rule 7 keeps Augment calls for F-21. |

The PR gate in AGENTS.md runs ce-code-review, ie-review, and cubic again on the PR head. That run should give the missing reviewers and the Codex pass another chance.

## What this would replace or overlap

The simplify pass and this review overlap on maintainability. The test audit replaces the stalled testing reviewer. Nothing here replaces the PR gate.
