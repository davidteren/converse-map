# Converse Insights Map: Roadmap

Phases are effort, not dates. Exit lines are things you can do, not files that exist.

The destination is one context call. The picture is [docs/CONTEXT.md](CONTEXT.md). These phases are the first slices of that call. Do not build a later lens because the picture names it. Add the feature to [docs/PRD.md](PRD.md) first.

v1.1 changed the order. Context comes first, because the early stage of the lifecycle needs the repo before a pull request exists. In Compound Engineering that stage is brainstorm, plan, and work. Spec-driven development, and other agentic lifecycles, have their own early stages. The gate comes second. It is how late findings are recorded, not the reason the product exists.

---

## Phase 1. Context on one machine

**About two weekends.**

Build EP-03, EP-04, EP-05, and EP-07.

Needs `OPENROUTER_API_KEY` for a real index. The default test suite stubs that call. Exact search needs ripgrep. Symbol lookup needs a language server and is allowed to be skipped.

**Why this is first.** This is the Augment replacement. A plan that cannot see the repo repeats the miss that Mutineer and the pull request would have caught later.

**Exit.** From MCP, you can ask a plain question and get a file and a line range. You can also search for an exact string. If a language server is installed, you can ask where a symbol is defined. A one-line edit does not re-embed the rest of the repo. The Augment comparison (F-21) has been run and written down. Augment stays in use until that record meets the bar in `docs/PRD.md`.

---

## Phase 2. The gate, and notes for the next plan

**About one weekend.**

Build EP-01, EP-02, and F-20.

No need for the embedding key.

**Why this is second.** The early stages are only better if late findings are visible next time. The gate produces those findings. It does not rewrite the skills of the lifecycle.

**Exit.** You can run lint, tests, and Mutineer and get pass or fail. A missing Mutineer is a skip. A failure can be stored against a file for the next planning pass.

---

## Phase 3. The team machine, and the same checks in GitHub

**About two weekends.**

Build EP-06 and EP-08.

**Why this is last.** A shared index is the same search, on a machine that can keep up, refreshed when the branch moves. GitHub should run the gate you already trust locally.

**Exit.** A laptop can search the shared index for a branch that just changed, without rebuilding it. A pull request can fail because Map exited 1. A spec file can list the code and docs it is likely to touch.

---

## Release track. Ready for a second user

**Not a phase.** It runs beside the phases, and it adds no lens.

Build EP-09: F-23, F-26, F-24, then F-25. F-27 (a team embedding endpoint) needs F-23 pull request one, merged, and its plan waits for two of David's decisions. The worklist is [docs/plans/INDEX-release.md](plans/INDEX-release.md).

**Why now.** David asked for it on 2026-11-10. Map works, but a new person needs a checkout and a long README to try it.

**Order.** Pull request one of F-23 (install in one step) can start now. The plugin, the usage skill, and the eval suite of F-26 (setup and usage skills) can start now. The setup skill and the docs of F-26 need pull request one of F-23, because the skill calls `conv-map doctor` and `conv-map setup`. The table, the harness, and the page of F-24 (the public comparison) can start now. F-21 (the Augment comparison) uses that harness, so the F-21 run in Phase 1 waits for that part. The published run of F-24 waits for F-18 (symbol lookup) and the F-21 record. Pull request one of F-25 (the project site) waits for pull request one of F-23 and for the first part of F-24. Its go-live waits for a public repo and for David.

**Exit.** On a clean machine, one install command and one setup command give an agent a working `status` call. The two skills install in one step. The comparison record and its harness are committed. The site builds from this repo. Map can call a team's embedding endpoint with a team token. Nothing is public until David says so for that target: the repo, the package, the image, and the site.

---

## Not in these phases

- Editing the skills of a lifecycle. Compound Engineering and spec-driven development are two examples. Other agentic lifecycles count too. Those skills stay outside this repo. They may read findings stored against a file (F-20 in docs/PRD.md).
- The agent's internal harness. A model update can change its reasoning, its built-in skills, and its workflows. This repo does not pin that behaviour.
- Accounts, billing, or a public server.
- Documents outside the target repo, until the PRD gives that lens a feature id. The destination can use a ticket or a requirements file when a person provides it.
- Embedding IntelliJ. Symbol lookup is a language server only, until the PRD gives IDE-grade facts a feature id. The destination still wants those facts.
- Copying Mutineer into this repo.
- Reviving the 2025 local Qodo model.
- Postgres, unless the shared index cannot serve readers from SQLite.

---

## Harness comparison

`evals/` compares RubyMine's MCP, Ruby LSP, and Map on the same Rails questions, alone and combined. David uses that record to choose the code-intel stack for the harness. It is not a phase, and it does not add a feature.

---

## Revisit when

| Trigger | Look again at |
|---|---|
| Meaning search misses a precise name | Exact search should already cover it. If it does not, fix EP-07 before adding another index. |
| Symbol lookup misses a Rails callback | Say so. Do not pretend it sees `send`. RubyMine remains the deeper tool. |
| The shared index is slow or locked | Then consider Postgres. Not before. |
| Mutineer is slow on a large repo | Limit it to the diff (risk R3 in the PRD). |
| The embedding bill or the model quality is wrong | Change the pinned model and rebuild. Do not mix models. |
| The early skills of a lifecycle should absorb findings on their own | That is a change to those skills, not a Map phase. The lifecycle may be Compound Engineering, spec-driven development, or another agentic lifecycle. |
