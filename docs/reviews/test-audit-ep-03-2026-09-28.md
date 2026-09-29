# dte-test-auditor: EP-03 The local index

_2026-09-28. Branch `feat/ep-03-local-index`, audited at `6280942`. The fixes are in `b309648`, except the first finding: the deep review found it first, and `6280942` fixed it._

- **Tools used:** coverage.py, for line and branch coverage (run through `uv run --with coverage`, so the lockfile does not change). A mutation script that removes one guard at a time and runs the whole suite.
- **Tools unavailable:** SimpleCov and mutant are Ruby tools, and this is a Python package. The rails-test-smell-checker reads Rails tests only. mutmut is not set up here. The ce-code-review testing reviewer stalled twice, so I read the tests myself.

## Verdict

The EP-03 tests catch real breakage. Health: 8 of 10.

- The suite has 169 tests, and it needs no key and no network.
- Line and branch coverage went from 96% to 98% with the tests this audit added.
- Across this work, every targeted mutation was caught in the end: 16 on the index run and the commands, 2 on the stop count, 18 on the review fixes, and 8 on the adversarial fixes.
- Coverage alone hid two bugs. The "every line in exactly one chunk" test ran on 2 fixtures at one cap only, and it missed a dropped doc comment and a dropped block opening line.

## Findings

| Severity | What | Where | Why it matters | Status |
|---|---|---|---|---|
| 🟠 | The line-coverage test ran on 2 fixtures at the default cap only. | `tests/test_chunk_ruby.py`, `test_every_non_blank_line_lies_in_exactly_one_chunk` | Two chunking bugs passed it: a doc comment above a body's first method, and the opening line of an oversized block, were in no chunk. | Fixed in `6280942`: it runs on 5 fixtures at two caps. |
| 🟠 | The skip rules for minified files, source maps, and SVG had no test. | `src/codegrasp/walk.py`, `name_skip` | The README states these rules. A break would put minified text in the index with no failing test. | Fixed in `b309648`: `test_the_name_skip_rules`. |
| 🟠 | The `ready` text output of `status` had no test. | `src/codegrasp/cli.py`, `format_status` | This is what a person reads most often. Only the `missing` text was checked. | Fixed in `b309648`: `test_status_text_when_ready_prints_the_counts`. |
| 🟠 | The branch for a file that vanishes after the listing never ran. | `src/codegrasp/index.py`, `_run` | That file must count as removed, and its chunks must go. | Fixed in `b309648`: `test_a_file_that_vanishes_after_the_listing_is_removed`. |
| 🟠 | Four chunker branches never ran. | `src/codegrasp/chunk.py`, `windows`, `oversized`, `leading`, `body` | These branches drop a blank-only window, split an oversized statement that has no block, keep a comment after a blank line out of the method below it, and keep a comment after a body's last statement. | Fixed in `b309648`: one test each. |
| 🟡 | The stop-early test accepted any "N of M files done" count. | `tests/test_index.py` | A wrong count passed. A mutation that swapped the finished count for the seen count survived. | Fixed in `3652b5b`: the test pins the exact count. |
| 🟡 | The lock-probe test released the probe on a 20 ms timer against a 100 ms retry. | `tests/test_store.py` | A slow CI runner could miss the window, and the test would fail at random. | Fixed in `b309648`: the probe is released in the retry's own sleep. |
| 🟡 | `split_lines` with no final newline, and the situated text of a method, had no test. | `src/codegrasp/chunk.py` | Both feed later epics: line numbers and the embedding text. | Fixed in `b309648`. |

## Quality lens

- **Weak assertions:** none found. Each test checks an observable result: an exit code, the exact stderr line, chunk spans, or database rows.
- **Mocking:** failure injection replaces one function at a time: `store.replace_file`, `store.set_meta`, `walk.list_files`, `walk._git`, or `store.lock_held`. Every end-to-end test runs the real git, the real SQLite, and the real parser on a copy of the fixture repo.
- **Exact text:** some tests pin exact messages. That is on purpose: the INDEX contract fixes the `codegrasp:` prefix, and the plan fixes the text of the `missing` reason.
- **Timing:** the heading test allows 1 second for work that takes about 5 ms. The old pattern took minutes on the same input.

## Not fixed (low value)

- `__main__.py` shows 0% because its test runs `python -m codegrasp` in a child process, which coverage does not follow. The test exists in `tests/test_cli.py`.
- Two read races are untested: `lstat` fails with an error other than "not found", and a file vanishes between `lstat` and `open`.
- The report's chunk total falls back to null when SQLite fails during the stop report. This is hard to trigger.
- `status` while a run holds the lock and the index file is unreadable has no test.
- No mutation tool is wired into CI. Add mutmut when the suite grows, and run it before the F-21 comparison.

## What this would replace or overlap

The ce-code-review testing reviewer covers the quality lens. Here it stalled, so this audit did that work by reading the tests. The mutation script does the job that mutant does for Ruby.
