# Release track plan index

**What.** This is the worklist for the release track in [docs/ROADMAP.md](../ROADMAP.md): Map made ready for a second user. It lists four plans as nine work items, in build order, and one work item that has no plan yet.

**Why.** Map works, but a new person needs a checkout and a long README to try it. A tool that is hard to install is not tried, and a claim with no numbers is not believed.

**How.** Start a work item when the things it needs are done. An item that says "can start now" does not wait for the items above it. Read "Open pull requests to read first" before you start an item. Each plan names its files, its tests, and its done-when checks. The shared decisions below apply to every plan. If a plan and this index disagree, fix one of them in the same commit.

Ids here are the board ids only: F-1 to F-27 ([docs/PRD.md](../PRD.md)), EP-01 to EP-09 ([docs/EPICS.md](../EPICS.md)), Phase 1 to Phase 3 and the release track ([docs/ROADMAP.md](../ROADMAP.md)). The plans add no other ids. A plan names its parts with a board id and a plain title. Shared decisions 1 to 13 are numbered in this file, are cited as "shared decision N", and keep their numbers.

---

## Worklist

Gate for every plan, on the exact commit that becomes the pull request head:

1. The local suite passes with no API key and no network: `uv run pytest`.
2. The review gate in [AGENTS.md](../../AGENTS.md).

- [ ] **F-23 pull request one: the native path (EP-09).** Owns `conv-map doctor`, `conv-map setup`, `docs/install-lines.json`, `CHANGELOG.md`, the README Quickstart, and `.github/workflows/install.yml`. Sets version 0.2.0. Can start now. Before it starts, check its `--repo` cases of `conv-map setup` against #48 and its Codex lines against #47. Both merged on 2026-11-10, after this plan was written. Plan: [F-23 plan](2026-11-10-001-feat-f-23-install-in-one-step-plan.md).
- [ ] **F-23 pull request two: the container and the release workflow (EP-09).** Owns the image, the wrapper `docker/conv-map-docker`, `.github/workflows/image.yml`, and `.github/workflows/release.yml`. Sets version 0.3.0. Needs F-23 pull request one, merged. Plan: [F-23 plan](2026-11-10-001-feat-f-23-install-in-one-step-plan.md).
- [ ] **F-26 Setup and usage skills (EP-09).** One pull request. Owns `plugins/conv-map/`, `.claude-plugin/marketplace.json`, the two skills, and the plugin lines in `docs/install-lines.json`. The plugin, the usage skill, and the eval suite can start now. The setup skill and the docs need F-23 pull request one, merged. Sets the next patch version. Before it starts, check the folder in which the plugin starts the server against #48, which merged on 2026-11-10, after this plan was written. Plan: [F-26 plan](2026-11-10-002-feat-f-26-setup-and-usage-skills-plan.md).
- [ ] **F-24 table, harness, and page (EP-09).** Owns the harness, the feature table, `docs/COMPARISON.md`, and the README section "How Map compares". Needs no other feature. Can start now. Its first commit amends the F-21 plan and [the Phase 1 index](INDEX-phase-1.md). The F-21 run (the Augment comparison) in Phase 1 uses this harness, so it waits for this line. The Phase 1 index owns the two F-21 work items. This index owns only the harness that the F-21 run uses. Plan: [F-24 plan](2026-11-10-003-feat-f-24-public-comparison-plan.md).
- [ ] **F-24 question set (EP-09).** Thirty public questions on their own branch. David approves the pull request and does not merge it. Needs David's choice of repo. No code. Plan: [F-24 plan](2026-11-10-003-feat-f-24-public-comparison-plan.md).
- [ ] **F-24 run and record (EP-09).** Needs the two F-24 lines above, F-18 (symbol lookup), the F-21 record, and David's decisions on terms, accounts, spend, and tokens. If the F-21 record never comes, the run waits for David's word to go ahead without it, with Augment shown as "not run" (a row in the plan). Plan: [F-24 plan](2026-11-10-003-feat-f-24-public-comparison-plan.md).
- [ ] **F-25 pull request one: the build pipeline and a plain page (EP-09).** Owns `site/`, `scripts/build_site.py`, `scripts/check_site.py`, and `.github/workflows/site.yml`. Needs F-23 pull request one and "F-24 table, harness, and page", both merged. Plan: [F-25 plan](2026-11-10-004-feat-f-25-project-site-plan.md).
- [ ] **F-25 pull request two: the design (EP-09).** Needs F-25 pull request one, merged, and David's choice of one of three directions. Plan: [F-25 plan](2026-11-10-004-feat-f-25-project-site-plan.md).
- [ ] **F-25 go-live (EP-09).** Only David starts it. Needs a public repo, a pushed tag, the example result, and real content or David's word for each empty region. See "Before the repo is public" below. Plan: [F-25 plan](2026-11-10-004-feat-f-25-project-site-plan.md).
- [ ] **F-27 A team embedding endpoint (EP-09).** No plan yet. Write the plan first, on the strongest model at high effort, because it changes what the index records. Needs F-23 pull request one, merged, because `conv-map setup` passes the settings to each client. If F-23 pull request two merges first, F-27 also passes its settings through the container wrapper. If F-27 merges first, F-23 pull request two passes them.

**The release track is done when** the exit line in docs/ROADMAP.md holds: on a clean machine, one install command and one setup command give an agent a working `status` call; the two skills install in one step; the comparison record and its harness are committed; the site builds from this repo; Map can call a team's embedding endpoint with a team token; and nothing is public without David's word for that target.

---

## Shared decisions

Written on 2026-11-10, when David asked for the release track. Every plan follows them. Decisions 10 to 13 came from the check of the four plans against each other. Some decisions have an open row under "Decisions for David", and they can change. The last column of that table names each one.

1. **Private until David says public.** The repo, the package registry, the container registry, and the site are four separate targets. Each plan splits its work into parts that work while the repo is private and parts that publish. A publish part names its target and waits for David's typed confirm for that target. No plan assumes public.
2. **One set of names.** The package is `converse-map`. The command, the MCP server, the container image, and the plugin are `conv-map`. The index folder is `.conv-map/`. The GitHub repo is `davidteren/converse-map` since 2026-11-10. The install lines take the repo URL from one file only, `docs/install-lines.json`. So a later rename is a one-file change for them, and a test moves the README. The header of docs/PRD.md also names the repo.
3. **The key stays in the environment.** `OPENROUTER_API_KEY` is never written to a file, an image, a client config, a skill, or a log. A command passes it by name only. The F-27 team token follows the same rule, and the F-27 settings (the endpoint URL, the model, and the name of the token variable) are environment variables too, never a config file. The one exception, accepted by David on 2026-12-02: Docker keeps the key, or the F-27 team token, in a container's own config while that container exists, and `docker inspect` shows it. The wrapper passes it by name and always uses `--rm`. Neither value goes in the image, the Dockerfile, or a Compose file.
4. **An agent starts a first index or a rebuild only on request.** An agent may start a first index or a rebuild through the `index` tool when the person asked for it in that session. A rebuild also needs the confirm word: `confirm` is the exact string `rebuild`. Each run sends the repo's code to OpenRouter and costs money, so the tool result reports the tokens and the cost. No installer, plugin entry point, container entry point, or skill starts one on its own initiative. A person can also run `conv-map index` in a terminal. The benchmark `build` command of F-24 (Public comparison) is not the `index` tool: it builds an index for each tool, so a person runs it in a terminal. A test or a CI job can index a fixture repo that sends nothing. David changed this rule on 2026-11-10 (decision 5 under "Decisions made on 2026-11-10").
5. **A number is measured or it is absent.** No estimate and no vendor claim (risk R1 in docs/PRD.md). Each published number names the tool version, the date, and the command that produced it. Public numbers come from a public repo. The F-21 record on Miela keeps its own plan, and its paths and code are not republished.
6. **No early claim about Augment.** No page, skill, or README line says that Map replaces Augment until the F-21 record meets the bar (hard rule 7 in AGENTS.md).
7. **One source for each fact.** The install line and the benchmark numbers each live in one file. The README, the site, and the skills read that file, or a test proves that their copy matches. The setup skill must hold a copy of the install line: an agent reads the skill before Map is installed, and an installed plugin does not hold `docs/install-lines.json`. A test compares that copy with the file, so the copy cannot drift without a red test. The README section "What leaves the machine" is the source for that fact. The skills, the site, and the row for Map in the feature table each keep a short copy and name the section or link to it. A pull request that changes the section changes each copy in the same commit.
8. **The rules of the repo still apply.** The hard rules in AGENTS.md hold. The default suite passes with no key and no network. A new dependency needs a reason in the pull request.
9. **No accounts, no hosted service, and no telemetry for a user of Map.** The release track adds none of them to the product. A publish target or a benchmark run can need an account of David's own, such as PyPI, a site host, or a vector store for one tool. Each such account is a decision for David in its plan.

10. **One version, and a tag for each.** `pyproject.toml` is the source. A pull request sets a new version only when it changes what a user installs: the package under `src/`, the image, the plugin, or a skill. A pull request that changes only docs, the harness, or the site sets none. F-23 sets 0.2.0 and then 0.3.0. F-26 sets the next patch version. A version change updates each file that a test names: `docs/install-lines.json`, `CHANGELOG.md`, and `uv.lock`. When they exist, it also updates the wrapper `docker/conv-map-docker`, `plugins/conv-map/.claude-plugin/plugin.json`, and the install line in the setup skill. David pushes the tag after the merge. The install lines name that tag, so they fail until he does.
11. **Four new workflows, one set of rules.** F-23 adds `install.yml`, `image.yml`, and `release.yml`. F-25 adds `site.yml`. `test.yml` does not change. Each new workflow runs only on changed paths, on a version tag, or by hand, because a private repo pays for Actions minutes. Each starts from `contents: read`. Each action that is not from GitHub is pinned to a full commit. A workflow gets a publish job in two cases only. The acceptance of its feature in docs/PRD.md asks for a workflow that deploys, which is true for the site (F-25). Or David confirmed that target, which is the rule for the package and the image (F-23). A test proves that the F-23 workflows hold no publish permission. A test proves that the deploy job of `site.yml` sits behind its gate.
12. **Each shared file has one owner for each part.**

| File | Who edits what |
|---|---|
| README.md | F-23: Quickstart (new, after the first paragraph), Install, Use from an agent, Commands and exit codes, Run in Docker (new, after Use from an agent), and Releases (new, after Docs). F-26: the plugin route, the plain-file route, and the permission rules inside Use from an agent, below the F-23 text, and one line each in the Name and Why paragraphs. F-24: First index, How Map compares (new, after What leaves the machine), and one Docs row. F-25: one Docs row. |
| AGENTS.md | F-26: one line in hard rule 1. F-24: one row in the doc table. F-25: one line under Tools. |
| pyproject.toml | F-23: the version, the `uv_build` bound, and the license file on David's yes. F-26: the version. F-24: the pytest `pythonpath`. |
| docs/install-lines.json and tests/test_install_lines.py | F-23 owns both. F-26 adds its keys under `lines` and extends the test in the same commit. F-25 only reads. |
| CHANGELOG.md | F-23 creates it. Each pull request that sets a version adds one section. |
| tests/conftest.py | F-24 widens the key guard. No other plan edits it. |
| .gitignore | F-26 and F-25 each add their own lines. |
| STATUS.md and this index | Each pull request updates its own lines. |

13. **Three sets of files are contracts between plans.** `docs/install-lines.json`: F-23 owns it, and F-25 and F-26 read it. The feature table, the benchmark record, and the three read functions in the harness file: F-24 owns them, and F-25 reads them. The two skill files under `plugins/conv-map/skills/`: F-26 owns them, and F-25 reads the `name` and the `description`. A pull request that changes a key, a path, or a schema number also changes each reader and its sample files. The site build stays green in that pull request.

## Before the repo is public

Making the repo public is David's act. It is the first of the four targets, and no plan does it. Each line must be true first, or David says that it can stay.

1. The repo name is decided: `davidteren/converse-map`, since 2026-11-10 (shared decision 2).
2. David decided what happens to private names. Before that day, a search of the tracked files lists every private name, and `PRIVATE_NAMES` in the harness file of F-24 holds each one. The three names in "Decisions for David" are the working list, not the full list. On 2026-11-10, 19 tracked files name Miela, among them README.md, AGENTS.md, docs/PRD.md, and one file under `src/converse_map/`. That count includes this index and the plans of F-23, F-24, and F-25. README.md, docs/PRD.md, this index, and the plans of F-24 and F-25 name Ablefy.
3. David decided what happens to git history. A commit that removes a file keeps it in history. This covers the Miela build figures in the README, which F-24 removes, and the F-21 data that its plan commits.
4. The README no longer says that the repo is private (F-23).
5. A release tag exists, and the install line works on a machine with no GitHub login (F-23, and step 3 of the F-25 go-live runbook).
6. If a benchmark record is committed, the terms of each tool were checked again, and each vendor had notice (F-24).
7. A lawyer confirmed the name, or David accepts the risk. A name check on 2026-11-10 found no trademark and no company named "Converse Insights". The official US and UK search sites blocked that check, so it used mirrors.
8. A scan of the history finds no key (hard rule 5 in AGENTS.md).

## When F-18 (symbol lookup) merges

F-18 is a Phase 1 feature. Five things in the release track change with it. The pull request that lands second makes the change.

- The usage skill gains the symbol row and the `symbol` tool. `tests/test_skills.py` fails until it does. That edit sets a new version (shared decision 10).
- The site shows the symbols lens as available with no edit, because it reads the command parser. David then removes `symbols` from `ships_empty`.
- The image smoke test gains one assertion: the symbol entry says that no language server is installed.
- `conv-map setup` treats an entry that holds `--lsp-command` as a different entry, and it exits 2. The F-18 README says so next to its `--lsp-command` steps.
- The run of F-24 (the public comparison) can start, when the F-21 record also exists.

## Decisions made on 2026-11-10

David answered these five on the day the plans were written.

1. **The repo name.** The repo is `davidteren/converse-map`. It was renamed the same day, and GitHub redirects the old name `code_grasp`. Local folders keep their old names.
2. **The review gate.** AGENTS.md names `/fit-review` as the second step. The old name, `/ie-review`, is not an installed skill.
3. **One harness.** The F-21 run (the Augment comparison, Phase 1) uses the harness of F-24 (the public comparison). So the F-21 run waits for "F-24 table, harness, and page".
4. **The folder name.** The benchmark harness lives in `benchmark/`. The existing `evals/` folder does not change.
5. **The index tool may start a first index or a rebuild.** David accepted the design of pull request #48. The MCP `index` tool builds a first index, resumes a stopped build, and runs a rebuild when `rebuild` is true and `confirm` is the exact string `rebuild`. An agent calls it only when the person asked for that run in the session. The old rule said that only a person in a terminal starts one. Shared decision 4 now holds the new rule.

## Open pull requests to read first

These pull requests were open on 2026-11-10. The plans were written against `main` and did not read them. Read each one before the plan it can touch starts. The notes come from the titles only. Remove a row when its pull request merges or closes. Remove this section when the table is empty.

| Pull request | Title | Can touch |
|---|---|---|
| #50 (draft) | Add opt-in local corpus mapping and bounded research context | F-24 (the feature table) and F-26 (the usage skill) |

## Decisions for David

Each plan lists its own open decisions under the heading "Decisions for David". This table holds the ones that touch more than one plan. For those, this table holds the recommendation, and a plan row on the same question points here. Each plan goes on with the recommendation as a working answer, unless the last column says that work waits.

| Decision | Recommendation | Blocks, and touches |
|---|---|---|
| In which order do the four targets go public? | The repo first, then the site. The package and a public image are separate follow-ups, at any time after the repo. Never the site before the repo. | Blocks "F-25 go-live". Touches F-23, F-24, F-25. |
| What happens to private names and to git history before the repo is public? | Decide it when the public date is planned, with the list in "Before the repo is public". | Blocks the day the repo goes public. Touches F-23, F-24, F-25, the F-21 plan. |
| Is a publish job or a deploy job built before its target is confirmed? | Keep both answers. F-25 builds its gated deploy job in its first pull request. F-23 builds no publish job until a target is confirmed. | Blocks nothing. Touches F-23, F-25, shared decision 11. |
| Can the four new workflows use Actions minutes while the repo is private? | Yes, for Linux jobs only, on changed paths, on a version tag, or by hand. Add macOS jobs when the repo is public. | Blocks nothing. Touches F-23, F-25, shared decision 11. |
| Is the GitHub account on Free or Pro? | Confirm it once, before pull request one of F-25 opens. It decides if Pages works while the repo is private. | Blocks "F-25 pull request one". Touches F-23, F-25. |
| How does a second user get access while the repo is private? | Add a collaborator only when `main` is protected, and only a person trusted with push access. Until then, hand over a built wheel. | Blocks nothing. Touches F-23, F-26, F-25. |
| Which pull requests set a version, and who pushes each tag? | The rule in shared decision 10. David pushes each tag right after that merge. | Blocks each tag. Touches F-23, F-26, F-25, shared decision 10. |
| What are the two skill names? | `conv-map-setup` and `conv-map-usage`. They are working names until David decides. A rename changes two paths. | Blocks nothing. Touches F-26, F-25. |
| Does F-26 land as one pull request, or do the plugin and the usage skill land first? | One pull request. Split it only if David asks for the usage skill sooner. | Blocks nothing. Touches F-26, F-23. |
| Which route does the README lead with for Claude Code? | The Quickstart of F-23 first, with `conv-map setup --client claude` as step two. The plugin comes below it, as the way to add the skills. | Blocks the docs unit of F-26. Touches F-26, F-23. |
| Is it accepted that Docker keeps the key in the config of a container while the container exists? | Decided on 2026-12-02: yes, with three rules: the wrapper always uses `--rm`; the key goes in by name only (`-e OPENROUTER_API_KEY`), never in the image, the Dockerfile, or a Compose file; and the README says that `docker inspect` shows the key while the container exists, and that the native install suits a shared or server machine better. The clause is in shared decision 3 and in the acceptance of F-23 in docs/PRD.md. | Blocks nothing. Touches F-23, F-26, shared decision 3. |
| Can a public page show a quoted fact, such as a list price, and a token count that the vendor calls an estimate? | Yes to both. A quoted fact shows its source and its check date. A token count shows the endpoint, the model, and the word "estimate". Then change shared decision 5. | Blocks token counts and list prices on the page of F-24, and two quoted Codex limits in the README of F-23. Touches F-24, F-25, F-23, shared decision 5. |
| Can the results for Augment be run and published? Its terms can forbid it. | Ask Augment in writing, or ask a lawyer, before the first public run. The same question bears on F-21. | Blocks Augment in "F-24 run and record". Touches F-24, the F-21 plan. |
| Which regions of the site can ship empty? | `benchmark` and `symbols`. Name `skills` only if F-26 is not merged at go-live. | Blocks "F-25 go-live". Touches F-25, F-24, F-26, F-18. |
| Which endpoint format does F-27 support first? | Decided on 2026-12-02: the OpenAI embeddings format, which OpenRouter uses and which gateways such as LiteLLM offer. Add other formats only when a team needs one. The clause is in the acceptance of F-27 in docs/PRD.md. | Blocks nothing. Touches F-27, F-23. |
| Where do the F-27 settings live? | Decided on 2026-12-02: in environment variables only, like the key, so the client configs and the container pass them by name. No config file. The clause is in shared decision 3 and in the acceptance of F-27 in docs/PRD.md. | Blocks nothing. Touches F-27, F-23, F-26, shared decision 3. |
| Which names are on the one list of private names? | "Miela", "miela_app", and "Ablefy", in `PRIVATE_NAMES` in the harness file of F-24. | Blocks nothing. Touches F-24, F-25. |
