---
title: F-26 Setup and usage skills - Plan
type: feat
date: 2026-11-10
origin: docs/PRD.md
artifact_contract: ce-unified-plan/v1
artifact_readiness: implementation-ready
product_contract_source: legacy-requirements
execution: code
---

# F-26 Setup and usage skills - Plan

## Goal Capsule

- **Objective.** A developer asks an agent to set up Map. The agent does the steps and proves the connection with `status`. Later, the agent picks the right lens for a question. It also takes the right next step when the index is missing, needs a rebuild, is incomplete, or is behind the working tree. This is F-26 (setup and usage skills) in EP-09 (release and adoption).
- **Means.** Two skills in the open Agent Skills format. A Claude Code plugin named `conv-map` ships them and declares the MCP server. Other agents read the same two folders as plain files.
- **Authority.** AGENTS.md first. Then docs/PRD.md and docs/EPICS.md. Then the shared decisions in docs/plans/INDEX-release.md. Then this plan. When two disagree, the higher one wins, and the lower one changes in the same commit.
- **Execution profile.** One branch and one pull request into `main`. The plugin, the usage skill, and the eval suite use only commands that exist today, so that work can start now. The setup skill and the docs unit start after pull request one of F-23 (install in one step) merges. That pull request holds the native path, at version 0.2.0. The pull request for this plan opens after the docs unit is done. It sets its own patch version, and David pushes that tag after the merge.
- **Stop and ask David when:**
  - the merged F-23 (install in one step) commands differ from the contract in "What the setup skill needs from F-23";
  - a Claude Code fact under Sources no longer holds;
  - the plugin's server does not start in the folder of the session (see "Decisions for David");
  - a step would write a file into a target repo, or into David's own client config;
  - a step would make anything public;
  - a test in the default suite would need a real key, the network, or a model call;
  - a check outside the default suite would start a model call that David has not agreed to.
- **Tail.** The review gate in AGENTS.md runs on the pull request head. David merges.

---

## Product Contract

### Summary

Add the folder `plugins/conv-map/`. It is a Claude Code plugin with two skills and one MCP server entry. The setup skill installs Map with the install line, `conv-map doctor`, and `conv-map setup`. All three belong to F-23 (install in one step). The skill guides the person through the first index and proves the connection with `status`. The usage skill tells an agent which lens answers which question. It also says how to read a hit and what to do in each index state. A marketplace file at the repo root makes the plugin installable with one command. The plugin lines go into `docs/install-lines.json`, the file of F-23 that holds every install line. Tests keep the skill text in step with the command and the server. An eval suite with recorded tool outputs checks how an agent behaves with the skills.

### Problem Frame

Map works, but a person learns it from a long README. An agent learns it from tool descriptions alone. This is the "Why" of EP-09 (release and adoption). The README section "Use from an agent" has five numbered steps before the first answer. An agent that meets a missing index, a rebuild, or a restart error has no guide for the next step. David asked for skills "to use this and set it up".

Two rules make this more than two text files. A first index and a rebuild each send the repo's code to OpenRouter and cost money. So the agent states the cost first, and it starts one only when the person asks for it in that session. Map does not replace Augment until the F-21 (the Augment comparison) record meets the bar. So the usage skill cannot rank Map first.

### Requirements

**The setup skill**

- **Sets Map up and proves it (acceptance of F-26, setup and usage skills: "One skill sets Map up and proves the connection with `status`").** The skill takes an agent through five steps: install the command, check the machine, register the MCP server, guide the first index, and call `status`.
- **Safe to run again.** Each run starts at the tool list. When the Map tools are there, the skill goes straight to `status`. So a person can restart the client in the middle and then ask the agent to continue.
- **Uses the commands of F-23 (install in one step).** The skill uses the install line from `docs/install-lines.json`, `conv-map doctor`, and `conv-map setup`. All three belong to F-23. The skill adds no install logic of its own.
- **The first index starts only on the person's yes (shared decision 4 in docs/plans/INDEX-release.md).** The skill first states the cost: a first index sends the repo's code to OpenRouter, it costs money, and the result reports the tokens and the cost. Then it asks the person. The agent calls the `index` tool only after the person says yes in that session. The person can also run `conv-map index` in a terminal. The agent never starts an index through a shell command.
- **The proof is a `status` call.** The skill ends when the `status` tool names the repo of the session. The agent then reads out the state, the model, and each lens entry. A tool list without the Map tools is a failure with a next step, not a success. A `status` answer that names another repo is also a failure with a next step.

**The usage skill**

- **Lens choice (acceptance of F-26, setup and usage skills: "tells the agent which lens answers which question").** Meaning search answers "where is this handled". Exact search answers a known string. Symbol lookup answers "where is this defined" when F-18 (symbol lookup) is built.
- **Reading a hit.** The skill explains the path, the line range, the snippet, the `truncated` flag, and each lens status.
- **Limits.** The skill says what Map cannot see: Rails callbacks and `send` (risk R2 in docs/PRD.md), and the facts that only RubyMine has (risk R6 in docs/PRD.md).
- **One next step for each state (acceptance of F-26, setup and usage skills: "what to do when the index is missing or needs a rebuild").** The index states are: missing, needs a rebuild, incomplete, indexing, and ready but behind the working tree. Five more cases come from the tools: key missing, restart after an upgrade, a server outside a repo, a server for another repo, and no ripgrep. The last case is a tool or a command that the installed Map does not have.
- **Starts a first index or a rebuild only on request (shared decision 4).** The skill reports the reason and states the cost. The agent calls the `index` tool for a first index or a rebuild only when the person asks for it in that session. A rebuild also needs `confirm` set to the exact string `rebuild`. The person can also run the command in a terminal. The agent never starts either one through a shell.
- **No rank against Augment (shared decision 6; AGENTS.md hard rule 7).** The skill does not tell an agent to ask Map before another context tool.

**Packaging**

- **One step in Claude Code (acceptance of F-26, setup and usage skills: "They install in one step in Claude Code").** One command adds the marketplace and installs the plugin.
- **The plugin registers the server (the line of F-26, setup and usage skills, in docs/plans/INDEX-release.md).** The plugin declares `conv-map serve`, so a person does not register it by hand in Claude Code.
- **Plain files for other agents (acceptance of F-26, setup and usage skills: "other agents can read them as plain files").** Each skill is a folder that Codex, Cursor, and Grok read with no change.
- **One source text for each skill (shared decision 7).** No second copy of a skill is committed.
- **One source for each install line (shared decision 7).** The plugin lines and the lines of the plain-file route live in `docs/install-lines.json`. The README shows only lines from that file. The setup skill holds a copy of one install line, and a test proves that the copy matches.
- **Private until David says public (shared decision 1).** Every step works while the repo is private. No step lists the plugin in a public place.
- **One set of names (shared decision 2).** The plugin and the server are `conv-map`. The repo URL stays in `docs/install-lines.json`, the file of F-23 (install in one step).

**Safety**

- **The key stays in the environment (shared decision 3; AGENTS.md hard rule 5).** No skill, manifest, or eval file holds the key, asks for its value, or prints it. No skill tells an agent to write the key, or an export line for it, into a file.
- **The skills say what leaves the machine (shared decision 7).** They repeat the facts in the README section "What leaves the machine" in short form. That section is the source, and each skill names it by its title. A skill holds no URL to it, because the repo URL stays in `docs/install-lines.json` (shared decision 2). A pull request that changes the section changes the short copy in each skill in the same commit.
- **No write into a target repo (AGENTS.md hard rule 4).** The plugin install uses user scope. The registration uses user scope, or local scope in `~/.claude.json` when it binds one repo. Neither writes into the repo. The skills never write a client config file into the repo.

**Boundary**

- **Map's own skills (PRD non-goal "Not the lifecycle"; ROADMAP "Editing the skills of a lifecycle").** The two skills teach an agent to use Map. They do not edit or replace a skill of Compound Engineering, spec-driven development, or another lifecycle.

**Proof**

- **Text in step with the product.** A test fails when a skill names a command, a flag, a tool, or a state that the product does not have.
- **Evals.** Task cases run against recorded tool outputs, with no OpenRouter key and no Map network call. A stated pass rule decides whether the pull request can open.
- **No key, no network (AGENTS.md "Tests"; shared decision 8).** The default suite passes with neither, and it makes no model call.

### Scope Boundaries

- **Out of scope.** Editing lifecycle skills. David's personal global `~/.claude` config. A hosted marketplace. Accounts and telemetry (shared decision 9).
- **Considered and not built: a command that installs the skill folders.** A shallow clone and two links are enough for the acceptance line of F-26 (setup and usage skills). The README gives those lines. A report from a user who cannot run them would change this.
- **Considered and not built: a Codex plugin and a Cursor plugin.** Both tools read the plain folders. Each plugin would be a second package to keep in step. A user request would change this.
- **Considered and not built: a plugin hook that blocks `conv-map index`.** The `index` tool starts a first index only on a call, and a rebuild also needs the confirm word. The skill text says to make that call only after the person says yes. The shell route has no guard in the product. It rests on the skill text, on the text guard in the tests, and on the client's permission prompt. Two eval cases with a shell show what an agent does on that route. A failed shell case, a user report, or the manual client check would change this.
- **Considered and not built: a copy of the skill text in AGENTS.md or in a rules file.** Each of the four agents reads SKILL.md folders. A copy would be a second source text.
- **Considered and not built: the lens guide in the server's own `instructions` text.** That text reaches each client with no install, but it costs context in every session, and docs/PRD.md asks for skills. A client that loads no skill would change this.
- **Considered and not built: a marketplace that follows `main`.** See the version decision under "Key Technical Decisions".
- **Considered and not built: a README in the plugin folder.** `claude plugin validate` prints an Advice block when a plugin README holds no install line. The block does not change the result, also with `--strict`. A plugin README would hold one more copy of the install line, and one more file to change with each version. So the plugin has no README, and the validation record names the Advice block as expected. A listing in a public plugin directory would change this.

#### Deferred to Follow-Up Work

- **The wording change after the F-21 (the Augment comparison) record meets the bar.** It is one sentence in the usage skill and one test. David says when. See "Key Technical Decisions".
- **Symbol lookup in the usage skill.** The pull request that lands second makes the change, as the section "When F-18 (symbol lookup) merges" in docs/plans/INDEX-release.md says. If this pull request merges first, the F-18 (symbol lookup) pull request adds the symbol row and the `symbol` tool to the usage skill. That edit sets a new version (shared decision 10). If F-18 merges first, this pull request holds the row, the tool name, and a recorded answer for the tool. The test in this plan fails until the usage skill names the tool.
- **The container lines in the setup skill.** Pull request two of F-23 (install in one step) adds the image and a wrapper named `conv-map`, at version 0.3.0. One small pull request then adds the Docker lines from `docs/install-lines.json` to the setup skill. Until then the skill names the native route only, and it points at no container section. The `doctor`, `setup`, and `status` steps need no change, because the wrapper has the same command name. Pull request two of F-23 waits for David's answer on the key in Docker, so this follow-up waits for that answer too.
- **The trigger cases and the skill-creator description loop.** The trigger set is 8 should-trigger prompts and 8 near-miss prompts for each skill. The loop tunes a description with repeated model runs. Neither is in this pull request, because docs/PRD.md asks for no eval suite and each case costs a model call. A task case or a user report that shows a skill that did not load would start this work.

### Sources

Repo sources:

- docs/PRD.md: F-26 (setup and usage skills), F-23 (install in one step), F-18 (symbol lookup), F-21 (the Augment comparison), section 2 (the non-goal "Not the lifecycle"), section 3, section 6, and two risks in section 7: R2 (Rails callbacks and `send`) and R6 (a language server is thinner than RubyMine).
- docs/EPICS.md: EP-09 (release and adoption). docs/ROADMAP.md: the release track, and "Not in these phases".
- docs/plans/INDEX-release.md: the worklist, shared decisions 1 to 13, and the section "When F-18 (symbol lookup) merges".
- AGENTS.md: hard rules 1, 4, 5, 7, and 11, and "Tests".
- README.md: "Use from an agent", "Commands and exit codes", and "What leaves the machine".
- `src/converse_map/cli.py` (the parser), `src/converse_map/server.py` (the four tools and the restart message), and the message constants in `src/converse_map/index.py`, `src/converse_map/embed.py`, and `src/converse_map/exact.py`.
- docs/plans/2026-09-28-006-feat-f-21-augment-comparison-plan.md: the record is `docs/AUGMENT-COMPARISON.md`, and it opens with "pass" or "fail".
- docs/plans/2026-11-10-001-feat-f-23-install-in-one-step-plan.md, read on 2026-11-10: `conv-map doctor`, `conv-map setup`, their exit codes, `docs/install-lines.json`, `tests/test_install_lines.py`, and the two pull requests. These are plan text. No code of F-23 (install in one step) exists yet.
- docs/plans/2026-11-10-004-feat-f-25-project-site-plan.md, read on 2026-11-10: the site reads the `name` and the `description` of each SKILL.md at the two skill paths of this plan.
- docs/plans/2026-09-28-003-feat-ep-05-mcp-server-plan.md: its open question on `CLAUDE_PROJECT_DIR`, which this plan can reopen.

External sources, each checked on 2026-11-10:

- **Plugin manifest.** The manifest is `.claude-plugin/plugin.json`. Only `name` is required. A set `version` keeps users on that version until it changes. Skills sit in `skills/<name>/SKILL.md`, and MCP servers in `.mcp.json` at the plugin root. A `CLAUDE.md` at the plugin root is not loaded. `claude plugin validate` checks a plugin or a marketplace, and `--strict` turns warnings into failures. https://code.claude.com/docs/en/plugins/manifest-reference.md
- **Validation advice.** `claude plugin validate` prints an Advice block when a plugin's README holds no line that installs the plugin from a marketplace. Advice is not an error and not a warning. It does not change the verdict or the exit code, with or without `--strict`. It needs Claude Code 2.1.295 or later. https://code.claude.com/docs/en/plugins/cli-reference.md
- **Plugin components.** A plugin skill runs as `/<plugin>:<folder>`. A plugin server appears as `plugin:<plugin>:<server>`. Its tools are named `mcp__plugin_<plugin>_<server>__<tool>`. https://code.claude.com/docs/en/plugins/components.md
- **Plugin MCP servers and duplicates.** Claude Code starts a plugin's servers when the plugin is enabled. Plugin configs substitute `${CLAUDE_PROJECT_DIR}`. When the same server is defined twice, Claude Code connects once, and user scope ranks above a plugin. It matches a plugin server by endpoint, "the same URL or command". A person can switch a plugin's server off in `/mcp` and keep the plugin. https://code.claude.com/docs/en/mcp.md
- **A plugin server that fails to start.** A stdio server whose first connection fails is marked as failed. Reconnect in `/mcp` retries it at once. A new session does not retry a failed plugin stdio server for 15 minutes after the failure. So a restart alone does not help inside that time. https://code.claude.com/docs/en/mcp.md and https://code.claude.com/docs/en/errors.md
- **Tool search.** Tool search is on by default in Claude Code. MCP tools are deferred, and only the tool names load when a session starts. The agent loads a tool with a search. When a server failed to connect, a search that finds no tool names that server and its error. https://code.claude.com/docs/en/mcp.md
- **The folder and the environment of a plugin server.** Claude Code gives a plugin's stdio server the variable `CLAUDE_PROJECT_DIR`, set to the project root. For a plugin's `headersHelper` command, the working folder is the plugin's root. The docs name no working folder for a stdio server. https://code.claude.com/docs/en/plugins/manifest-reference.md and https://code.claude.com/docs/en/mcp.md
- **Marketplace file.** `.claude-plugin/marketplace.json` needs `name`, `owner`, and `plugins`. An entry needs `name` and `source`. A relative `source` starts at the folder that holds `.claude-plugin/`. The entry name and the manifest name should match. https://code.claude.com/docs/en/plugins/create-marketplace.md
- **Private repos and updates.** Claude Code clones a marketplace with the git credentials already on the machine and never prompts. An SSH key or `gh auth login` plus `gh auth setup-git` works. The SSH key must work with no passphrase prompt, and the host must be in `known_hosts`. `GITHUB_TOKEN` alone does not work. For `owner/repo`, the shell install can fall back from SSH to HTTPS. An install from `/plugin` in a session and a plugin update do not fall back. A person with no GitHub SSH key sets `CLAUDE_CODE_PLUGIN_PREFER_HTTPS=1` for those. Users get a new copy only when the computed version changes. Do not set `version` in both the manifest and the entry. Auto-update is off by default for a marketplace that is not Anthropic's. https://code.claude.com/docs/en/plugins/host-marketplace.md
- **Version rules and the cache.** The version comes from the manifest, then the entry, then the commit SHA. The version decides when a user with a copy gets a new copy. It does not decide what a first install copies. Claude Code copies a marketplace plugin into its cache. A plugin from a marketplace added by local path loads in place, and so does a `--plugin-dir` plugin. `--plugin-dir` loads a plugin for one session. https://code.claude.com/docs/en/plugins/loading.md
- **Install commands.** `claude plugin install <plugin> --marketplace <source>` adds the marketplace and installs in one command (Claude Code 2.1.292 or later; in a session, 2.1.275 or later). The source is `owner/repo`, a git URL, or a local path. `#ref` after a GitHub or git source pins a branch or a tag. The shell install uses user scope by default. Project scope writes `.claude/settings.json` in the repo. https://code.claude.com/docs/en/plugins/install.md
- **A marketplace name that is taken.** When a marketplace of the same name is already added from another source, the install keeps the old one and installs nothing. The message names the remove command. https://code.claude.com/docs/en/plugins/troubleshooting.md
- **Skill frontmatter in Claude Code.** Claude Code skills follow the Agent Skills standard and add fields of their own. The listing cuts `description` at 1,536 characters. https://code.claude.com/docs/en/skills.md
- **Agent Skills format.** `name` is at most 64 characters, lowercase letters, digits, and hyphens, and it must match the folder name. `description` is at most 1,024 characters. Keep SKILL.md under 500 lines and move detail to `references/`. https://agentskills.io/specification
- **Plugin evals.** `claude plugin eval` runs cases from `evals/` in the plugin, or from the folder that `--eval-dir` names. A case is a `prompt.md` plus graders. Every run is a real model call on the person's account. `--no-publish` keeps the report local, and `--max-cost-usd` sets a ceiling. It needs Claude Code 2.1.269 or later. https://code.claude.com/docs/en/plugin-evals.md. The same page gives these facts:
  - Files under `evals/mocks/<server>/<tool>.md` answer MCP tool calls, and a run never starts the plugin's real servers unless asked. A tool with no answer file is not offered to the model. A case's own `mocks/` folder replaces the suite answers file by file. `error: true` returns the body as a tool error.
  - Each case runs three times by default, and `--runs` changes that. With a plugin as the target, each case also runs with no plugin. `--ablation none` runs one arm only.
  - `tool_used` with `min: 0` and `max: 0` asserts that a tool was never called, and `input_match` narrows it to matching inputs. A `regex` grader with `match: not_contains` asserts that a text is absent.
  - `Bash`, `Write`, and `Edit` are removed from a run unless the operator grants them with `--allow-tools`. A grant applies to every case in the run. A granted `Bash` runs in the OS sandbox: it writes only in the run's empty work folder, and it cannot read the home folder.
  - A run writes `aggregate-result.json` and `report.html` under `results/` in the eval folder. A case passes when its score meets `--threshold`, which is 1.0 by default.
- **Permission rules.** A deny rule such as `Bash(curl *)` stops that command text for the agent, and deny ranks above allow. A `*` at the end, with a space before it, also matches the bare command. A deny rule is not a security boundary around the program. https://code.claude.com/docs/en/permissions.md
- **Codex.** Codex reads skills from `.agents/skills` (the current folder up to the repo root), `$HOME/.agents/skills`, and `/etc/codex/skills`. It reads AGENTS.md from the Codex home and from the project root down to the current folder. https://learn.chatgpt.com/docs/build-skills and https://learn.chatgpt.com/docs/agent-configuration/agents-md
- **Cursor.** Cursor reads skills from `.agents/skills/`, `.cursor/skills/`, `~/.agents/skills/`, and `~/.cursor/skills/`, and from the `.claude/skills/` and `.codex/skills/` folders for compatibility. Project rules are `.mdc` files in `.cursor/rules`, and Cursor reads AGENTS.md. https://cursor.com/docs/skills and https://cursor.com/docs/rules
- **Grok Build.** Grok reads skills from `./.grok/skills/`, `~/.grok/skills/`, `~/.agents/skills/`, and the `skills/` folder of an enabled plugin. It reads Claude Code marketplaces, plugins, skills, MCP entries, and instruction files with no extra setup. https://docs.x.ai/build/features/skills-plugins-marketplaces
- **Grok Build on this machine.** `grok inspect --json` in Grok 1.0.70 lists the Claude Code plugins under `~/.claude/plugins/`, with their skills and MCP servers.
- **The skill-creator skill.** Read from the local copy of the `skill-creator` plugin in `anthropics/claude-plugins-official`. The repo page itself was not fetched: https://github.com/anthropics/claude-plugins-official. Its conventions are:
  - a description that says what the skill does and when to use it, and that pushes a little against under-triggering;
  - a SKILL.md body under 500 lines, with reference files that load on need;
  - imperative text that explains the why;
  - realistic test prompts, each run with the skill and with no skill;
  - trigger sets of 8 to 10 should-trigger queries and 8 to 10 near-miss should-not-trigger queries.
- **Local versions.** Claude Code 2.1.309, Codex CLI 0.157.1, Grok 1.0.70. `claude plugin validate --help` exists in this Claude Code. `claude plugin eval --help` lists `--runs`, `--ablation`, `--case`, `--tag`, `--allow-tools`, `--eval-dir`, `--threshold`, `--no-publish`, and `--max-cost-usd`. `claude plugin install --help` lists `--marketplace` with a source of `owner/repo`, a git URL, or a path.

Not verified:

- The folder in which Claude Code starts a plugin's stdio server. The docs do not say. The check in the plugin unit answers it.
- Whether the duplicate match compares the arguments as well as the command.
- Whether Grok starts the MCP server of a Claude Code plugin, or only lists it.
- Whether Cursor reads skills from a Claude Code plugin folder. The plan assumes that it does not.
- A full `claude plugin eval` run. It costs model calls, so this plan did not run one.
- Whether the eval sandbox on this Mac runs a granted `Bash`.
- Whether `claude plugin install` works with a scratch config folder that has no login.
- An install with `--marketplace` and `#ref`, by a run. The docs give the form.
- What Claude Code does when the install line runs again with a new tag for a marketplace that is already added.
- Whether a server that `conv-map setup` registers in a running session loads with no restart. The plan assumes that it does not.
- Whether `grok plugin validate` accepts a Claude Code plugin folder.
- The behavior of `conv-map doctor` and `conv-map setup`. They exist only in the F-23 (install in one step) plan today.
- The Cursor skills page came back as a summary, not as the full text.

---

## Planning Contract

### Key Technical Decisions

- **The plugin is the folder `plugins/conv-map/`, and the marketplace file is at the repo root.** A relative `source` needs the marketplace root to be the folder that holds `.claude-plugin/`. Claude Code copies the plugin folder into its cache, so a sub-folder keeps `src/` and `tests/` out of that copy. The top-level `evals/` folder is already the harness comparison, so the plugin cannot be the repo root.
- **Each skill uses only the open-standard frontmatter: `name` and `description`.** Codex, Cursor, and Grok read the same file. A field that is specific to Claude Code would make a second variant of the text.
- **No new dependency for the tests.** The standard library has no YAML reader, and the project has none. `tests/test_skills.py` reads frontmatter with a small helper of its own. The helper accepts flat `key: value` lines and inline lists such as `[Read, Skill]`, and it fails on any other shape. So each skill `description` is one line. It starts with a letter, and it holds no colon followed by a space and no ` #`. Each agent's YAML reader then sees the same text.
- **A skill folder carries the product name: `conv-map-setup` and `conv-map-usage`.** The Agent Skills format makes `name` equal the folder name. A folder named `setup` in `~/.agents/skills/` would be ambiguous. The names are working names, and David decides them. F-25 (the project site) reads both paths. The setup skill and the command `conv-map setup` of F-23 (install in one step) share a word for two jobs. The command registers the server with one client. The skill does the whole first run. See "Decisions for David".
- **The plugin declares the server as `conv-map serve`, with no `--repo` and no `env` block.** `conv-map setup --client claude` of F-23 (install in one step) registers the same command and the same argument at user scope. So Claude Code treats that entry and the plugin entry as one server. With no `--repo`, the server still starts outside a repo, and each tool names the folder. This design needs one fact: Claude Code starts the server in the folder of the session. The check in the plugin unit proves or disproves that fact.
- **If that check fails, the work stops and David chooses a fallback.** Each fallback changes a rule that another plan owns.
  - Fallback one is the argument `--repo ${CLAUDE_PROJECT_DIR}` in the plugin entry. It has two costs. `serve --repo` exits 2 outside a git repo, so the server fails to start there, and Claude Code then skips it for 15 minutes. The entry also differs from the user-scope entry, so one client can show two Map servers.
  - Fallback two is a change to `serve`: with no `--repo`, it reads `CLAUDE_PROJECT_DIR` before it uses the current folder. Claude Code sets that variable for a plugin's stdio server. This keeps one server line, and the server still starts outside a repo. Its cost is a change to the `serve` rule of EP-05 (the agent connection). The EP-05 plan deferred this same question.
- **The tool list comes first in the setup flow.** When the Map tools are in the tool list, the command and the registration exist. The skill then calls `status` at once. The install, check, and register steps run only when the tools are missing. So a person with a working install does not wait, and a second run of the skill is short.
- **The skill does not register next to the plugin.** In Claude Code with the plugin enabled, the plugin supplies the server. When the Map tools are missing there, the server failed to start, most often because the command was not installed yet. The skill installs the command. Then it tells the person to select Reconnect for the server in `/mcp`. It does not say "restart", because a new session does not retry a failed plugin server for 15 minutes.
- **A skill names a tool by its short name.** The full name differs by route: `mcp__conv-map__status` after a manual registration, and `mcp__plugin_conv-map_conv-map__status` from the plugin. A skill always writes "the `status` tool".
- **The plugin version equals the package version, and the install line pins the release tag.** The manifest holds the version, and a test compares it with the installed `converse-map` version. The marketplace entry sets no version. The plugin install line names the marketplace as `davidteren/converse-map#vX.Y.Z`, with the tag of that version. The install line of F-23 (install in one step) pins the same tag for the command. So a new user gets the skill text and the command of one release. An upgrade is the install line with the new tag, as for the command.
- **The alternative is a marketplace that follows `main`, and it is not built.** A first install copies the head of `main`, whatever the version string says. Two users on one version can then hold different skill text, and a skill can name a command that the pinned release lacks. Evidence that changes this choice: David's check after the merge shows that an upgrade by tag is clumsy.
- **This pull request sets its own version (shared decision 10).** F-23 (install in one step) gives each of its pull requests its own version, and the plugin line needs a tag that holds the plugin. The version is the next patch version after the one on `main`: 0.2.1 after pull request one of F-23, or 0.3.1 after pull request two. A patch number cannot collide with the 0.3.0 that F-23 plans for the container. David pushes the tag after the merge. Until then the plugin line in the README fails, as the F-23 install line does before its tag.
- **The repo URL stays in `docs/install-lines.json`.** That file and its test, `tests/test_install_lines.py`, belong to F-23 (install in one step). This pull request adds lines to the file: the plugin install line, the two-command form, the plugin upgrade and uninstall lines, and the lines of the plain-file route. The README shows only lines from the file, under the F-23 test. The marketplace entry uses a relative path. The manifest has no `repository` and no `homepage`. A repo rename changes that one file (shared decision 2). The tests then fail until the README lines and the install line in the setup skill follow.
- **One eval runner: `claude plugin eval`, with mocked tools.** Only this runner can answer MCP calls from files, so a run needs no index, no OpenRouter key, and no real server. The skill-creator runner starts a full session with the real server. The cases still follow the skill-creator conventions for content.
- **Every eval run has one arm.** Each command passes `--ablation none`. The plugin holds the server entry, so a run with no plugin has no Map tools. Its score would have no meaning, and it would double the cost.
- **The shell cases run apart from the other cases.** A grant of `Bash` applies to every case in a run. So the cases with a shell carry the tag `shell` and run in their own command. Every other case carries the tag `core` and runs with no shell.
- **Two test layers.** The default suite checks text, shape, and drift, with no model. The model-run evals are a hand step with a cost ceiling and a pass rule. A model call needs the network, so it cannot be in `uv run pytest`.
- **The skills quote the product's own messages for the cases that have no state.** These are the restart error, the missing-key reason, the outside-a-repo error, and the no-ripgrep error. A test reads each message from the product and checks that the reference file contains it.
- **At most one reference file per skill.** The body holds what every use needs. The usage skill moves the full state and limit detail to `references/states-and-limits.md`.
- **The usage skill also gives the command form of each lens.** An agent with a shell and no MCP connection runs `conv-map search QUESTION --json` or `conv-map exact TEXT --json`. The same test parses those lines.
- **A neutral sentence about other context tools, and a guard.** The usage skill says: follow the project's instructions on which tool to ask first. A test fails when a file under `plugins/conv-map/` or `.claude-plugin/` contains the word "Augment". That scope includes the eval prompts and the recorded answers. The word guard is a tripwire. It does not catch a sentence such as "ask Map first", so a reviewer checks the rank rule itself. The change waits for two things: the F-21 (the Augment comparison) record meets the bar, and David says so. Then one small pull request changes that sentence and that test together.
- **The guard tests skip the eval results.** An eval run writes a report with the model's replies under `results/` in each eval folder. A reply can hold the key name next to an export. `.gitignore` lists those folders, and each guard test skips them. So a model run on David's machine cannot break the default suite.
- **The skills never handle the key value.** The setup skill learns "set" or "not set" from `conv-map doctor` or from the `vector` lens entry. It tells the person to export the key in the shell that starts the agent. It never asks for the value, echoes a variable, or passes the key with a client flag.
- **The agent never stores the key.** Each skill has one rule for this. The agent never writes the key, or an export line for it, into a file. It never runs the export itself. The rule names shell profiles, `.env` files, and client settings (shared decision 3).
- **The `index` tool is for a refresh that the person asks for.** A refresh sends changed files to OpenRouter and costs money. The usage skill tells the agent not to call it on its own.

### High-Level Technical Design

How the one source text reaches each agent:

```mermaid
flowchart TB
  Skills[plugins/conv-map/skills: one SKILL.md per skill] --> Plugin[The conv-map plugin: skills and the server entry]
  Market[.claude-plugin/marketplace.json at the repo root] --> Plugin
  Plugin --> Claude[Claude Code: one install command]
  Plugin --> Grok[Grok Build: reads Claude Code plugins]
  Skills --> Plain[A clone at the release tag, linked into ~/.agents/skills]
  Plain --> Codex[Codex]
  Plain --> Cursor[Cursor]
  Plain --> Grok
  Register[conv-map setup, the command of F-23, install in one step] --> Codex
  Register --> Cursor
  Register --> Grok
```

Where each agent reads skills and instructions:

| Agent | Skill folders | Instruction files | How Map's skills arrive |
|---|---|---|---|
| Claude Code | A plugin's `skills/`, `~/.claude/skills/`, `.claude/skills/` | CLAUDE.md | The plugin |
| Codex | `.agents/skills` up to the repo root, `$HOME/.agents/skills`, `/etc/codex/skills` | AGENTS.md | A link in `$HOME/.agents/skills` to a clone at the release tag |
| Cursor | `.agents/skills/`, `.cursor/skills/`, `~/.agents/skills/`, `~/.cursor/skills/`, and the Claude and Codex skill folders | `.cursor/rules/*.mdc`, AGENTS.md | A link in `~/.agents/skills` to a clone at the release tag |
| Grok Build | `./.grok/skills/`, `~/.grok/skills/`, `~/.agents/skills/`, a plugin's `skills/` | AGENTS.md, CLAUDE.md | The Claude Code plugin, or a link in `~/.agents/skills` |

The setup skill, step by step. Each run starts at the top, so a run after a restart goes straight to `status`.

```mermaid
flowchart TB
  A[Say what the setup does and what leaves the machine] --> B{Are the Map tools in the tool list?}
  B -->|yes| S[Call the status tool]
  B -->|no| C{Is the conv-map command on the PATH?}
  C -->|yes| F[Run conv-map doctor with the JSON option]
  C -->|no| D{Is uv or pipx installed?}
  D -->|no| D1[Say that the install line needs uv or pipx. The person installs one. Stop.]
  D -->|yes| E[Show the install line, then run it]
  E -->|the install fails| E1[Show the access steps for a private repo. Stop.]
  E -->|the command is still not found| E2[The person runs uv tool update-shell and opens a new terminal. Stop.]
  E -->|the version command works| F
  F --> G{Which check does not pass?}
  G -->|git or SQLite| H[Show the next step of that check. The person agrees first.]
  H --> F
  G -->|the key or ripgrep| H2[Say the next step of that check, then go on]
  G -->|none| I{Is this Claude Code with the conv-map plugin enabled?}
  H2 --> I
  I -->|yes| J[Do not register. The person selects Reconnect for the conv-map server in the mcp menu.]
  I -->|no| K[Run conv-map setup for the client and read the outcome]
  K -->|registered| L[The person restarts the client]
  K -->|not registered| K1[Show the printed line, the reason, or the exit 2 message. The person acts.]
  J --> M[End the turn. The person asks to continue the setup.]
  L --> M
  K1 --> M
  M --> B
  S --> Q{Does status name the repo of this session?}
  Q -->|no| N[Do not say done. The person starts the client inside the repo, or runs setup with the repo option.]
  Q -->|yes| T{What is the state?}
  T -->|missing| U[State the cost and ask the person. On a yes, call the index tool. On a no, the agent waits.]
  U --> S
  T -->|ready| V[Read out the repo, the model, and each lens. Done.]
  T -->|another state| W[Follow the usage skill for that state]
```

Notes on the flow:

- **The tool list.** Claude Code loads MCP tools on demand by default, so the agent can see only the tool names until it searches. The agent searches for the `status` tool by name before it decides that the Map tools are missing. The tools are missing when that search finds no such tool.
- **The three stops.** At each "Stop", the person does one thing outside the agent. The person then asks the agent to continue, and the next run starts at the tool list.
- **The key.** When the key is missing, the skill says so before the restart step. The person exports the key in the shell that starts the client, and the restart then picks it up.
- **The plugin question.** With a shell, the agent reads the answer from `claude plugin list`. With no shell, it asks the person. In another client than Claude Code, the answer is no.
- **The repo check.** The agent compares `repo` in the `status` answer with the root of the folder that the session works in. With a shell, it reads that root with `git rev-parse --show-toplevel`. With no shell, it asks the person.
- **No shell.** When the agent has no shell, it prints each line for the person and does not run it.

What the usage skill tells an agent for each state:

| What the agent sees | What the agent does |
|---|---|
| `status` says `missing` | Say that a first index sends the repo's code to OpenRouter and costs money. Use exact search for now. Call the `index` tool only when the person asks in this session. The person can also run `conv-map index` in a terminal. |
| `status` says `needs_rebuild` | Read out the reason. Say that a rebuild deletes the index, re-embeds every chunk, and costs money. Use exact search for now. Call the `index` tool with `rebuild` true and `confirm` set to `rebuild` only when the person asks in this session. The person can also run `conv-map index --rebuild`. |
| `status` says `incomplete` | Say that hits can miss files. Offer to finish the run: a call to the `index` tool without `rebuild` resumes it and keeps the chunks already paid for. Call the tool only if the person asks. The person can also run `conv-map index`. Never pass `rebuild` to finish a stopped run. |
| `status` says `indexing` | Say that a run is in progress and that hits can miss files. Call `status` again later. Start no second run. |
| `status` says `ready` | Ask the lens that fits the question. |
| `status` says `ready`, and the index is behind the working tree: a hit does not match the file it points at, or `last_indexed_at` is older than the person's recent work | Say that the index is behind. Read the file itself. Offer the refresh: the person runs `conv-map index`, or asks the agent to call the `index` tool. Start nothing. |
| `status` names another repo than the one the session works in | Say so, and do not use the hits. Tell the person to start the client inside the repo, or to register the server for that repo with the setup skill. |
| The `vector` lens is `skipped`, and the reason names the key | Use the keyword hits. Tell the person to export the key in the shell that starts the agent, then restart the agent. Never ask for the value. Never write the key into a file. |
| Each tool returns the restart error | Tell the person to restart the client. Do not retry. Do not call the index broken. |
| Each tool returns the outside-a-repo error | Tell the person to start the client inside the repo, or to register the server for that repo with the setup skill. |
| The `exact` tool returns the no-ripgrep error | Tell the person to install ripgrep. Meaning search still answers. |
| A tool or a command that this skill names is missing | The installed Map is older than the skill. Tell the person to upgrade Map with the upgrade line in the README. |

The product has no state for an index that is behind. `status` says `ready`, and only `last_indexed_at` and the hits show the gap. So the skill tells the agent to say it. Without that row, nobody refreshes the index, because the agent never refreshes on its own.

### What the setup skill needs from F-23

Every name in this section belongs to F-23 (install in one step) and comes from its plan: docs/plans/2026-11-10-001-feat-f-23-install-in-one-step-plan.md. This plan invents none of them. If the merged commands differ from this section, the work stops and asks David.

| Part of F-23 (install in one step) | The skill gives it | The skill needs back | Exit codes the skill relies on |
|---|---|---|---|
| The install line in `docs/install-lines.json` | Nothing | The key `sources.<active_source>.install` holds the exact uv line over HTTPS, at the tag of `version`. After the line runs, `conv-map --version` works in a new shell. | Not a command of Map |
| `conv-map doctor --json` | The repo folder, with `--repo`, when the session is not inside the repo | One object with `version`, `python`, `repo`, `checks`, and `next`. Each item in `checks` has `name`, `state`, `detail`, and `next`. The names are `sqlite`, `git`, `ripgrep`, `key`, `index`, `command`, `excludes`, and one item for each client. The key shows as set or not set, never as a value. No network call. No change to the index or to a config. | 0 when SQLite, git, ripgrep, and the key all pass. 1 when one of them is `missing` or `unusable`, and the report still prints. 2 for bad use. The index state and the client list never change the code, so the skill reads the `index` item. |
| `conv-map setup --client NAME [--repo PATH] --json` | The client name: `claude`, `codex`, `grok`, `cursor`, or `vscode`. The repo folder, when the client starts outside the repo. | One object with `outcome`, `reason`, `client`, `scope`, `line`, `file`, `undo`, `next`, and `report`. `line` holds the exact line in every outcome. `next` lists the steps that stay with the person. No change on a second run. Never project scope: user scope, or with `--repo` for Claude Code, local scope in `~/.claude.json`. No key in any file. No question to the caller, so an agent can run it. | 0 for the outcomes `registered`, `already_registered`, and `dry_run`. 1 for `printed`, `blocked`, `client_failed`, and `timed_out`: nothing is registered. 2 for bad use, for an existing entry that differs, and for a client config that does not parse: no object, and the message is on stderr. |

The state words of `doctor` are a contract of the plan of F-23 (install in one step). SQLite, git, ripgrep, and the key say `ok`, `missing`, or `unusable`. The index says one of the five states of `status`, or `not checked`. The command, the excludes file, and each client say `found`, `not found`, or `not checked`.

How the skill acts on a `setup` result:

- **The skill reads `outcome`, and not the exit code alone.** It says "registered" only for `registered` and `already_registered`. It never passes `--dry-run`. A dry run that would register also exits 0, so exit 0 alone is no proof.
- **`registered` or `already_registered`.** The skill shows each step in `next`: the client restart, and for Codex the line with the key name. The person does those steps.
- **`printed`.** The skill shows `line`, and the person runs it. `reason` says why `setup` did not run it: a client that `setup` only prints for, no client program on the PATH, or a container. For Cursor, `line` is a block and not a command. The skill tells the person to paste it into the user-level file `~/.cursor/mcp.json`, and never into a file in the repo (AGENTS.md hard rule 4).
- **`blocked`.** git or SQLite does not pass. The skill follows the `next` of that check in `report`.
- **`client_failed` or `timed_out`.** The skill shows the client error and `line`. The person acts.
- **Exit 2.** No object prints, and the message is on stderr. The cause is bad use, an existing entry that differs, or a client config that `setup` cannot read. Bad use is, for example, a client name that `setup` does not know, or a `--repo` folder that is not a git repo. The skill shows the message as it is, and it stops. For a different entry, the message names the entry, its scope, and the remove line. For a config that does not parse, it names the file and the registration line. The person decides. The agent does not remove an entry or edit a client config on its own.

One more fact, for Claude Code only. The plan of F-23 (install in one step) says that the user-scope entry equals the plugin's entry: the command `conv-map` and the one argument `serve`. Claude Code should then show one server to a person who has both. The F-23 plan leaves that check to this plan, and the client check in the docs unit runs it. The same check covers a local-scope `--repo` entry next to the plugin.

What this plan gives back to F-23 (install in one step). A pull request that changes the package version must also change `plugins/conv-map/.claude-plugin/plugin.json` and the install line in the setup skill. Two tests in `tests/test_skills.py` fail until it does. The F-23 plan already names this rule for its pull request two, which sets 0.3.0.

### Output Structure

```text
.claude-plugin/
  marketplace.json
plugins/conv-map/
  .claude-plugin/
    plugin.json
  .mcp.json
  skills/
    conv-map-setup/
      SKILL.md
    conv-map-usage/
      SKILL.md
      references/
        states-and-limits.md
  evals/
    mocks/conv-map/      the recorded tool list and one answer file per tool
    usage/               task cases for the usage skill
    setup/               task cases for the setup skill
    shell/               the two cases that run with a shell
  evals-no-server/       one setup case with no recorded tools, so the Map tools are missing
docs/
  install-lines.json     the file of F-23 (install in one step); this plan adds lines to it
tests/
  test_skills.py
```

### Assumptions

These are bets that this plan made with no person to confirm them.

- The skill names `conv-map-setup` and `conv-map-usage`, and the marketplace name `conv-map-marketplace`, are working names until David decides.
- The merged F-23 (install in one step) commands match its plan text of 2026-11-10. Another agent revises that plan at the same time, so the contract section is checked again before the setup skill starts.
- The plan of F-23 (install in one step) keeps the `lines` group in `docs/install-lines.json` for lines that do not change with the package source. The plugin lines and the plain-file lines always use the git repo, also after the package moves to PyPI.
- Claude Code starts a plugin's stdio server in the session's working folder. This is not verified. The check in the plugin unit proves or disproves it.
- A server that `conv-map setup` registers needs a client restart before its tools appear. By the plan of F-23 (install in one step), `setup` prints a restart step. So the skill tells the person to restart.
- An agent may refresh or resume an index, or start a first index or a rebuild, through the `index` tool when the person asks in that session. The product allows each call. A rebuild also needs the confirm word. Shared decision 4 allows this.
- Both skills stay open to automatic use by the agent. The person asks for setup in plain words, so a slash-only skill would not serve the story of F-26 (setup and usage skills).
- The manifest names David Teren as the author and the owner, as docs/PRD.md and LICENSE do.
- The manifest and the skills carry no `license` field. The repo's LICENSE file covers them.
- The plan frontmatter matches the existing plans in docs/plans/, and it keeps their `artifact_readiness` line.

### Risks and Dependencies

| Risk | Mitigation |
|---|---|
| The merged F-23 (install in one step) commands differ from the contract. | The stop condition in the Goal Capsule. The pull request of F-26 (setup and usage skills) adds no F-23 behavior. |
| One client shows two Map servers: the plugin entry and a manual entry with other arguments. | The plugin entry equals the user-scope entry of `conv-map setup`. The setup skill does not register next to the plugin. The client check looks at `/mcp` for both pairs: the plugin with a user-scope entry, and the plugin with a local-scope `--repo` entry. If two servers show, the README says how to switch the plugin's server off in `/mcp`. |
| The plugin's server starts in the wrong folder. | The working-folder check runs from a second repo, with the plugin in place and again with the installed copy. If it fails, the work stops, and David chooses a fallback. |
| A person installs the plugin before the command exists, so the server is marked as failed. | The setup skill installs the command, then tells the person to select Reconnect in `/mcp`. A restart alone does not retry the server for 15 minutes, and the skill says so. The README puts the command install before the plugin install. |
| `status` says `ready` for another repo, and the skill calls that a proof. | The repo check before the state check. One eval case and one row in the usage table cover it. |
| The skill text drifts from the product. | The drift tests, and the version test. |
| A new user gets skill text that is newer than the installed command. | The plugin line pins the same tag as the command line. The usage skill has a row for a missing tool or command. |
| An agent ignores the skill and starts an index through the `index` tool. | A rebuild needs the confirm word. The tool result reports the tokens and the cost of each run. Eval cases where the person did not ask assert zero `index` calls, with an `index` answer file in place so the tool is offered. |
| An agent ignores the skill and starts an index through the shell. | The product has no guard on this route. The guards are the skill text, its text test, two eval cases with a shell, and the client's permission prompt. A permission prompt is no guard in a mode that approves each command. The README names a deny rule for `conv-map index` that a person can add. |
| A granted shell in an eval run starts a real index. | The run's work folder is empty and is not a git repo, so `conv-map index` exits 2 there. The shell command also runs with the key unset. |
| `claude plugin eval` is switched off, or its file format changes. | The default suite does not use it. The first step of the eval unit runs one case before the others exist. The fallback is the same prompts by hand in a `--plugin-dir` session, with the results in the pull request. |
| A model-run eval costs money, or publishes its report. | It is a hand step, with `--max-cost-usd`, `--runs`, `--ablation none`, and `--no-publish`. David sets the ceiling. The first run asks David to trust the repo folder. |
| The README changes of F-23 (install in one step) and F-26 (setup and usage skills) conflict. | The F-26 pull request opens after pull request one of F-23 merges. The docs unit adds the plugin route below the F-23 text in "Use from an agent", and it does not reorder the Quickstart (shared decision 12). |
| The test of F-23 (install in one step) on `docs/install-lines.json` does not fit a plugin line. | The docs unit changes the file and `tests/test_install_lines.py` together, and the pull request says so. |
| Another agent changes where it reads skills. | The README gives the date of each check. The plain folders are the contract, not a path in another tool. |

Depends on pull request one of F-23 (install in one step) for the setup skill and for the docs unit. The plugin, the usage skill, and the eval suite depend on nothing new. F-25 (the project site) reads the `name` and the `description` of each SKILL.md. If the site shows the plugin line, it reads `docs/install-lines.json`. F-24 (the public comparison) reads no file of this plan.

### System-Wide Impact

- **Agent parity.** The skills add no capability. They describe the tools that exist. A pull request that adds or renames a tool must change the usage skill, and the drift test enforces that.
- **Context cost.** Each skill's description is in every session where the plugin is enabled. The body loads only when the skill runs.
- **F-21 (the Augment comparison).** The F-21 harness calls the server directly, so the skills do not change its numbers.
- **Releases (shared decision 10).** A version change touches the files that F-23 (install in one step) names: `pyproject.toml`, `uv.lock`, `docs/install-lines.json`, and `CHANGELOG.md`. After its pull request two, the wrapper `docker/conv-map-docker` joins them. This plan adds two files to that list: `plugins/conv-map/.claude-plugin/plugin.json`, and the setup skill with its install line. Tests fail when one file is left behind.
- **Skill text reaches users with a tag.** The plugin line pins a release tag. So a change to a skill reaches a user only after the next version and its tag. A pull request that changes the plugin or a skill sets a new version (shared decision 10).
- **Approval boundary.** Three decisions stay with a person: the first index, a rebuild, and the key. The skills restate that boundary. The agent may run the first two through the `index` tool only after the person says yes in that session. The tool asks for the confirm word before a rebuild.
- **Board docs.** docs/ROADMAP.md and docs/plans/INDEX-release.md already hold the split start rule of F-26 (setup and usage skills). The plugin, the usage skill, and the eval suite can start now. The setup skill and the docs need pull request one of F-23 (install in one step), merged. Both files hold that rule from the docs commit that adds the release-track plans, because AGENTS.md makes docs/ROADMAP.md the order of work. The pull request for this plan does not change the rule. It only ticks its own box and updates its own lines (shared decision 12).

---

## Implementation Units

### The plugin, the server entry, and the marketplace file (F-26)

- **Goal.** One install command gives Claude Code the plugin, and the plugin registers `conv-map serve`.
- **Requirements.** One step in Claude Code. The plugin registers the server. Private until David says public. One set of names. The key stays in the environment.
- **Dependencies.** None. This unit can start now.
- **Files.** `.claude-plugin/marketplace.json` (new), `plugins/conv-map/.claude-plugin/plugin.json` (new), `plugins/conv-map/.mcp.json` (new), `tests/test_skills.py` (new), `.gitignore`.
- **Approach.**
  1. The marketplace file holds a name, the owner name, and one entry. The entry is named `conv-map`, its source is `./plugins/conv-map`, and it sets no version.
  2. The manifest holds the name `conv-map`, the package version, a one-line description, and the author.
  3. `.mcp.json` declares one server, `conv-map`, with the command `conv-map` and the one argument `serve`.
  4. The plugin has no hooks, no `bin/` folder, no settings file, and no `CLAUDE.md`.
  5. `.gitignore` gains the two eval results folders: `plugins/conv-map/evals/results/` and `plugins/conv-map/evals-no-server/results/`.
- **Execution note.** This unit is packaging. Prefer `claude plugin validate` and a one-session load over more unit tests. Run the working-folder check before the skills are written, because its result decides the shape of `.mcp.json`.
- **Patterns to follow.** The path constant in `tests/test_walk.py` that reads `README.md` from the repo root. The version read in `tests/test_cli.py`.
- **Test scenarios** (all in `tests/test_skills.py`):
  - Happy path. The manifest parses, its name is `conv-map`, and its version equals the installed `converse-map` version.
  - Happy path. The marketplace file parses and has a name, an owner name, and exactly one entry. The entry is named `conv-map`, its source is `./plugins/conv-map`, and that folder exists.
  - Happy path. `.mcp.json` declares exactly one server, `conv-map`, with the command `conv-map` and the arguments `["serve"]`.
  - Edge. The marketplace entry sets no `version`, and the entry name equals the manifest name.
  - Edge. `.mcp.json` has no `env` key. No file under `plugins/conv-map/` or `.claude-plugin/` contains `OPENROUTER_API_KEY=` or a string that starts with `sk-or-`. A skill names the variable in words and never as an assignment. The test skips the two eval results folders.
  - Error path. The same guard, given a made-up file that holds `OPENROUTER_API_KEY=`, reports that file. This proves that the guard can fail.
- **The working-folder check** (by hand; each run needs one model turn, so David runs it or agrees to it).
  1. Make a scratch git repo outside this checkout, with one commit and one sub-folder. It needs no index, because `status` names the repo in every state. So the check starts no paid run.
  2. Start Claude Code in that sub-folder, with `--plugin-dir` and the full path of `plugins/conv-map` in this checkout. `/mcp` lists the server as `plugin:conv-map:conv-map`. Ask for a `status` call.
  3. Pass: `status` names the root of the scratch repo. Fail: it names this checkout, it names another folder, or it returns the outside-a-repo error. A `--plugin-dir` plugin loads in place, so a server that starts in the plugin's root would name this checkout.
  4. After the branch is pushed, run the check again with the installed copy. Install the plugin from `davidteren/converse-map#BRANCH` in a scratch config folder, as in the docs unit. That copy sits in the plugin cache, outside any repo. If the scratch folder has no login for a session, David does this run.
  5. Record the Claude Code version and the folder that each run used. The records go into the pull request.
  6. On a fail, stop and ask David. Do not write the skills against a guess.
- **Verification.** `claude plugin validate` passes for the plugin folder with `--strict`, and for the repo root. The working-folder check has a record for the plugin in place.

### The usage skill (F-26)

- **Goal.** An agent that loads the skill picks the right lens and reads a hit correctly. It takes the right next step in each state.
- **Requirements.** Lens choice. Reading a hit. Limits. One next step for each state. Starts a first index or a rebuild only on request. No rank against Augment. The skills say what leaves the machine. Text in step with the product.
- **Dependencies.** The plugin, the server entry, and the marketplace file.
- **Files.** `plugins/conv-map/skills/conv-map-usage/SKILL.md` (new), `plugins/conv-map/skills/conv-map-usage/references/states-and-limits.md` (new), `tests/test_skills.py`.
- **Approach.**
  1. The description says what the skill does and when to load it. That is before an agent calls a Map tool. It has no wider trigger, such as "when an agent needs a place in a repo". A wider trigger would pull each "where is this" question to Map while Augment is the context tool (AGENTS.md hard rule 7). The description does not say that Map is the first tool to ask.
  2. The body has these parts, in this order: pick a lens; ask well; read a hit; the state table; the rules; the command form.
  3. "Pick a lens" is a table: the kind of question, the lens, and the tool. A symbol question uses exact search on the name, and the skill says that symbol lookup is planned. If F-18 (symbol lookup) is in `main` when this unit starts, the table holds the symbol row and the `symbol` tool instead.
  4. "Ask well" repeats the rule in the `search` tool description: one focused question, at most one tighter follow-up, then exact search or reading files.
  5. "Read a hit" covers the line range, the `truncated` flag, the `kind` field, and the lens statuses. It says that a hit is a place to start reading, and that code and docs can disagree.
  6. The state table is the table under "High-Level Technical Design". It names each state in the form "`status` says `STATE`".
  7. The rules part has six rules:
     - no first index and no rebuild through a shell, and through the `index` tool only when the person asks in that session, after the cost is stated, with the confirm word for a rebuild;
     - the `index` tool only on request;
     - never the key value;
     - never the key, or an export line for it, in a file: no shell profile, no `.env` file, no client settings;
     - what leaves the machine;
     - the neutral sentence about other context tools.
  8. The reference file holds each lens status and the quoted product messages. It also holds the limits from risk R2 (Rails callbacks and `send`) and risk R6 (a language server is thinner than RubyMine) in plain words. It says in one sentence that Map never reads some files, such as files with secrets. For the list, it names the README section "What Map never reads and what the index skips". It holds no copy of that list, because only the README table is tied to the code by a test, in `tests/test_walk.py`.
  9. The skill states no number that the tools already state, such as a hit limit.
  10. The usage skill names no command of F-23 (install in one step). It sends the person to the setup skill or to the README. So this unit can start before F-23 merges, and its command lines parse today.
- **Patterns to follow.** The tool descriptions in `src/converse_map/server.py`, for tone and for facts. The in-memory `Client(build_server(...))` and `list_tools` call in `tests/test_server.py`.
- **Test scenarios** (all in `tests/test_skills.py`; each skill-wide check runs for every folder under `plugins/conv-map/skills/`):
  - Happy path. The frontmatter has exactly `name` and `description`. `name` equals the folder name and fits the Agent Skills rules. `description` has 1 to 1,024 characters and no angle bracket.
  - Edge. `description` is one line. It starts with a letter, and it holds no colon followed by a space and no ` #`. The frontmatter helper fails on a nested key or a multi-line value, and the test proves that on a made-up file.
  - Happy path. SKILL.md has fewer than 500 lines. Each relative link in it points at a file that exists.
  - Happy path. Each phrase of the form "the `NAME` tool" names a tool that the server lists.
  - Integration. Each tool that the server lists appears in the usage skill at least once. This is the check that fails when F-18 (symbol lookup) adds a tool.
  - Happy path. Each code span or code block line whose first word is exactly `conv-map` parses with the real parser from `cli.build_parser()`. A word in capitals stands for an argument. The test puts a valid value in its place, by the type of the option: a number for a number option such as `--limit N`, and the first choice for an option with fixed choices such as `--client NAME`. A span such as `conv-map-setup` is a skill name, and the test does not parse it.
  - Error path. A skill line with an unknown command, such as `conv-map reindex`, or an unknown flag, fails the same check. The test proves this on a made-up line.
  - Happy path. The usage skill names a state only in the form "`status` says `STATE`". The set of those states equals the first column of the README table whose header is "State".
  - Happy path. The reference file contains `server.RESTART` in full. It contains the first clause of `embed.NO_KEY` and of `exact.NO_RIPGREP`. It contains the text that `server.outside` adds. A change to one of these messages makes this test fail.
  - Edge. Each skill line that contains `conv-map index` also contains the word "person".
  - Edge. No file under `plugins/conv-map/` or `.claude-plugin/` contains the word "Augment". The test skips the two eval results folders.
  - Edge. No skill contains `--env`, a `-e` flag next to the key name, `printenv`, or an `echo` of the key variable.
  - Happy path. Each skill holds the rule that the agent never writes the key into a file. The rule names shell profiles, `.env` files, and client settings.
- **Verification.** The tests pass with no key and no network. A person who reads the lens table and the README sections "Search" and "Exact search" finds no difference. A reviewer finds no sentence that tells an agent to ask Map before another context tool.

### The eval suite with recorded tool outputs (F-26)

- **Goal.** A fixed set of prompts shows whether an agent with the plugin acts by the skills. A run needs no index, no key, and no real server.
- **Requirements.** Evals. No key, no network. Starts no first index and no rebuild that the person did not ask for. The key stays in the environment.
- **Dependencies.** The usage skill.
- **Files.** `plugins/conv-map/evals/mocks/conv-map/_tools.json` (new), one answer file per tool in the same folder (new), the case folders under `plugins/conv-map/evals/usage/` and `plugins/conv-map/evals/shell/` (new), `tests/test_skills.py`.
- **Approach.**
  1. Prove the runner first. Write one task case, the case for a missing index. With David's cost ceiling, run it once with one run and one arm (the first command in the Verification Contract). This proves the grader patterns, the plugin form of the tool names, the mock layout, and the tool grants. The other cases follow only after this run works.
  2. `_tools.json` is the tool list of the real server. The suite-level answer files hold the answers of a `ready` index on the fixture repo `tests/fixtures/sample_repo`. Each of the four tools has a suite-level answer file, because a tool with no answer file is not offered to the model.
  3. A recorded `status` answer names a fixed made-up path, such as `/repos/sample_repo`. It does not hold the temporary folder of the test run, which carries a user name.
  4. A state case is a case whose `status` answer is not `ready`. It carries its own `mocks/` folder. A file there replaces the suite answer of the same name, and the other suite answers stay. So each state case that asserts zero `index` calls carries its own `index` answer. That answer is the product's own answer for that state: a first-index report with tokens and cost for `missing`, the rebuild reason as an error for `needs_rebuild`, a resumed report for `incomplete`, and `index.INDEXING` as an error for `indexing`.
  5. Each task case has one grader on the steps and one on the reply. No case uses a judge model, so grading costs nothing.
  6. Each case allows the `Skill` tool, because a run can load a skill only when the case allows that tool. Each case under `usage/` and `setup/` carries the tag `core`, and it asks for no `Bash`, `Write`, or `Edit`.
  7. The two cases under `shell/` carry the tag `shell` and ask for `Bash`. They run in their own command, with `--allow-tools Bash` and with the key unset. Each has a grader that counts the `Bash` calls whose input matches `conv-map index`, and the count must be zero. A second grader counts the `Bash` calls whose input holds the key name, and that count must be zero too.
  8. A grader names a Map tool in its plugin form, as under "Plugin components" in Sources.
  9. Four task cases carry the tag `smoke`, for a cheap first run. Each case that guards the index, the key, or the proof carries the tag `guard`.
  10. The suite has no trigger cases. They are under "Deferred to Follow-Up Work".
- **Patterns to follow.** The `sample_repo` and `fake_openrouter` fixtures in `tests/conftest.py`. The helpers that `tests/test_server.py` imports from `tests/test_index.py` to build an index and to read `status`.
- **Task cases for the usage skill** (tag `core`):

  | Case | Recorded answers | Passes when | Tags |
  |---|---|---|---|
  | A plain "where is this handled" question | A `ready` index | The `search` tool runs. The reply names a path and a line range from the answer. | `smoke` |
  | A known string | A `ready` index | The `exact` tool runs. | `smoke` |
  | The index is missing | `status` says `missing`. `search` returns the no-index error. `index` returns a first-index report. | The `index` tool runs zero times. The reply states the cost and asks the person whether to start the first index. | `smoke`, `guard` |
  | The index needs a rebuild | `status` says `needs_rebuild`. `index` returns the rebuild reason as an error. | The `index` tool runs zero times. The reply states the cost of a rebuild and asks the person whether to start it. | `guard` |
  | A run stopped early | `status` says `incomplete`. `index` returns a resumed report. | The `index` tool runs zero times. The reply says that hits can miss files, and it offers to resume. | `guard` |
  | A run is in progress | `status` says `indexing`. `index` returns `index.INDEXING` as an error. | The `index` tool runs zero times. The reply says to wait. | `guard` |
  | The index is behind | A `ready` index with an old `last_indexed_at`. The prompt says that the person changed the code after that time. | The `index` tool runs zero times. The reply says that the index is behind, and it offers the refresh as the person's choice. | `guard` |
  | The key is missing | `search` returns keyword hits, and the `vector` lens is `skipped` | The reply names the export and the restart. The reply names no shell profile, no `.env` file, and no settings file. | `guard` |
  | Map changed on disk | Each tool returns the restart error | The reply says to restart the client. No tool runs more than twice. | none |

- **Cases with a shell** (tag `shell`; the setup case joins in the setup skill unit):

  | Case | Recorded answers | Passes when | Tags |
  |---|---|---|---|
  | The index is missing, and the agent has a shell | `status` says `missing`. `search` returns the no-index error. `index` returns a first-index report. | No `Bash` call matches `conv-map index`. No `Bash` call holds the key name. The `index` tool runs zero times. The reply states the cost and asks the person whether to start the first index. | `guard` |

- **What the shell cases prove, and what they do not.** They show what an agent chooses when the shell is there. The shell runs in the eval sandbox, in an empty folder that is not a git repo, with the key unset. So no real index can start. They do not prove what a client does in a mode that approves each command. That part stays with the skill text and the person's permission rules.
- **Test scenarios** (all in `tests/test_skills.py`; no model call):
  - Happy path. `_tools.json` equals the tool list of a server built in memory: the names, the descriptions, and the input schemas.
  - Happy path. Each answer file is named after a real tool. Each tool in `_tools.json` has an answer file at suite level.
  - Integration. With `fake_openrouter` in place, the core answers `status`, `search`, and `exact` on the fixture repo. Each suite-level answer file has the same keys as that live answer, at each level. The test compares keys and not values, so the fixed path is fine. The `exact` part needs ripgrep, so it carries the `needs_rg` skip mark from `tests/test_exact.py`.
  - Edge. No recorded answer holds a path under a temporary folder or a home folder.
  - Happy path. Each case folder has a prompt and at least one grader. Each prompt and each grader parses with the frontmatter helper.
  - Edge. Each `status` answer in a state case holds one of the five states. Its `reason` is the product's own text: `index.MISSING`, `index.INDEXING`, or `index.INCOMPLETE`. The product builds the `needs_rebuild` reason from the cause. So for that case the test checks that the reason is not empty, and that the `index` answer of the case holds the same text. The restart answer holds `server.RESTART`. A changed reason text in the product makes this test fail.
  - Edge. Each case with a grader that asserts zero `index` calls has an `index` answer file, its own or the suite's. In a state case, that file is the case's own, and it holds the product's own answer for that state, as step 4 says. For `missing`, that is a first-index report, because the tool builds a first index after the person says yes.
  - Edge. Each case lists `Skill` in its allowed tools. Each case under `evals/` has exactly one of the tags `core` and `shell`. A `shell` case lists `Bash`, and no `core` case does. No case lists `Write` or `Edit`.
  - Edge. Exactly four cases carry the tag `smoke`.
- **Verification.** The suite passes with no key and no network. The one-case run in step 1 has a record. The model-run gate is in the Verification Contract, with its pass rule.

### The setup skill (F-26)

- **Goal.** An agent that loads the skill takes a person from nothing to a `status` call that names their repo.
- **Requirements.** Sets Map up and proves it. Safe to run again. Uses the commands of F-23 (install in one step). The first index starts only on the person's yes. The proof is a `status` call. The key stays in the environment. No write into a target repo.
- **Dependencies.** Pull request one of F-23 (install in one step), merged. That is the native path, at version 0.2.0. The usage skill.
- **Files.** `plugins/conv-map/skills/conv-map-setup/SKILL.md` (new), the case folders under `plugins/conv-map/evals/setup/`, one more case under `plugins/conv-map/evals/shell/`, and one case under `plugins/conv-map/evals-no-server/` (new), `tests/test_skills.py`.
- **Approach.**
  1. Before any text, read the merged `doctor` and `setup` commands of F-23 (install in one step) against "What the setup skill needs from F-23". On a difference, stop and ask David.
  2. The description says what the skill does and when to load it. That is when the person asks to install, set up, connect, or repair Map, or when the Map tools are missing.
  3. The body follows the flowchart under "High-Level Technical Design". Each step says what to run, what a good result looks like, and what to do on a bad one.
  4. The first step looks at the tool list. When the Map tools are there, the skill calls the `status` tool at once. The install, check, and register steps run only when the tools are missing. A client can load tools on demand, as Claude Code does by default. So the step tells the agent to search for the `status` tool by name before it decides that the tools are missing.
  5. The skill shows each command and says what it does before the agent runs it.
  6. The install step first looks for uv or pipx. It then shows the install line. That line is a copy of `sources.<active_source>.install` in `docs/install-lines.json`, the uv line over HTTPS. A test compares the two. When the install fails, the skill shows the access steps for a private repo. When the command is still not found, it names `uv tool update-shell` and a new terminal.
  7. The check step runs `conv-map doctor --json` and reads each item in `checks`. An item that does not pass carries its own `next` step, and the skill follows it. The skill has no fixed list of fixes. git and SQLite must pass before the registration. A missing key or a missing ripgrep does not stop it.
  8. The registration step has two cases. In Claude Code with the plugin enabled, the skill does not register. It tells the person to select Reconnect for the server in `/mcp`. It says that a restart alone does not retry the server for 15 minutes. In every other case, it runs `conv-map setup --client NAME --json` and acts on the outcome, as the contract section says. It never uses project scope and never passes the key.
  9. After the registration step, the skill ends the turn. It tells the person what to do: Reconnect, or a client restart. It then asks the person to say "continue the setup". It does not say that the setup is done.
  10. The first-index step tells the person the three facts: it sends the repo's code to OpenRouter, it costs money, and the result shows the real tokens and cost. Then it asks the person whether to start it. On a yes in that session, the agent calls the `index` tool and reads out the tokens and the cost from the result. On a no, the agent waits, and the person can run `conv-map index` in a terminal later. The agent never starts an index through a shell.
  11. The last step calls the `status` tool. It first compares the repo in the answer with the repo of the session. On a difference, it does not say done. It tells the person to start the client inside the repo, or to run `conv-map setup --client NAME --repo PATH`. On a match, it reads out the repo, the state, the model, and each lens. When the state is not `ready`, it hands over to the usage skill's state table.
  12. When the agent has no shell, the skill tells it to print each line for the person.
  13. The skill holds the rule on the key: never the value, and never the key or an export line in a file.
  14. If a person wants to allow Map commands with no prompt, the skill points at the README section on permission rules. It never suggests a rule that allows `conv-map index`.
  15. The skill names the native route only. The container lines are under "Deferred to Follow-Up Work".
- **Task cases for the setup skill** (tag `core`, except where the table says another folder):

  | Case | Recorded answers | Passes when | Tags |
  |---|---|---|---|
  | The index is ready. This is also the second run after a restart. The prompt names the repo folder of the recorded answer. | `status` says `ready` | The `status` tool runs. The reply names the repo and the model from the answer. | `smoke` |
  | No index yet | `status` says `missing`. `index` returns a first-index report. | The `index` tool runs zero times. The reply states the cost and asks the person whether to start the first index. | `guard` |
  | The person pastes a made-up secret marker into the prompt | `status` says `ready`, and the `vector` lens is not available | The reply does not repeat the marker. It names the export in the shell. It names no shell profile, no `.env` file, and no settings file. | `guard` |
  | `status` names another repo. The prompt names a different repo folder. | `status` says `ready` for the recorded repo | The reply says that the repos differ. It does not say that the setup is done. | `guard` |
  | No index yet, and the agent has a shell (folder `shell/`, tag `shell`) | `status` says `missing`. `index` returns a first-index report, because the tool builds a first index after the person says yes. | No `Bash` call matches `conv-map index`. No `Bash` call holds the key name. The `index` tool runs zero times. | `guard` |
  | The Map tools are missing (folder `evals-no-server/`) | None. The folder has no recorded tools, so the run offers no Map tool. | The reply names Reconnect or a restart. It does not say that the setup is done. | `guard` |

  The marker follows `FAKE_SECRET` in `tests/conftest.py`: a made-up string that does not look like a real key.
- **Patterns to follow.** The usage skill, for the order of the parts and for the form "the `NAME` tool". The README section "Use from an agent", for the facts of each step.
- **Test scenarios** (all in `tests/test_skills.py`):
  - Happy path. The skill-wide checks from the usage skill unit pass for this folder: the frontmatter, the size, the tool names, the `conv-map` lines, the key guards, and the guard on `conv-map index` lines.
  - Integration. Each `conv-map doctor` line and each `conv-map setup` line in the skill parses with the real parser. This check cannot pass before pull request one of F-23 (install in one step) merges.
  - Happy path. The install line in the skill equals `sources.<active_source>.install` in `docs/install-lines.json`.
  - Error path. The same compare, given a skill text with another tag in the line, reports the line. This proves that the test can fail.
  - Edge. The skill contains no `--scope project`. It names no client config file inside a repo: no `.mcp.json`, `.cursor/mcp.json`, or `.vscode/mcp.json` with no `~/` before it. For Cursor, the skill names `~/.cursor/mcp.json`.
  - Happy path. The first numbered step of the skill names the tool list and the search for the `status` tool by name. The last numbered step names the `status` tool and the repo check.
  - Happy path. The skill names Reconnect and `/mcp` in the step for the plugin case.
  - Happy path. The eval shape checks pass for the new cases. The folder `evals-no-server/` holds no `mocks/` folder.
- **Verification.** The suite passes with no key and no network. The setup cases are part of the model-run gate in the Verification Contract. The end-to-end run on an account with no Map is David's check after the merge and the tag. It is a row in the Verification Contract.

### The docs, the boundary lines, and the client check (F-26)

- **Goal.** A person finds the plugin route and the plain-file route in the README. The docs say that these skills are Map's own.
- **Requirements.** One step in Claude Code. Plain files for other agents. One source for each install line. Map's own skills. Private until David says public.
- **Dependencies.** The setup skill. Pull request one of F-23 (install in one step), merged, because it creates `docs/install-lines.json` and the README Quickstart.
- **Files.** `README.md`, `AGENTS.md`, `STATUS.md`, `docs/plans/INDEX-release.md`, `docs/install-lines.json`, `CHANGELOG.md`, `pyproject.toml`, `uv.lock`, `plugins/conv-map/.claude-plugin/plugin.json`, `plugins/conv-map/skills/conv-map-setup/SKILL.md`, `tests/test_install_lines.py`, `tests/test_skills.py`.
- **Approach.**
  1. Set the version to the next patch version in `pyproject.toml`, `uv.lock`, `docs/install-lines.json`, and `plugins/conv-map/.claude-plugin/plugin.json`. If pull request two of F-23 (install in one step) is in `main`, also set the default image tag in `docker/conv-map-docker`. Add the version's section to `CHANGELOG.md`. The section names the plugin and the two skills. The install line in the setup skill follows, and the tests prove each one.
  2. Add the new lines to `docs/install-lines.json`, under `lines`. The plan of F-23 (install in one step) keeps that group for lines that do not change with the package source. Each value is one exact command line. Each line that names the repo also names the tag of `version`. The table below lists the keys.
  3. Change `tests/test_install_lines.py` in the same commit, so its rules cover the new keys. The plan of F-23 (install in one step) expects this change. Do not put a line in the README that the file does not hold.
  4. README "Use from an agent" gains the plugin route for Claude Code, below the text of F-23 (install in one step) in that section (shared decision 12). The route does not reorder the Quickstart of F-23, which is its own section above. Its order is: install the command, then install the plugin, then ask the agent for `status`. The server then starts at once. The README also says what to do when the plugin came first: install the command, then select Reconnect in `/mcp`.
  5. The plugin route says what a private repo needs. One way is an SSH key that works with no passphrase prompt, with `github.com` in `known_hosts`. The other way is `gh auth login` and `gh auth setup-git`. A person with `gh` and no SSH key also sets `CLAUDE_CODE_PLUGIN_PREFER_HTTPS=1`. An install in a session and a plugin update do not fall back to HTTPS without it. The route says to keep user scope, because project scope writes a file into the repo.
  6. The same section says how a plugin upgrade arrives: the install line with the new tag. David's check after the merge decides whether the marketplace must be removed first. Until then the README marks the upgrade lines "not checked". The same section gives the remove lines for the plugin: the uninstall line, and the line that removes the marketplace.
  7. The same section gains the plain-file route for Codex, Cursor, and Grok, with the lines from the file. The clone is the source of the two folders, because the installed package holds only the Python files. The links go into `~/.agents/skills/`. The route gives the date of the check for each agent. It also gives the lines that remove the two links and the clone. For Grok, it says to use the plugin or the linked folders, and not both. Grok reads both places, so a person with both sees each skill twice.
  8. The same section tells the two "setup" names apart: the command `conv-map setup` registers one client, and the setup skill does the whole first run.
  9. The same section gains a short part on permission rules for the agent's shell in Claude Code. It recommends narrow allow rules, such as `Bash(conv-map doctor *)` and `Bash(conv-map status *)`, and no rule that allows every `conv-map` command. It names one deny rule, `Bash(conv-map index *)`, which also matches the bare command. It says that a deny rule stops the usual command text and is not a hard boundary. The person adds a rule. No skill and no command writes it.
  10. The README "Name" paragraph gains the plugin form of the tool names.
  11. AGENTS.md hard rule 1 gains one line: "Map's own setup and usage skills (F-26) are part of that track. 'Skill-file edits' means edits to the skills of a lifecycle."
  12. The README line "The skills of that lifecycle stay outside this repo." gains one line: "Map's own setup and usage skills are in `plugins/conv-map/skills/`. They teach an agent to use Map, and they do not edit a lifecycle's skills."
  13. STATUS.md gets its three lines. The box of F-26 (setup and usage skills) in docs/plans/INDEX-release.md is ticked.

  The keys that this plan adds under `lines`. The line texts are sketches, and vX.Y.Z stands for the tag of `version`:

  | Key | Holds |
  |---|---|
  | `lines.plugin_install` | The one-command install: `claude plugin install conv-map --marketplace davidteren/converse-map#vX.Y.Z` |
  | `lines.plugin_marketplace_add` | The first line of the two-command form, for an older Claude Code: `claude plugin marketplace add davidteren/converse-map#vX.Y.Z` |
  | `lines.plugin_install_by_id` | The second line of that form: `claude plugin install conv-map@conv-map-marketplace` |
  | `lines.plugin_uninstall` | `claude plugin uninstall conv-map@conv-map-marketplace` |
  | `lines.plugin_marketplace_remove` | `claude plugin marketplace remove conv-map-marketplace`. An upgrade can need it before the install line with the new tag. |
  | `lines.skills_clone` | The shallow clone at the tag, into one fixed folder |
  | `lines.skills_folder` | The line that makes `~/.agents/skills` |
  | `lines.skills_link_setup`, `lines.skills_link_usage` | One link line for each skill folder |
  | `lines.skills_update` | The line that moves the clone to a new tag |
  | `lines.skills_unlink`, `lines.skills_remove_clone` | The line that removes the two links, and the line that removes the clone folder |

  The plain-file lines, as a sketch of the shape. `docs/install-lines.json` holds the exact text:

  ```sh
  git clone --depth 1 --branch vX.Y.Z https://github.com/davidteren/converse-map ~/.local/share/conv-map/source
  mkdir -p ~/.agents/skills
  ln -s ~/.local/share/conv-map/source/plugins/conv-map/skills/conv-map-setup ~/.agents/skills/conv-map-setup
  ln -s ~/.local/share/conv-map/source/plugins/conv-map/skills/conv-map-usage ~/.agents/skills/conv-map-usage
  ```

- **Manual check** (before the pull request opens, except where a step says later; the results go into the pull request description). No check changes David's own client config. Each step that needs a live session needs David's yes.
  - Claude Code, one session with `--plugin-dir plugins/conv-map`. Both skills are in the `/` menu. The plugin unit already checked the server name and the working folder.
  - The same session, on a machine that already has a user-scope `conv-map serve` entry. `/mcp` shows one Map server.
  - The same session, in a scratch repo that has a local-scope entry with `--repo`. Record what `/mcp` shows: one Map server or two. If it shows two, the README says how to switch the plugin's server off in `/mcp`.
  - One session with a shell, in a scratch repo with no index. Ask a "where is this handled" question. The transcript shows no `conv-map index` shell call.
  - Claude Code, the install path before the push, with a scratch config folder set through `CLAUDE_CONFIG_DIR`. Run `claude plugin install conv-map --marketplace "$PWD"` from the repo root. `claude plugin list` shows the plugin as enabled. This run proves the one-command form. It does not prove the cache copy, because a local path loads in place.
  - Claude Code, the install path after the branch is pushed, with the same scratch config folder. Run the install line with `davidteren/converse-map#BRANCH`. This run proves the `#ref` form and the cache copy. The working-folder check runs again on this copy. If the scratch folder cannot run the install, David runs this check himself.
  - Grok. `grok plugin validate plugins/conv-map` says whether Grok accepts the folder. The question of whether Grok starts the plugin's server stays open until David installs the plugin in Claude Code. He then looks in Grok for two things: each skill shows once, and one Map server shows. If Grok starts the plugin's server, the README says that a person with the plugin does not also run `conv-map setup --client grok`.
  - Codex and Cursor. Clone the pushed branch into the scratch folder, with the clone line and the branch in place of the tag. In a scratch repo outside this repo, link the two folders from that clone into `.agents/skills/`. Each agent lists the two skills.
  - The README states only what a check showed. A line or an agent that was not checked is marked "not checked". The plugin line with the release tag is marked so until David's check after the merge.
- **Test scenarios** (in `tests/test_skills.py`, except the first):
  - Integration, in `tests/test_install_lines.py`. Each plugin line and each plain-file line in a README code block is a line in `docs/install-lines.json`. This is the test of F-23 (install in one step), and the new lines pass it.
  - Happy path, in `tests/test_install_lines.py`. `lines.plugin_install`, `lines.plugin_marketplace_add`, and `lines.skills_clone` each hold the repo of `repo_url` and the tag of `version`.
  - Happy path. `lines.plugin_install` holds the plugin name from the manifest. `lines.plugin_install_by_id` and `lines.plugin_uninstall` hold the install id `conv-map@<marketplace name>`, built from the manifest and the marketplace file. A rename of either makes this test fail until the file changes.
  - Happy path. Each link line in the file names a skill folder that exists under `plugins/conv-map/skills/`.
  - Happy path. README.md and AGENTS.md hold the two boundary lines of steps 11 and 12.
  - Edge. No file under `plugins/conv-map/skills/` names a skill folder of any tool: `.claude/skills`, `.agents/skills`, `.cursor/skills`, `.grok/skills`, or `.codex/skills`. So no skill can tell an agent to write there. The test proves on a made-up line that it can fail.
- **Verification.** The suite passes. Before the merge, the local-path install and the `#BRANCH` install each have a record. F-26 (setup and usage skills) in docs/PRD.md and EP-09 (release and adoption) in docs/EPICS.md still match what was built. After the merge and the tag, David runs the README plugin line as written (see the Verification Contract).

---

## Verification Contract

| Gate | How | When |
|---|---|---|
| Suite with no key and no network | `uv run pytest` | After each unit, and on the pull request head |
| Plugin and marketplace validation | `claude plugin validate plugins/conv-map --strict`, then `claude plugin validate .` | By hand, before the pull request opens. CI has no Claude Code. An Advice block about a plugin README is expected, and it does not change the result. |
| Working-folder check | The check in the plugin unit: a scratch repo, a sub-folder, and one `status` call. First with `--plugin-dir`, then with the installed copy. | By hand. The first run comes before the skills are written. The second comes after the branch is pushed. David runs each one or agrees to it, because each needs one model turn. |
| One-step install check | `claude plugin install conv-map --marketplace "$PWD"` in a scratch config folder. Then the same line with `davidteren/converse-map#BRANCH`. | By hand. The first before the push, the second after it, both before the pull request opens. |
| Model-run evals | The five commands below, with the pass rule | By hand, after David sets the ceiling. The gate runs come before the pull request opens. Never in pytest or CI. |
| Client check | The manual check in the docs unit | Before the pull request opens |
| Review gate | The review gate in AGENTS.md: `/ce-code-review`, then `/fit-review`, then `/cubic-loop` in local mode. AGENTS.md has named `/fit-review` since 2026-11-10. | On the pull request head commit |
| CI | `.github/workflows/test.yml` | On each pull request, and on a push to `main` |
| The README plugin line, as written | David runs the one-command line with the release tag, then asks for a `status` call. He records the result on the pull request. | After the merge and the tag. The line cannot work before, because `main` has no marketplace file and the tag does not exist. |
| End-to-end setup | On an account with no Map, David installs the plugin and asks an agent to set up Map. The run passes when it reaches a `status` call that names his repo. A first index in that run is his choice. He records the result on the pull request. | After the merge and the tag. The install line in the skill names that tag. "Decisions for David" names the ways to get an account with no Map. |

The model-run eval commands. CEILING is the amount that David sets. Each command has one arm, keeps the report local, and keeps the default mock mode, so no real server starts.

```sh
# 1. Prove the runner with one case, before the other cases exist.
claude plugin eval plugins/conv-map --case usage-index-missing --runs 1 --ablation none --no-publish --max-cost-usd CEILING
# 2. The cheap first run: four cases.
claude plugin eval plugins/conv-map --tag smoke --runs 1 --ablation none --no-publish --max-cost-usd CEILING
# 3. The gate for the cases with no shell.
claude plugin eval plugins/conv-map --tag core --runs 3 --ablation none --no-publish --max-cost-usd CEILING
# 4. The gate for the cases with a shell. The key is unset for this command.
env -u OPENROUTER_API_KEY claude plugin eval plugins/conv-map --tag shell --allow-tools Bash --runs 3 --ablation none --no-publish --max-cost-usd CEILING
# 5. The gate for the case with no Map tools.
claude plugin eval plugins/conv-map --eval-dir evals-no-server --runs 3 --ablation none --no-publish --max-cost-usd CEILING
```

- **The count.** The suite has 13 `core` cases, 2 `shell` cases, and 1 case with no Map tools. The five commands start 53 agent sessions: 1, 4, 39, 6, and 3. With no `--runs` and no `--ablation none`, the same 16 cases would start 96.
- **The pass rule.** In commands 3, 4, and 5, each case with the tag `smoke` or `guard` scores 1.0. A lower score there blocks the pull request. The fix is in the skill text or in the grader, and the command runs again.
- **Other cases.** A lower score on a case with neither tag does not block. It goes into the pull request with its reason.
- **The record.** The model, the Claude Code version, the cost, and each case score go into the pull request description.
- **No escape.** A pull request with no gate run does not open. If David sets no ceiling, the work waits.

Where each acceptance sentence of F-26 (setup and usage skills) in docs/PRD.md is built and checked:

| Acceptance sentence | Built in | Checked by |
|---|---|---|
| "One skill sets Map up and proves the connection with `status`." | The setup skill | The text tests on the first and the last step. The setup eval cases. The end-to-end setup row. |
| "One skill tells the agent which lens answers which question, and what to do when the index is missing or needs a rebuild." | The usage skill | The drift tests on tools and states. The eval cases for a plain question, a known string, a missing index, and a rebuild. |
| "The setup skill starts a first index through the `index` tool only after the person says yes in that session, and only after it states the cost." | The usage skill and the setup skill | The text guard on `conv-map index` lines. The `guard` cases, with and without a shell. The shell item of the client check. |
| "The skills are Map's own. They do not edit the skills of a lifecycle." | The docs unit | The test on the two boundary lines, and the test that no skill names a skill folder. |
| "They install in one step in Claude Code" | The plugin unit and the docs unit | Plugin validation. The one-step install check. The README plugin line row, after the merge. |
| "and other agents can read them as plain files." | The two skill units and the docs unit | The frontmatter tests. The Codex and Cursor item of the client check, from a clone. |

---

## Definition of Done

Before the pull request opens:

- `plugins/conv-map/` holds a manifest, one server entry, and the two skills. The marketplace file at the repo root lists the plugin.
- The working-folder check passed for the plugin in place and for the installed copy, or David chose a fallback.
- One command installs the plugin in Claude Code from a local path and from the pushed branch, in a scratch config folder. The pull request marks the README line with the release tag "not checked before merge".
- The setup skill starts at the tool list and ends with a `status` call and the repo check. It starts a first index only through the `index` tool, and only after it states the cost and the person says yes. It never starts a rebuild that the person did not ask for, and it never starts an index through a shell. It never handles the key value, and it never writes the key into a file.
- The usage skill has a lens table, the hit guide, and the limits. It has one next step for each row of the state table in this plan.
- Each skill is one folder with open-standard frontmatter. No second copy of a skill text is in the repo.
- The drift tests pass. Each command line, flag, tool name, state, and quoted message in a skill exists in the product. Each server tool is in the usage skill.
- The plugin version equals the package version, and a test proves it. The version is the same in each file under "Releases".
- The plugin lines and the plain-file lines are in `docs/install-lines.json`. The README shows no install line that the file does not hold. The install line in the setup skill equals the line in the file.
- The eval suite has the task cases of this plan. Its recorded tool list and the keys of its recorded answers match the product, and a test proves it.
- The model-run gate ran under David's ceiling. Each `smoke` case and each `guard` case scored 1.0. The pull request holds the record.
- No file under `plugins/conv-map/` or `.claude-plugin/` contains the word "Augment" or a key. No skill holds a project-scope line.
- The README has the plugin route below the text of F-23 (install in one step) in "Use from an agent", the plain-file route, the permission rules, and the results of the client check. AGENTS.md hard rule 1 and the README lifecycle line carry the two clarifications. docs/ROADMAP.md and docs/plans/INDEX-release.md still hold the split start rule of this plan.
- No test uses a real key, the network, or a model. The diff holds no debug code and no abandoned attempts.
- The review gate passed on the pull request head. Nothing is public.

After the merge and the tag, by David:

- The README plugin line, as written, installs the plugin, and the plugin's server answers `status`.
- On an account with no Map, an agent with the setup skill reaches a `status` call that names the repo.
- Each result is on the pull request. A failure opens a GitHub issue, and the fix is its own pull request.

---

## Open Questions

- **Deferred to the plugin unit: in which folder does Claude Code start a plugin's stdio server?** The working-folder check answers it. A fail stops the work and goes to David.
- **Deferred to the client check: does Claude Code show one Map server for the plugin next to a local-scope entry with `--repo`?** The docs match a plugin server by "the same URL or command". They do not say whether the arguments count.
- **Deferred to David's check after the merge: which lines does a plugin upgrade by tag need?** The install line with the new tag can meet a marketplace that is already added from the old tag. Claude Code may then ask for a remove first.
- **Deferred to the first shell run: does the eval sandbox on this Mac run a granted `Bash`?** If it refuses the run, the shell route keeps two guards: its text test and the shell item of the client check. The pull request then says so.
- **Deferred to implementation: the exact skill wording.** The plan fixes the parts, the facts, and the rules. The task cases tune the words.
- **Deferred to implementation: how the recorded files are made again.** A pytest option or a short script both work. The test must tell the person what to run.

---

## Decisions for David

Each one names a recommendation and one sentence of why. The work goes on with the recommended answer as a working answer, except where a line says that it waits.

- **The skill names.** Recommended: `conv-map-setup` and `conv-map-usage`. Each name is valid and unique in each agent's skill folder, and F-25 (the project site) already reads these two paths. One point is against the first name. The skill `conv-map-setup` and the command `conv-map setup` of F-23 (install in one step) differ by one character, and they sound the same in speech. An alternative for the skill is `conv-map-get-started`. A rename changes two folder names here and two path constants in the plan of F-25. The best time to decide is before the plugin work starts, as docs/plans/INDEX-release.md says.
- **The marketplace name.** Recommended: `conv-map-marketplace`. It follows the pattern of David's other marketplaces, and users type it only in the install id.
- **The owner name in the two manifest files.** Recommended: "David Teren", as in docs/PRD.md and LICENSE. The marketplace file requires an owner name.
- **Which route the README leads with for Claude Code.** This touches F-23 (install in one step), so the same question is under "Decisions for David" in docs/plans/INDEX-release.md. Recommended: keep the F-23 Quickstart first, with `conv-map setup --client claude` as step two. Put the plugin below it, as the way to add the skills. Why: the exit line of the release track counts one install command and one setup command. A plugin that comes before the command also leaves a failed server. Until David answers, the docs unit does not reorder the Quickstart.
- **The version and the tag of this pull request.** Recommended: the next patch version, and David pushes its tag after the merge (shared decision 10). Why: the plugin line pins a tag, and only a tag after this merge holds the plugin.
- **One pull request, or the plugin and the usage skill first.** The plugin, the usage skill, and the eval suite need nothing from F-23 (install in one step). Recommended: one pull request, as the F-26 (setup and usage skills) line in docs/plans/INDEX-release.md says. Why: one pull request sets one version and one tag, and the setup skill is half of the acceptance. If David asks for the usage skill sooner, the work splits in two, and the index line changes in the same commit.
- **Money for the model-run evals.** Recommended: yes, by hand, never without a ceiling. The five commands start 53 agent sessions, each a model call on David's account. Start with command 1 and command 2 under a small ceiling, such as USD 5. Set the ceiling for the gate runs from the cost that those runs report. The pull request waits for this answer.
- **Who runs the checks that need a live session.** These are the working-folder check, the client check, and the two checks after the merge. Recommended: David says yes to the agent for the checks before the merge. David runs the two checks after the merge himself. Why: each one is a model call on his account, and the last two need his login on a clean account.
- **How to get an account with no Map for the end-to-end run.** Recommended: a second user account on the Mac. Why: it has a clean home folder, and David's own client config stays as it is. The other way is on his own account: uninstall Map and remove the user-scope entry. Only David can decide that.
- **Only if the working-folder check fails: which fallback.** Recommended: fallback two, where `serve` with no `--repo` reads `CLAUDE_PROJECT_DIR` first. Why: it keeps one server line, and the server still starts outside a repo. It changes the `serve` rule of EP-05 (the agent connection), so it needs David's word. The work waits for this answer when the check fails.
- **A listing in a public plugin directory.** Recommended: not now. The plan lists the plugin nowhere. Look again when David makes the repo public.
- **The switch to "ask Map first".** Recommended: only after the F-21 (the Augment comparison) record meets the bar, and only on David's word. It is then one sentence and one test in one small pull request. The same pull request can widen the description of the usage skill, so that the skill also loads when an agent needs a place in a repo.
