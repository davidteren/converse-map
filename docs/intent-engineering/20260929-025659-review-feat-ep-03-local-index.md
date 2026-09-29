# ie-review: feat/ep-03-local-index, after the PR opened

- **Run:** 20260929-025659-8a76aeb6, completed 2026-09-29.
- **Branch:** `feat/ep-03-local-index` (PR #15), reviewed at `6a29073` against `c539958`, the commit the pre-PR ie-review checked. The fixes below are in the commit that adds this report.
- **Context:** review, as step 2 of the post-open gate (ce-code-review, then ie-review, then cubic on the PR).
- **Verdict:** Ready. Nine findings are fixed, and the fixes are verified by tests. One finding fell below the confidence gate.

**Intent.** Everything since the pre-PR ie-review: the fixes from that review (`4fe681a`), `database.yml` and `application.yml` denied at any depth (`f2c6d47`), and three rounds of post-open review fixes (`1a0379c`, `018fb1b`, `d8bc9d8`, `6a29073`). Those cover file reads that follow no link, git environment and config handling, the store's schema, snapshot, and link checks, the Ruby chunker's magic-comment pattern and class-head rules, Unicode case folding in the deny list and the committed-index guard, and corrections to plans and review records. Normal repos must index the same as before, and a denied file must never be opened.

**Lens team.**
- predictability and simplicity: always on.
- convention: the repo has AGENTS.md and CLAUDE.md, and the plugin has a Python convention doc.
- experience: the command's messages, its text report, and the README steps are the user surface.
- architecture: the plugin has a Python architecture pack, and the diff changes structural code in the walk, the store, and the chunker.

## Applied

| # | File | Fix | Lens |
|---|------|-----|------|
| 1 | `src/codegrasp/walk.py:225` | The committed-index guard reads the first path part of every tracked entry, so a submodule registered at `.codegrasp` is refused again. | predictability |
| 2 | `src/codegrasp/index.py:20` | The committed-index advice names the folder git really tracks, says when that name is an alias of `.codegrasp`, and ends git's options with `--`. | experience, predictability |
| 3 | `src/codegrasp/cli.py:31` | Every count in the index report has one shape, `label: total (part: count, ...)`. | experience, convention |
| 4 | `src/codegrasp/store.py:252` | `store.begin_read` starts the status snapshot, so every SQLite call stays in `store.py`. | architecture |
| 5 | `src/codegrasp/walk.py:140` | The strip of git's pathspec variables is gone: no git call passes a pathspec now. The behavior test stays. | simplicity |
| 6 | `src/codegrasp/walk.py:263` | `name_skip` folds names with `casefold`, as the deny list and the guard do. | convention |
| 7 | `tests/test_walk.py:287` | Two new test helpers lose their leading underscore, as every other helper in the suite. | convention |
| 8 | `docs/plans/2026-09-28-004-feat-f-17-exact-search-plan.md:87` | The F-17 plan no longer says ripgrep folds case as the walk does. The lens also drops a hit that `deny_match` denies, and the parity test adds `config/ſecrets.yml`. | predictability |
| 9 | `STATUS.md:4` | The handoff says what the PR now holds, and to check that its checks are green before the merge. | predictability |

Three observations were also acted on. The F-21 preflight exits 2 when `--calibrate` is set without an Anthropic key. The EP-03 plan's deny table says it is the list at plan time. The README skip list names nested git repos.

Validation: 260 tests pass, and the pyflakes lint is clean. A mutation check removed each code fix and saw a test fail (4 of 4). For #2, a test runs the printed `git rm` command and then indexes successfully.

- **#1** -- Round 3 took the first path part only from entries that hold a slash. A submodule is one entry, `.codegrasp`, with no slash, so it passed the guard, and its checkout could hold a planted index. The `:(icase)` pathspec before round 3 matched it.
- **#2** -- Round 3 made the guard catch aliases such as `.CodeGrasp` and `.codegraſp`, but the advice still said `git rm -r --cached .codegrasp`. git rejects that pathspec for both aliases ("did not match any files"), so the user could not follow the advice.

## Findings

### P3: Low

| # | File | Issue | Principle | Lens | Conf |
|---|------|-------|-----------|------|------|
| 10 | `src/codegrasp/index.py:33` | `run` lists the files before the lock, and `tracked` would report the same git failure | occams-razor | simplicity | 50 |

- **#10**: Suppressed at the confidence gate. The EP-03 plan wants every start check done before `.codegrasp/` exists, and the pre-listing is that check for the untracked walk.

## Tensions

- **#4, layering against YAGNI.** A one-line store function for one call site is small, but `store.py` already owns every other transaction boundary, so the seam costs little. Applied.
- **#5, YAGNI against defense in depth.** The strip protected a pathspec that no git call passes any more. The behavior test stays, so a later pathspec in `tracked` fails that test instead of passing quietly. Applied.
- **git's advice lines, security against DWIM.** `walk._stderr` keeps git's `fatal:` line and drops the advice. For another user's checkout, that advice is a command that turns off git's ownership check, and an agent could run it. The message still names the cause, "detected dubious ownership". Kept as it is.

## Observations

- `RULES` in `chunk.py` stays 1. Rounds 2 and 3 changed class-head rules, and nothing is released yet, so an index built on this branch needs one local `--rebuild`. After the merge, every chunk-rule change must bump `RULES`.
- The deny list is not part of the chunk fingerprint. After an upgrade that widens it, a newly denied file's chunks stay in the index until the next `codegrasp index` removes them. The EP-04 plan's hit filter covers search.
- `ensure_folder` repairs a changed `.codegrasp/.gitignore` without a line in the report. The README states the repair.
- `chunk.py` is 439 lines, over the 400-line signal, and `store.py` has 19 public functions, over the 15 signal. Each still holds one concern. Revisit `store.py` when EP-04 adds vectors to it.
- `walk.py` now holds three concerns: safe git calls, the deny list, and the no-follow read. It is cohesive, and it is the natural place to split if it grows.
- `codegrasp index` prints nothing until the run ends. That is fine at fixture scale; watch it on large repos.

## Coverage

- **Config:** plugin defaults. The repo has no `.intense/` config. Automatic source discovery found `.github/workflows/test.yml`, a test job with no review gate, so no severity was aligned.
- **Scope:** 23 files between `c539958` and `6a29073`. Files under `docs/intent-engineering/` are out of scope by rule. There were no untracked files.
- **Lens status:** predictability clean, simplicity clean, convention clean, experience clean, architecture clean. Every lens returned valid JSON with an artifact.
- **Suppressed:** 1 at anchor 50 (#10).
- **Cross-lens agreement:** #2 (experience, predictability) and #3 (experience, convention).

## Verdict

Ready. The nine applied fixes are verified by tests and a mutation check. The one suppressed item is a deliberate plan choice.
