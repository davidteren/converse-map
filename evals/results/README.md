# Results

One markdown file per run:

`YYYY-MM-DD-<scenario-id>-<config>.md`

The date is the day you sent the prompt. `<scenario-id>` is the scenario's id, such as `s01-association`. `<config>` is a slug from [matrix.md](../matrix.md): `baseline`, `ruby-lsp`, `jetbrains`, `codegrasp`, `ruby-lsp-codegrasp`, `jetbrains-codegrasp`, or `all`.

Example: `2026-10-23-s01-association-jetbrains.md`.

Copy the scenario's record block and fill it. Write the gold before the session, and copy the same gold into every config for that scenario. Score with [rubric.md](../rubric.md).

A skip file still uses the name. Set `skip:` to the reason, and leave the scores blank. A skip is not a pass.

An invalid run uses the name too. Set `invalid:` to the reason. Leave the scores blank.

`artifacts:` is a local path, usually `evals/results/artifacts/YYYY-MM-DD-<scenario-id>-<config>/`, for a transcript or a screenshot. That directory is gitignored. Do not commit it. Do not put `OPENROUTER_API_KEY` or a `.env` in either place.
