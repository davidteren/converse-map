# CodeGrasp: Roadmap

Phases are effort, not dates. Exit lines are things you can do, not files that exist.

v1.1 changed the order. Context comes first, because brainstorm, plan, and work need the repo before a pull request exists. The gate comes second. It is how late findings are recorded, not the reason the product exists.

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

**Why this is second.** The early stages are only better if late findings are visible next time. The gate produces those findings. It does not rewrite the brainstorm, plan, or review skills.

**Exit.** You can run lint, tests, and Mutineer and get pass or fail. A missing Mutineer is a skip. A failure can be stored against a file for the next planning pass.

---

## Phase 3. The team machine, and the same checks in GitHub

**About two weekends.**

Build EP-06 and EP-08.

**Why this is last.** A shared index is the same search, on a machine that can keep up, refreshed when the branch moves. GitHub should run the gate you already trust locally.

**Exit.** A laptop can search the shared index for a branch that just changed, without rebuilding it. A pull request can fail because CodeGrasp exited 1. A spec file can list the code and docs it is likely to touch.

---

## Not in these phases

- Editing the brainstorm, plan, work, or review skills. Those stay outside this repo. They may read F-20 findings.
- Accounts, billing, or a public server.
- Documents outside the target repo.
- Embedding IntelliJ. Symbol lookup is a language server only.
- Copying Mutineer into this repo.
- Reviving the 2025 local Qodo model.
- Postgres, unless the shared index cannot serve readers from SQLite.

---

## Revisit when

| Trigger | Look again at |
|---|---|
| Meaning search misses a precise name | Exact search should already cover it. If it does not, fix EP-07 before adding another index. |
| Symbol lookup misses a Rails callback | Say so. Do not pretend it sees `send`. RubyMine remains the deeper tool. |
| The shared index is slow or locked | Then consider Postgres. Not before. |
| Mutineer is slow on a large repo | Limit it to the diff (risk R3 in the PRD). |
| The embedding bill or the model quality is wrong | Change the pinned model and rebuild. Do not mix models. |
| David wants the early skills to absorb findings on their own | That is a change to those skills, not a CodeGrasp phase. |
