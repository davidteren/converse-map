# The context call

**Status:** Picture. 2026-09-27. This is the destination. It is not a phase.
**Build order:** [ROADMAP.md](ROADMAP.md). Phase 1 is still meaning search, exact search, and symbol lookup on one machine.
**Scheduled features:** [PRD.md](PRD.md). Do not build a lens named here until that file gives it a feature id.

---

## 1. What we want

**What.** One call an agent can make, any time it needs the truth of a codebase. The same call serves planning, making a change, and reviewing that change.

**Why.** An agent with the wrong slice of the repo writes a plausible change in the wrong place. It misses who else uses the code. It misses what else moves. It misses the requirement the change was supposed to meet. Finding that on the pull request is late. The call exists so the agent starts with the slice that matters, and so the slice is small enough to spend.

**How.** Under the call, several lenses run. The agent does not pick the lens. The call returns one packet. A lens that cannot run is named as a skip. A skip is not a fact.

The call does not answer the task. It does not write the plan, the code, or the review. The skill that is running does that. CodeGrasp hands that skill the context.

---

## 2. What the packet holds

A question such as "what is this, and what happens if it changes?" returns:

| Part | What it tells the agent |
|---|---|
| Place | The file, the line range, and a short snippet |
| Code facts | The symbol, its kind, where it is defined, who uses it, and what it uses |
| Side effects | What else moves when this runs, or when this changes: a write, a job, mail, a payment, an external call, a callback the tool can resolve |
| Limits | The side effects the tool cannot see. Named. Not guessed |
| Business facts | The requirement, the acceptance text, and the behaviour that must stay true. Only when a person provided that source |
| Quality facts | An inspection, a failed check, or a stored finding on this path, when one exists |
| Lenses | Which lens answered, and which lens was skipped |

Fine-grained use and business meaning arrive together. A method name with no callers is half a fact. A ticket with no file is half a fact. If one half is missing, the packet says so.

---

## 3. The same call at three moments

| Moment | The question | What a good packet changes |
|---|---|---|
| Planning | What will this work touch? | The plan names the real files, the callers, and the requirement |
| Changing | What must stay true if I edit this? | The edit stays inside the slice, and the side effects stay in view |
| Reviewing | Does this diff match the intended behaviour? | The review can see a missed caller, a missed side effect, or a missed requirement |

The question changes. The packet shape does not. A planning skill, a work skill, and a review skill all call the same mechanism.

---

## 4. The lenses under the call

The agent sees one call. These lenses are the machinery.

### Meaning, with the chunk situated

A bare chunk often loses the fact that makes it findable. "Revenue grew by 3%" does not say which company or which quarter. Anthropic's contextual retrieval puts a short situating line on each chunk before the embedding and before the keyword index. In their tests, that cut failed retrievals by 49%. With a rerank step, by 67%. Those numbers are their claim. Our pass rule is the Augment comparison (F-21 in the PRD).

For code, the situating line is more than the file name. It can carry the symbol, the callers the tool can see, and the business term from a provided requirement. The chunk is then found by meaning and by exact words. A rerank step can keep the best few. That rerank is already a later feature (F-13). The first index already keeps the path and the symbol name on the chunk (F-7). The destination adds the call-graph line and the business line when those lenses have them.

A survey of contextual retrieval makes the same point in wider words. The match should use more than the isolated question: the task so far, the structure, and the source the question came from. We use that idea. We do not build a research system.

Source: [Anthropic, Contextual Retrieval](https://www.anthropic.com/engineering/contextual-retrieval). Also [LLM DevPro on context retrieval](https://llmdevpro.com/rag/context-retrieval/) and [Emergent Mind, contextual retrieval](https://www.emergentmind.com/topics/contextual-retrieval).

### Exact text

Some questions are a string: an error code, a column name, a method name. Meaning search misses them. Exact search is the lens for that. It is already scheduled (F-17). Anthropic's write-up uses BM25 for the same reason. We call ripgrep. We do not write a second scanner.

### Structure: the facts an editor already has

An editor does not treat code as text. IntelliJ's Program Structure Interface (PSI) parses a file into a syntactic and semantic model. From that model the IDE resolves a name to its definition, finds every use, and shows hierarchy and type. The guides "Understanding code" and "Explain code" sit on that model. Explain code is a consumer of the facts. It is not a lens we need to copy. We want the facts.

A language server is the first way to ask for a definition and for references (F-18). It is thinner than RubyMine (risk R6 in the PRD). Rails callbacks and `send` are the known hole, as they are for the index's syntax chunks (risk R2). The destination is those IDE facts, including the ones a language server misses, without embedding IntelliJ inside this repo. Until a feature id exists, we do not embed the IDE, and we do not claim its facts.

Sources: [PSI](https://plugins.jetbrains.com/docs/intellij/psi.html), [Understanding code](https://www.jetbrains.com/guide/java/tutorials/getting-started-intellij-idea/understanding-code/), [Explain code](https://www.jetbrains.com/guide/ai/tips/explain-code/).

### Static analysis

The same model that navigates code also flags it. Qodana runs JetBrains inspections outside the IDE, in a pipeline: quality, security, licenses, and a gate the build can fail. An inspection on a path is context. It tells the agent what is already wrong before the agent edits, and what the change must not make worse.

The scheduled checks are lint, tests, and Mutineer, plus a finding stored on a path (F-20). The destination adds inspection results to the same packet. A missing analyser is a skip.

Source: [Qodana](https://www.jetbrains.com/qodana/).

### History, conventions, and the live index

Augment's context engine keeps a live map of the stack: what is active, what is deprecated, how services connect, and what the person is working on. It also uses commit history, the patterns the team repeats, and outside sources such as docs and tickets. The point of their engine is a small, sharp slice. On their Opus 4.7 runs they report about 32% fewer tokens and about 33% less spend than Claude Code, at a similar pass rate. That is their claim. It is the reason F-21 exists. It is not a result we have earned.

JetBrains Context is the same kind of layer from the IDE vendor. It builds a semantic index as the repo changes, answers a question without making the agent open file after file, and can look across repos that are not checked out. They report up to 68% fewer turns, 59% less latency, and 48% less cost on their benchmarks. That is their claim too.

The destination is that shape. One live index. A question returns the slice. The agent spends the turn on the change. The first build is one checkout on one machine. A shared index for one branch is already a later phase (F-19). More than one repo in one call has no feature id yet.

Sources: [Augment Context Engine](https://www.augmentcode.com/context-engine), [Auggie cost and quality](https://www.augmentcode.com/blog/auggie-beats-claude-code-on-cost-and-quality), [JetBrains Context](https://blog.jetbrains.com/ai/2026/07/introducing-jetbrains-context-repository-intelligence-for-coding-agents/).

### Business requirements, when they are provided

Code facts do not say why the code exists. A ticket, a product requirements document, or a spec does. The destination attaches that text to the code it names, and it carries the side effects the requirement cares about.

The source is used when a person provides it. A Jira epic, a markdown requirements file, or a spec path are all valid inputs of that kind. The call does not go and collect mail, tickets, or wikis on its own. If no source was provided, the business half of the packet says "not provided." It does not invent a requirement.

The first build reads the target repo only. This lens waits for a feature id.

### Side effects, on purpose

This lens is the one the other lenses exist to feed.

A side effect is anything that moves because this code ran, or because this code changed. Examples: a row written, a job queued, a message sent, money taken, a flag flipped, a callback fired, another service called.

Some of those are visible as references. Some are visible only in the method body. Some are visible only in a requirement ("do not email the payer"). Some, in Rails, are not visible to a language server at all.

The packet lists the side effects it can show, with the file and the line. It lists the kinds it could not check. It does not fill the gap with a guess.

---

## 5. What is already a slice

| Destination lens | Where it is scheduled |
|---|---|
| Meaning search, path and symbol kept on the chunk | F-6, F-7, F-10. Phase 1 |
| Exact text | F-17. Phase 1 |
| Definition and references through a language server | F-18. Phase 1 |
| Same questions as Augment, then a keep-or-drop decision | F-21. Phase 1 |
| Lint, tests, Mutineer, a finding on a path | F-1 to F-5, F-16, F-20. Phase 2 |
| Rerank of the best hits | F-13. Phase 3 |
| A spec file used as a query | F-12. Phase 3 |
| Code and docs as two groups, for the agent to compare | F-22. Phase 3 |
| A shared index that refreshes when the branch moves | F-19. Phase 3 |

---

## 6. What the picture names, and no feature id covers yet

Do not build these because this file mentions them. Add the id to the PRD first.

- Situating a chunk with its callers and with a provided requirement, before the embedding and the keyword index.
- IDE-grade structure beyond a language server: resolve, every use, hierarchy, and type, including the Rails facts RubyMine can see.
- Inspection results, of the kind Qodana runs, inside the packet.
- Commit history and the patterns the team repeats, as context rather than as a log the agent must read.
- A provided ticket or requirements file attached to the code it names.
- Side effects gathered from those lenses, with an honest list of what was not checked.
- More than one repo in one call.

---

## 7. Rules that stay

1. One call. The agent does not have to remember the lenses.
2. A missing lens is a skip, with a reason. It is not an empty success.
3. The packet stays small. A weaker answer that spends more tokens fails the Augment bar (F-21).
4. Vendor claims are not the pass rule. The pass rule is our own comparison, written in this repo.
5. Outside documents enter only when a person provides them.
6. This repo does not embed IntelliJ, does not copy Mutineer, and does not edit the skills that call it.
7. The build order in the roadmap wins over this picture until the PRD says otherwise.
