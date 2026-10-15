# EmbeddingGemma 2 vs Voyage code 4: benchmark results

Run on 2026-10-15 on an Apple M1 with 16 GB. Both models embed the same chunk text that the CodeGrasp index uses. The question sets were committed (c841753) before any model ran. A hit means the right file is in the top 5. Raw data is in `results/`.

| Repo | Model | Embed time | Hits (top 5) | MRR | Query time (median) | Peak memory | Cost |
|---|---|---|---|---|---|---|---|
| CodeGrasp @ 6a9cd48 (63 files, 536 chunks) | Voyage code 4 (API) | 24 s | 12 of 12 | 0.96 | 1,094 ms | | $0.03 |
| CodeGrasp | EmbeddingGemma 2 (local, MPS) | 299 s | 12 of 12 | 0.88 | 53 ms | | $0 |
| Miela @ 1fa0b978 (1,072 files, 7,384 chunks) | Voyage code 4 (API) | 218 s | 10 of 14 | 0.50 | 910 ms | 424 MB | $0.29 |
| Miela | EmbeddingGemma 2 (local, MPS) | 13,239 s (3 h 41 min) | 12 of 14 | 0.64 | 45 ms | 3,084 MB | $0 |

MRR is the average of 1 divided by the rank of the first right file.

## Notes

- On Miela, the local model was 60 times slower to embed (0.6 against 33.8 chunks per second).
- Voyage's 4 Miela misses all had Markdown notes or test files ranked above the real code file. The local model found 3 of those 4. Both models missed the "two syncs for the same person and month" question.
- The local model missed one question that Voyage ranked first (time tracker entries mapped to a client code).
- 14 questions on one repo is a small sample. A 2-question difference is not a firm win.
- The local run uses Torch through sentence-transformers. CodeGrasp rule 2 and risk R5 ban Torch, so this is a spike, not a candidate to ship as is.

## Code first in the real search (keyword plus vector, fused)

`search.code_first` puts every code chunk before every Markdown or test chunk, after the fusion and before the limit cut. `bench/search_bench.py` asks each question through the real `search()` twice, plain and code first, with one question vector. Voyage code 4 indexes, built 2026-10-15.

| Repo | Rule | Hits (top 5 files) | In the default 8 hits | MRR |
|---|---|---|---|---|
| CodeGrasp | plain | 12 of 12 | 12 of 12 | 0.77 |
| CodeGrasp | code first | 12 of 12 | 12 of 12 | 0.92 |
| Miela | plain | 11 of 14 | 11 of 14 | 0.64 |
| Miela | code first | 12 of 14 | 12 of 14 | 0.75 |

No question ranked lower under code first. The keyword lens already lifts plain Miela from 10 to 11 hits over the vector lens alone. Two Miela questions stay outside the top 5: "two syncs for the same person and month" (rank 27 to 9) and "two active codes for the same client and code pair" (rank 16 to 6).

Risk: every question in both sets asks about code. A question about a design note now gets that note only after any code hit. Results for that are untested.
