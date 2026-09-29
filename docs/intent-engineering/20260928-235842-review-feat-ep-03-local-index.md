# ie-review: feat/ep-03-local-index

- **Run:** 20260928-235842-80006540, completed 2026-09-29.
- **Branch:** `feat/ep-03-local-index`, reviewed at `c539958` against `main` (`3503797`). The fixes below are in the commit that adds this report.
- **Context:** review, as step 2 of the pre-PR gate (ce-code-review, then ie-review, then cubic-loop).
- **Verdict:** Ready. Nine findings are fixed. Two design calls are deferred to GitHub issues, and four low items are declined with reasons.

**Intent.** This PR lands EP-03 "The local index" (F-6, F-7, F-8) with the docs it builds on. The code is a Python 3.12 command: a git-based walk with one deny list, Ruby and Markdown chunking, a SQLite store under `.codegrasp/`, an incremental index run, and the `index` and `status` commands with the shared text, JSON, and exit-code contract.

**Lens team.**
- predictability and simplicity: always on.
- convention: the repo has AGENTS.md, CLAUDE.md, and a Python stack doc.
- experience: the command's output, errors, and README steps are the user surface.
- architecture: a Python architecture pack exists, and the diff adds structural modules.

## Applied

| # | File | Fix | Lens |
|---|------|-----|------|
| 1 | `src/codegrasp/chunk.py:276` | The shortcut comment uses `# NOTE:`, as INDEX-phase-1.md requires, not a private tag. | convention |
| 2 | `src/codegrasp/index.py:50` | `_run` types its `root` argument. | convention |
| 3 | `src/codegrasp/store.py:122` | `_locked` types its `handle` argument. | convention |
| 4 | `src/codegrasp/walk.py:167` | Error messages name the resolved folder, not the `.` default of `--repo`. | experience |
| 5 | `src/codegrasp/cli.py:16` | Counts read `name: count`, so no label needs a plural. | experience |
| 6 | `README.md:59` | The `needs_rebuild` row names every cause: another schema version, other chunk rules, an unreadable file, or git tracking `.codegrasp/`. | experience, predictability |
| 7 | `src/codegrasp/index.py:163` | `status` fills its counts only after every read works, so a damaged index shows no half-read values. | predictability |
| 8 | `src/codegrasp/cli.py:94` | The `status` help says it never changes the index. | predictability |
| 9 | `src/codegrasp/walk.py:112` | Child processes do not get git's pathspec variables, and the committed-index check fails closed when git fails. | predictability |

Validation: 217 tests pass, and the pyflakes lint is clean. A mutation check removed each fix and saw a test fail (7 of 7). The comment-run timing test now times the comment walk alone. The whole-chunker version failed under a load average of 63.

#9 came in at confidence 50, below the gate. The orchestrator reproduced it before the fix: with `GIT_LITERAL_PATHSPECS=1`, git lists no tracked file under `.codegrasp/`.

## Findings

### P2: Moderate

| # | File | Issue | Principle | Lens | Conf |
|---|------|-------|-----------|------|------|
| 10 | `src/codegrasp/index.py:50` | `_run` holds setup, the per-file step, cleanup, and error translation in about 78 lines | architecture | architecture | 100 |
| 11 | `src/codegrasp/index.py:133` | `status` cannot report denied-file counts, because the run stores nothing about denied files | ux-design | experience | 75 |

- **#10**: Deferred to a GitHub issue. EP-04 adds the embedding step to this same loop, so the split belongs with that change. See Tensions.
- **#11**: Deferred to a GitHub issue. Storing the counts, never the paths, would answer "did the last run exclude my secrets" from `status`. It adds a field to the status contract, so it is a design call. See Tensions.

### P3: Low

| # | File | Issue | Principle | Lens | Conf |
|---|------|-------|-----------|------|------|
| 12 | `src/codegrasp/chunk.py:85` | `windows` and `span_chunks` take seven parameters | architecture | architecture | 75 |
| 13 | `src/codegrasp/walk.py:109` | `Entry.pattern` has no reader in production code | yagni | simplicity | 75 |
| 14 | `src/codegrasp/walk.py:287` | `scan` lists the repo itself when no paths are given, and only tests do that | yagni | simplicity | 75 |
| 15 | `src/codegrasp/index.py:154` | `status` JSON gives `schema_version: null` for an index whose version it read | api-design | predictability | 75 |

- **#12**: Declined. A new type for three always-paired values costs more than two parameters save. See Tensions.
- **#13**: Declined. The EP-03 plan asks the walk to name the pattern that denied a file, and a test pins that `/vendor/` did it.
- **#14**: Declined. The default is a convenience with no cost, and callers that pass the paths are unaffected.
- **#15**: Declined. The reason text already names the found version and the next step.

## Tensions

- **#10, a short function against threaded state.** Splitting the loop body out of `_run` makes each part short. But the helper needs five running counters, unless they move into one small object, and that is a second design decision.
- **#11, secrecy against a complete status.** The run keeps no trace of a denied file. That is why `status` cannot report denied counts. Counts alone reveal no path, but they are a new stored fact and a new status field.
- **#12, parameter count against YAGNI.** A `ChunkMeta` type removes two parameters per call but adds a type that every caller builds, for two single-file functions with keyword defaults.

## Observations

- Ctrl-C during `codegrasp index` prints a Python traceback. The resume still works. EP-04's embedding calls make runs long enough for this to matter, so EP-04 should turn an interrupt into the exit-1 stop message.
- `walk.read_file` reads any path it gets. Only `walk.scan` checks the deny list first. A later lens that reads a snippet by path must call `scan` or `deny_match` first.
- The chunk-rules trust check appears twice, in the run and in `status`. EP-04 adds a model check that `index`, `search`, and `status` all need. Fold them into one read-only check then.
- `chunk.py` is 430 lines, just over the 400-line signal, and `store.py` has 18 public functions against a signal of 15. Each module holds one concern: chunking in one, SQLite work in the other. Neither is a god module.
- The layering holds: `cli.py` calls only `index`, and `index.py` is the only caller of `store`, `chunk`, and `walk`.

## Coverage

- **Config:** defaults. No `.intense/` was found from the repo up to the filesystem root.
- **Config sources (auto):** 3 files (agents 2, workflows 1: `.github/workflows/test.yml`). Severity align: the test workflow gives a coverage note only.
- **Scope:** 48 changed files. There were no untracked files in scope.
- **Lens status:** predictability clean, simplicity clean, convention clean, experience clean, architecture clean. Every lens returned valid JSON with an artifact.
- **Suppressed:** 1 at anchor 50 (#9). The orchestrator verified it and fixed it.
- **Cross-lens agreement:** #6 (experience, predictability).

## Verdict

Ready. The nine applied fixes are verified by tests and a mutation check. #10 and #11 are design calls for GitHub issues when the PR opens. #12 to #15 are declined with reasons.
