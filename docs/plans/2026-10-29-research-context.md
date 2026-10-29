# Local research context extension

David requested a reusable map of a large research checkout, compact relevant context and deeper source reads. This extends the existing Phase 1 index and retrieval work. It does not add a check runner, model harness, application database or graph engine.

The explicit options are `--keyword-only`, `--profile documents` and `--path`. Default code ranking and embedding behavior remain available. The new map/read operations reuse the stored file hashes and Markdown chunks. They expose observed labels and bounded source evidence, not generated summaries or claims of complete understanding.

Converse Insights is the first consumer. It supplies the chosen landscape question and a configured corpus root. CodeGrasp remains usable through its own CLI and MCP by other clients. No Converse Insights dependency is added here.

A local-only first build cannot authorize an MCP upload. Schema upgrades preserve existing keyword rows and vectors; old clients must upgrade before reading a schema 3 index. The source checkout remains unchanged apart from its ignored `.codegrasp` cache.

The 29 October 2026 first research build took 13.54 seconds, indexed 1,702 of 11,622 Git-listed files, and produced 6,688 chunks without provider calls. Skip reasons are reported, not counted as reviewed content. Later embedding and Jev comparisons must measure retrieval quality plus full preparation, refresh, query, time, token and cost effects. Gossip informs the evaluation method; it is not a ready retrieval backend.

David explicitly waived the full review and CI gate for this prototype pull request and asked for a working branch. Focused behavior checks and a local corpus smoke check still protect the basic operation. No live embedding requests are part of validation.
