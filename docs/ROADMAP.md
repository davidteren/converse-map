# CodeGrasp: Roadmap

Phases are effort, not dates. Exit lines are things you can do, not files that exist.

---

## Phase 1. The gate

**About one weekend.**

Build EP-01 and EP-02.

No API key. No index. No network.

**Why this is first.** A command that can fail is useful the day it exists. The index needs a key, a model, and chunking. Those can wait until the runner tells the truth.

**Exit.** You can point `codegrasp` at a Ruby repo, run lint, tests, and Mutineer, and get pass or fail. If Mutineer is missing, the report says skipped, and that line is not a pass.

---

## Phase 2. The index

**About two weekends.**

Build EP-03, EP-04, and EP-05.

Needs `OPENROUTER_API_KEY` for real embedding. The default test suite still uses a stub.

**Why this is second.** Search depends on chunks. Chunks depend on a place to store them. The agent connection comes after the command returns the same answer, so MCP does not invent a second search.

**Exit.** You can ask a plain question about a repo and get a file, a line range, and a snippet, from the command and from MCP. A one-line edit does not re-embed the rest of the repo.

---

## Phase 3. The same gate in more places

**About one weekend.**

Build EP-06.

**Why this is last.** GitHub should run the gate you already trust. Rerank and the spec check need the index from Phase 2.

**Exit.** A pull request can fail because CodeGrasp exited 1, without an embedding key. A spec file can list the code and docs it is likely to touch.

---

## Not in these phases

- Accounts, billing, or a hosted multi-user server.
- Documents outside the target repo.
- Postgres.
- Copying Mutineer into this repo.
- Reviving the 2025 local Qodo model.

---

## Revisit when

| Trigger | Look again at |
|---|---|
| Phase 1 checks are slow on Miela | Limit Mutineer to the diff (risk R3 in the PRD) |
| Search misses Rails callbacks | Say so in the report, or add an editor tool. Do not pretend the index sees `send`. |
| The embedding bill or the model quality is wrong | Change the pinned model and rebuild. Do not mix models. |
| David decides to open the repo or sell a hosted gate | License is already MIT. Hosting is still out of scope until a new requirements pass. |
