# dte-test-auditor: EP-04 Search

_2026-09-29. Branch `feat/ep-04-search`, audited at `9e578f5`. The fixes are in `28ce7a4`._

- **Tools used:** coverage.py for line and branch coverage (run through `uv run --with coverage`, so the lockfile does not change). A mutation script that bends one guard at a time in a copy of the repo and runs the whole suite. The copy keeps the working tree safe.
- **Tools unavailable:** SimpleCov and mutant are Ruby tools, and this is a Python package. mutmut is not set up here. The rails-test-smell-checker reads Rails tests only.

## Verdict

The EP-04 tests covered the paths that the plan named, and missed many failure paths that it did not name. Health: 7 of 10 before the fixes, 9 of 10 after.

- The suite grew from 333 to 387 tests. It still needs no key and no network.
- Coverage of the six EP-04 modules went from 98% to 99% (line and branch). `embed.py`, `search.py`, and `cli.py` are at 100%.
- The first mutation sweep bent 69 guards, and 23 changes went unnoticed. After the fixes, 21 of the 23 are caught. The other 2 change no behavior that a caller can see.
- The second sweep bent the 22 guards that the fixes added. The suite caught every one.

## Findings

| Severity | What | Where | Why it matters | Status |
|---|---|---|---|---|
| 🟠 | The plan's scenario "a chunk of a denied path never comes back as a hit" (plan line 576) had no test, and the code had no check. | `tests/test_search.py` | A file that a newer deny list covers could reach an agent's context. | Fixed in `28ce7a4` (deep review #1). |
| 🟠 | The removed-text test used the marker `cg-removed-marker`. FTS5 splits it into three words, so the test could not see words that stay in the keyword index. | `tests/test_index.py` | It passed while removed text stayed in the index file. | Fixed in `28ce7a4`: one-token markers, checked by their tails, for a removed file and for an edited one. |
| 🟠 | No test raised a transport error that the plan's table does not name: a TLS failure, a dropped connection, or a body that is not JSON. | `tests/test_embed.py` | A TLS failure stopped a whole search. Two mutants survived: the retry of a dropped connection and of a body that is not JSON. | Fixed in `28ce7a4` (deep review #3). |
| 🟠 | No test sent a reply with a vector of non-numbers, NaN, or zeros. | `tests/test_embed.py` | Three mutants survived. An all-zero vector would have crashed the unit-length step. | Fixed in `28ce7a4`. |
| 🟠 | Only 429 and 503 were tested as retried, and only 400 as final. | `tests/test_embed.py` | Two mutants survived: 408 and 504 dropped from the retried set. | Fixed in `28ce7a4`: one test writes out every retried status, and 404 joins 400. |
| 🟡 | Tokens, cost, and the embedded count were tested only on runs of one request. | `tests/test_index_embed.py` | Two mutants survived: totals that kept only the last request. | Fixed in `28ce7a4`: the stopped-run test checks the totals after two requests. |
| 🟡 | The fusion test gave the same order with or without the constant k = 60. | `tests/test_search.py` | A mutant that dropped the constant survived. | Fixed in `28ce7a4`: a case where "second in both lenses" must beat "first in one". |
| 🟡 | The one-snapshot read in search had no test. | `tests/test_search.py` | A mutant that removed the snapshot survived. | Fixed in `28ce7a4`: another connection deletes every chunk between the two lenses, and the vector lens still answers. |
| 🟡 | The snippet's 2,000-character cap had no test. | `tests/test_search.py` | A mutant that removed the cap survived. | Fixed in `28ce7a4`. |
| 🟡 | Four small paths had no test: the note while a run holds the lock, an empty question, a note line in text output, and "unknown" usage in the summary. | `tests/test_search.py`, `tests/test_index_embed.py` | Four mutants survived. | Fixed in `28ce7a4`. |
| 🟡 | The per-request progress line had no test. | `tests/test_index_embed.py` | A mutant that removed it survived. | Fixed in `28ce7a4`: the test checks every stderr line of a run of several requests. |
| 🟡 | The keyword words line was tested with a subset check that the path could also satisfy. | `tests/test_chunk.py` | Three mutants survived: no acronym split, no camel-case split, and the file extension kept. | Fixed in `28ce7a4`. |
| 🟡 | The live-check script had no offline test. | `tests/test_live_check.py` | It exited 0 when OpenRouter refused no-collection routing (deep review #7). | Fixed in `28ce7a4`: two tests replace its one network call. |
| 🟡 | No test ran `--rebuild` with a rejected key, no credits, or no network. | `tests/test_index_embed.py` | A rebuild deleted a working index first (deep review #5). | Fixed in `28ce7a4`. |
| 🟡 | The walk-phase stop message lost its only test when EP-04 moved the stored work to the embedding phase. | `tests/test_index_embed.py` | Its words no longer matched what the run did (deep review #10). | Fixed in `28ce7a4`. |

## Mutation results

The first sweep ran on `9e578f5`. The second sweep ran on the fixed code. It re-ran the 23 survivors and added 22 changes to the new guards.

| Guard that was bent | First sweep | Second sweep |
|---|---|---|
| 403 counts as a rejected key | survived | rewritten; the new 403 wording and the no-retry rule are both caught |
| 408 and 504 are retried (2 mutants) | survived | caught |
| A vector must hold numbers, finite ones, not all zeros (3 mutants) | survived | caught |
| A body that is not JSON is retried | survived | caught |
| A dropped connection is retried | survived | rewritten; the new OSError rule is caught |
| Search words are quoted | survived | survived: equivalent, see below |
| An empty question is refused | survived | caught |
| Both lenses read one snapshot | survived | caught |
| The note while a run holds the lock | survived | caught |
| The fusion constant k = 60 | survived | caught |
| The 2,000-character snippet cap | survived | caught |
| A note prints as a text line | survived | caught |
| Unknown usage prints as "unknown" | survived | caught |
| Tokens, cost, and the embedded count add up (2 mutants) | survived | caught |
| The per-request progress line | survived | caught |
| The vectors of a committed file are released | survived | survived: equivalent, see below |
| Keyword words split acronyms and camel case, and drop the extension (3 mutants) | survived | caught |
| The 22 guards that the fixes added | not run | all caught |

After the second sweep, I also removed the new status check for a key with a line break, by hand, and its test failed.

**Equivalent mutants (kept):**
- **Unquoted search words.** The query holds only lower-cased runs of letters and digits. FTS5 reads its operators only in capitals, so no question can form query syntax. The quotes are a second guard.
- **Releasing a committed file's vectors.** This changes memory use only.

## Quality lens

- **Weak assertions:** none found. Each test checks an observable result: an exit code, an exact message, request bodies and counts, the recorded waits, index rows, or file bytes.
- **Mocking:** tests replace one network call, `embed.urlopen`, with a fake that follows OpenRouter's reply shape. Failures come from one replaced function at a time. Every end-to-end test runs the real git, SQLite, and chunkers on a copy of the fixture repo.
- **Exact text:** many tests pin exact messages. That is on purpose: the INDEX contract fixes the messages and the `codegrasp:` prefix.
- **Timing:** the client's waits go to a list, so no test sleeps.

## Not fixed (low value)

- Three database-failure branches have no test: the run report when the chunk count fails (`index.py:95`), the rebuild advice when the count fails (`store.py:175`), and a schema error that is not about FTS5 (`store.py:264`).
- The live check still sends its first two calls without the `provider` field. The plan's three-call design tests the prefix and the routing apart.
