---
title: F-23 Install in one step - Plan
type: feat
date: 2026-11-10
origin: docs/PRD.md
artifact_contract: ce-unified-plan/v1
artifact_readiness: implementation-ready
product_contract_source: legacy-requirements
execution: code
---

# F-23 Install in one step - Plan

## Goal Capsule

- **Objective.** A developer who has never seen Map installs it with one command and connects an agent with a second command. The agent then gets a working `status` call. This holds on macOS and Linux, natively or with Docker. This is F-23 (install in one step) in EP-09 (release and adoption).
- **Authority.** AGENTS.md first. Then docs/PRD.md and docs/EPICS.md. Then the shared decisions in docs/plans/INDEX-release.md. Then this plan. When two disagree, the higher one wins, and the lower one changes in the same commit.
- **Execution profile.** Two pull requests into `main`, in the order under Implementation Units. The first holds the native path: the two commands, the install lines, and the README. The second holds the container image and the release workflow. The setup skill and the docs of F-26 (setup and usage skills) wait for the first one, merged. The plugin, the usage skill, and the eval suite of F-26 can start now.
- **Stop and ask David when** one of these is true:
  - A step publishes to PyPI or to the container registry.
  - A tag must be pushed.
  - A change needs a new runtime dependency.
  - A command must edit another tool's config file itself.
  - A default-suite test needs a real key, the network, or Docker.
  - The work needs a change to the shared decisions.
  - Pull request two is ready to open. David accepted the key in Docker on 2026-12-02 (see Decisions for David).
- **Tail.** The review gate in AGENTS.md runs on each pull request head. David merges. This plan builds no publish job. Each publish step stays with David (see Decisions for David).

---

## Product Contract

### Summary

Map gets an install line that needs no checkout. A new `doctor` command checks the machine, and a new `setup` command registers the MCP server with a named client. A container image and a small wrapper give the same commands on a machine with Docker and no Python. A release workflow builds and checks the wheel and the image on a version tag. It has no publish job, and each publish is a later step that waits for David. The README opens with a three-step Quickstart, and one file holds the install lines.

### Problem Frame

Today the install is `uv tool install --editable .` from a checkout. A new person must read a long README to find the install line, the key rule, and the right `mcp add` line. That line differs for each client, and one wrong flag stores the key in plain text. No command says what the machine lacks before the first index. Nothing runs Map on a machine with no Python. The README has lines for Claude Code and Grok only, and nobody has recorded a client check (STATUS.md, open questions).

EP-09 (release and adoption) states the cost: a tool that is hard to install is not tried. David's words on 2026-11-10: "This should be easily installable for a user on their local, even if using Docker. And the MCP should also be easily installable and working."

### Requirements

**Install with no checkout**

- **One install line (PRD acceptance).** One documented command installs `conv-map` with no checkout. While the repo is private, the source is the git URL at a version tag. After David confirms PyPI, the source is the package name.
- **The line names Python 3.12.** uv then finds or downloads that Python, and every pinned dependency has a wheel for it.
- **pipx works too.** The README gives a pipx line next to the uv line.
- **Upgrade and uninstall.** The README says how to upgrade with each installer, and it gives one uninstall line for each.
- **One version.** `conv-map --version` prints the package version. The tag, the package, the changelog, and the install line name the same version.
- **One source for the install lines (shared decision 7).** One file holds the repo URL and every install and uninstall line. The README shows only lines from that file, and a test proves it.

**The machine check**

- **`conv-map doctor` reports what is missing (PRD acceptance).** It has one line each for Python, SQLite, git, ripgrep, the key, and the index. It also has one line for the `conv-map` command on the PATH, for the global git excludes file, and for each agent client. A line that does not pass names the next step.
- **It never prints the key.** It says only that `OPENROUTER_API_KEY` is set, is not set, or cannot go in a request header. It prints no part of the value, and it does not print its length.
- **It never changes the index or a config.** SQLite may add its `-wal` and `-shm` side files next to an index that exists, as for `status`. It starts no index, and it calls no network.
- **`doctor` adds its own rows to the README exit-code table.** Exit 0 when SQLite, git, ripgrep, and the key all pass. Exit 1 when one of them is `missing` or `unusable`, and the report still prints. Exit 2 for bad use.
- **One set of state words.** Each entry uses the words in the table "The states in a `doctor` report". F-26 (setup and usage skills) reads them, so they are a contract.
- **It works outside a repo.** Then the index line says `not checked` and names the folder (AGENTS.md hard rule 8: a skip is not a pass).
- **It does not repeat `status`.** `status` stays the report for one repo's index. `doctor` shows the index state in one line.

**Client registration**

- **`conv-map setup --client NAME` registers the server (PRD acceptance).** NAME is `claude`, `codex`, `grok`, `cursor`, or `vscode`. The entry is named `conv-map` and runs `conv-map serve`.
- **It checks the machine first.** It prints the `doctor` report, then it registers. So the second Quickstart command both checks and connects, as F-23 (install in one step) in docs/PRD.md says.
- **It says what it changes.** Before it acts, it names the client and the config file that the client's own command changes. After it acts, it prints the line that undoes the change.
- **It runs the client's own command, or it prints.** For Claude Code, Codex, and Grok, it runs the client's `mcp add` command. For Cursor and VS Code, it prints the exact block or line and changes nothing. Map never edits another tool's config file itself.
- **The key stays in the environment (shared decision 3).** No registration stores the key's value. A registration names the variable only where a client needs the name.
- **An existing entry is safe.** The same entry gives exit 0 and no change. A different entry gives exit 2, no change, and the client's remove line.
- **"The same entry" has one meaning.** The program and the argument list equal what `setup` writes, at the scope that this run writes to. Other keys, such as `env_vars` and the time limits, do not count. An entry that stores a value for `OPENROUTER_API_KEY` is always different.
- **`--repo PATH` binds the entry to one repo.** The entry then runs `conv-map serve --repo` with the repo root.
- **`--dry-run` is a true preview.** It makes the same read-only checks as the real run. It gives the exit code that the real run gives before it acts. It prints the exact command and the file that the command changes.
- **When it cannot register, it prints the exact line (PRD acceptance).** This holds for every exit 1 outcome. A person can then run that line.
- **Exit 0 means registered, or a dry run that would register.** Exit 0 also when the same entry is there from before. Exit 1 when `setup` printed the line and registered nothing (AGENTS.md hard rule 8). Exit 2 for bad use, for an existing entry that differs, and for a client config that does not parse.
- **A JSON form.** With `--json`, stdout holds one object and nothing else. The object holds the outcome, the client, the scope, the line, the file, the undo line, and the machine report. The outcome words are in the table "The outcomes of `setup`".
- **It starts no index (shared decision 4).** No installer starts a first index or a rebuild on its own initiative. An agent starts one through the `index` tool only when the person asks for it in that session.

**The container**

- **An image runs the commands (PRD acceptance).** It holds Python 3.12, git, ripgrep, and `conv-map`. `index`, `search`, `exact`, `status`, `doctor`, and `serve` run on a mounted repo.
- **Written files belong to the user (PRD acceptance).** Every file under `.conv-map/` has the uid and gid of the repo's owner.
- **Results name host paths.** `status` names the repo by its path on the host. A hit keeps its path relative to the repo root.
- **The key is passed by name (shared decision 3; PRD acceptance).** No image layer and no client config holds the value, and Map writes it to no file. Docker itself keeps the value in the container's config until the container is removed. `--rm` removes the container at exit. David decides whether that is acceptable (see Decisions for David).
- **The machine's global git excludes file still applies.** Without it, an untracked file that only that file hides can reach the index.
- **The entry point starts nothing by itself (shared decision 4).** It runs the command it was given.
- **Two architectures.** The image runs on linux/amd64 and linux/arm64.
- **The README says when Docker is the wrong choice.**

**Release**

- **A version tag builds the wheel and the image.** The workflow checks both.
- **Nothing publishes without David (shared decision 1; PRD acceptance).** PyPI and the container registry are two targets. No workflow of this plan has a publish job or a publish permission, and a test proves it. A publish job for one target is a follow-up. It starts on David's typed confirm for that target.
- **A second user can install while everything is private.** The README says how, for the native path and for Docker.
- **A changelog.** `CHANGELOG.md` has one section for each version.

**README**

- **A Quickstart in three steps at the top.** Install, connect, then ask the agent for `status`.
- **The long reference stays below it.**

**Proof**

- **The default suite needs no key, no network, and no Docker (AGENTS.md "Tests").**
- **A separate CI job builds the image and runs a smoke test with a stub key.**
- **A clean-machine check runs the documented install lines, the upgrade steps, and the uninstall lines.**

### Scope Boundaries

- **Out of scope (the brief and shared decision 9).** Windows native. WSL is not verified. Accounts for a user of Map, telemetry, auto-update, and an update check. An installer that starts an index.
- **Other plans.** F-26 (setup and usage skills) owns the skills and the Claude Code plugin in `plugins/conv-map/`. F-24 (the public comparison) owns the benchmark harness, its data files, and `docs/COMPARISON.md`. F-25 (the project site) owns `site/` and its workflow. It reads `docs/install-lines.json`, and this plan owns that file.
- **Considered and not built.**
  - The image does not turn off git's ownership check for all folders. The entry point makes the check pass in the normal case. Evidence that changes this: a file sharing layer that reports a wrong owner to every user.
  - `setup` has no flag that replaces an existing entry. It prints the client's remove line, and the person runs `setup` again. Evidence that changes this: users meet the refusal often.
  - `setup` does not find and register every installed client in one run. A command that changes other tools' configs acts on one named client.
  - No install script that a person pipes from `curl` into a shell. uv already gives one line, and such a script needs public hosting.
  - No Alpine image. `tree-sitter` 0.26.0 and `tree-sitter-ruby` 0.23.1 have no musl wheel for arm64, so that build needs a compiler.
  - No upper limit on `requires-python`. The documented lines name Python 3.12. Evidence that changes this: a person installs on a newer Python and gets a source build.
  - The wrapper does not support a linked git worktree. git fails with a clear message there. Evidence that changes this: a Docker user needs worktrees.
  - The server gets no `doctor` tool. An agent reads the machine state through the shell, and F-26 (setup and usage skills) owns that flow.
  - No publish job in the release workflow. No run in this work can prove such a job. Evidence that changes this: David confirms a target (see Deferred to Follow-Up Work).
  - No PyPI lines in `docs/install-lines.json` yet. The file holds only lines that work today, and its active source is `git`. When David confirms PyPI, the `pypi` lines and the switch are one change in that file, and the test moves the README.
  - No raw `docker run` registration line for each client. The wrapper is the documented way in. One raw run line stays for a person who wants no wrapper.

#### Deferred to Follow-Up Work

- The PyPI publish job, the `uvx` line, and the change of the install lines to the package name. All wait for David's typed confirm for the PyPI target. The job runs only by hand on a tag, takes a typed confirm, and uses trusted publishing.
- The registry publish job. It waits for David's typed confirm for the registry target. It runs only by hand on a tag, and it takes a typed confirm. It pushes the images that `docker/smoke.sh` tested in that run, and it does not build again. The README then names the token that a pull of a private image needs.
- macOS runners in CI, for Apple silicon and for Intel. They wait for David's decision on cost.
- A `setup` option that removes an entry, and an entry name for a second repo in Grok and Codex.
- More clients, such as Gemini CLI, Windsurf, and Zed.
- One more assertion in the image smoke test after F-18 (symbol lookup) merges: the symbol entry says that no language server is installed. The section "When F-18 (symbol lookup) merges" in docs/plans/INDEX-release.md lists this job. It also says that `setup` counts an entry with `--lsp-command` as a different entry.
- Two changes on the day the repo is public. `install.yml` drops the token step, so the job itself proves a public install. The README drops the sentence that says that the repo is private. The section "Before the repo is public" in docs/plans/INDEX-release.md names both.
- A Homebrew formula, and a GitHub release page for each tag.

### Sources

Every external source below was checked on 2026-11-10.

- docs/PRD.md: F-23 (install in one step), and sections 2, 3, 6, and 7. docs/EPICS.md: EP-09 (release and adoption). docs/ROADMAP.md: the release track. docs/plans/INDEX-release.md: shared decisions 1 to 13. AGENTS.md: hard rules 4, 5, 8, 9, and 10, "Tests", and "Conventions".
- Sibling plans, read on 2026-11-10. Each one can still change, so each borrowed name cites its plan:
  - docs/plans/2026-11-10-002-feat-f-26-setup-and-usage-skills-plan.md, F-26 (setup and usage skills): the plugin folder `plugins/conv-map/`, its server entry in `.mcp.json`, and the table "What the setup skill needs from F-23".
  - docs/plans/2026-11-10-003-feat-f-24-public-comparison-plan.md, F-24 (the public comparison): the README sections that it edits, and `docs/COMPARISON.md`.
  - docs/plans/2026-11-10-004-feat-f-25-project-site-plan.md, F-25 (the project site): the folder `site/`, and its reader for the install line.
- Code read for this plan:
  - `src/converse_map/cli.py`: `--version` exists, and `serve` keeps a failed repo resolution. The shared `--repo` option has the default `.`, and `serve` declares its own `--repo` with no default.
  - `src/converse_map/index.py`: `status`.
  - `src/converse_map/store.py`: `check_sqlite`, the run lock, and WAL mode. `open_readonly` says that SQLite may add `-wal` and `-shm` files next to an index.
  - `src/converse_map/exact.py`: `ripgrep_status`.
  - `src/converse_map/embed.py`: the key messages. `header_safe` refuses a key with a space at an end, a tab, a line break, or a character that is not ASCII. It accepts a space in the middle.
  - `src/converse_map/search.py`: with no key, the keyword lens answers and the vector lens is skipped, so `search` exits 0.
  - `src/converse_map/walk.py`: `child_env`, `excludes_file`, and `repo_root`. `excludes_file` calls git.
  - `src/converse_map/chunk.py`: the parser versions are part of the index fingerprint.
- `.github/workflows/test.yml`: it runs on each pull request and on a push to `main`.
- Run on this machine with uv 0.11.21: `uv build` gives `converse_map-0.1.0-py3-none-any.whl` and an sdist. The wheel holds only `converse_map/*.py`, and its entry point is `conv-map = converse_map.cli:main`. The sdist holds `README.md`, `pyproject.toml`, and `src/`. It holds no `LICENSE` file.
- Run on this machine in a scratch copy, with uv 0.11.21: with `license-files = ["LICENSE"]` and no `LICENSE` file, `uv build` stops. Its message is "`project.license-files` glob `LICENSE` did not match any files".
- https://pypi.org/pypi/uv/json: the latest uv is 0.13.7, so the uv on this machine is two releases behind. Which uv version `astral-sh/setup-uv` installs in CI is not verified.
- https://github.com/astral-sh/uv/releases/tag/0.12.0 and https://github.com/astral-sh/uv/releases/tag/0.13.0: a project with an upper bound on `uv_build` must widen it. The build backend config has no breaking change. uv 0.13.0 makes Python 3.15 the default Python.
- `uv.lock`, read on this machine: every package that Linux or macOS installs has a wheel for Linux with glibc, on x86_64 and on arm64. Each also has a wheel for macOS on Apple silicon. `cryptography` 50.0.1 has none for macOS on Intel.
- PyPI JSON API:
  - https://pypi.org/pypi/tree-sitter/0.26.0/json and https://pypi.org/pypi/tree-sitter-ruby/0.23.1/json: wheels for CPython 3.12 on macOS (arm64, x86_64) and manylinux (x86_64, aarch64). The musllinux wheels are x86_64 only. `tree-sitter` 0.26.0 has wheels for CPython 3.10 to 3.14.
  - https://pypi.org/pypi/uv-build/json: 0.11.21 to 0.11.33 match the pin `>=0.11.21,<0.12.0`. Version 0.11.21 has wheels for macOS, manylinux, and musllinux. The latest `uv-build` is 0.13.7, outside that pin.
  - https://pypi.org/pypi/mcp/json: the latest version is 2.3.0, inside the pin `>=2.2,<3`.
  - https://pypi.org/pypi/cryptography/json: version 50.0.2 has no wheel for macOS on Intel. `mcp` needs it through `pyjwt[crypto]`.
  - https://pypi.org/pypi/converse-map/json and https://pypi.org/pypi/conv-map/json: both return 404, so neither name is registered.
- uv:
  - https://docs.astral.sh/uv/guides/tools/: `uv tool install git+https://github.com/httpie/cli` installs from git. `uvx --from git+...@ref` takes a branch, a tag, or a commit. An upgrade keeps the constraints of the install. A new `uv tool install` replaces them. `--python` picks the interpreter.
  - https://docs.astral.sh/uv/concepts/authentication/git/: with no credentials in the URL, uv asks the git credential helper. `gh auth login` sets one up. The SSH form is `git+ssh://git@<hostname>/...`.
  - https://docs.astral.sh/uv/concepts/build-backend/: the default module is `src/<package_name>/__init__.py`. The sdist holds the files that `project.license-files` and `project.readme` name. Other build front ends use the `uv_build` package.
  - https://docs.astral.sh/uv/guides/integration/docker/: copy the uv binary from a pinned `ghcr.io/astral-sh/uv` image, and copy only the virtual environment into the last stage. "By default, uv installs projects and workspace members in editable mode". The multi-stage example runs `uv sync --locked --no-editable`.
  - `uv tool install --help` on uv 0.11.21 lists `--managed-python` and `--force`.
- pipx:
  - https://pipx.pypa.io/stable/ says that pipx takes any source that pip supports, git URLs included.
  - `pipx install --help` on pipx 1.14.0 lists `pipx install VCS_URL`, `--python`, `--force`, `--fetch-missing-python`, and `--backend {pip,uv}`. The default backend is uv when uv is on the PATH.
  - `pipx environment` on this machine shows `PIPX_RESOLVED_BACKEND=uv`. Both uv and pipx put commands in `~/.local/bin` here.
  - A review run on 2026-11-10, in a scratch pipx home with the uv backend: `pipx install --force` over an installed tool exits 1 and leaves the old version. `pipx uninstall converse-map`, then the install line, works with both backends.
  - https://pypi.org/pypi/pipx/json: the latest pipx is 1.18.16. The pipx version on the CI runner is not verified.
  - A pipx install of this package from a git URL is not verified by a run.
- Clients:
  - Claude Code 2.1.309, `claude mcp --help`: `add [options] <name> <commandOrUrl> [args...]`, with `--scope` local, user, or project. `get` and `remove` exist.
  - https://code.claude.com/docs/en/mcp:
    - Local scope and user scope live in `~/.claude.json`. A local entry sits under `projects`, then the project path, then `mcpServers`.
    - A second `add` with the same name at the same scope fails with "already exists".
    - When one server is defined in more than one place, Claude Code connects once. The order is local, project, user, then a plugin's server.
    - Claude Code matches the three scopes by name. It matches a plugin's server by endpoint, "the same URL or command". Whether that match also compares the arguments is not verified.
    - The idle window for a stdio server is 30 minutes. `MCP_TIMEOUT` is the startup limit.
  - codex-cli 0.157.1, `codex mcp add --help`: `codex mcp add <NAME> -- <COMMAND>...`, with `--env KEY=VALUE`. It has no flag for `env_vars`.
  - https://developers.openai.com/codex/mcp (it redirects to https://learn.chatgpt.com/docs/extend/mcp): the table is `[mcp_servers.<name>]` in `~/.codex/config.toml`. `env_vars` lists the variables "to allow and forward". `startup_timeout_sec` defaults to 10, and `tool_timeout_sec` defaults to 60.
  - https://raw.githubusercontent.com/openai/codex/main/codex-rs/rmcp-client/src/utils.rs: `create_env_for_mcp_server` gives a local stdio server a short fixed list of variables, plus the names in `env_vars`. The list holds `HOME`, `PATH`, `SHELL`, `USER`, and a few more. It does not hold `OPENROUTER_API_KEY`. This is the source on the main branch. A run on codex-cli 0.157.1 is not verified.
  - grok 1.0.70, `grok mcp add --help`: `grok mcp add [OPTIONS] <NAME> [COMMAND_OR_URL] [ARGS]...` adds or updates a server. `--scope` is user (`~/.grok/config.toml`) or project (`./.grok/config.toml`), and the default is user. `remove` and `doctor` exist.
  - grok 1.0.70, `grok mcp remove --help`: with no `--scope`, "all scopes are searched".
  - https://cursor.com/docs/context/mcp: `~/.cursor/mcp.json` holds `mcpServers`. Values can use `${env:NAME}`. The page names no command that adds a server.
  - https://code.visualstudio.com/docs/copilot/reference/mcp-configuration: `code --add-mcp '<json>'` adds a server to the user profile. The JSON has `name`, `type`, `command`, and `args`.
  - This machine, key names only: `~/.codex/config.toml` and `~/.grok/config.toml` each hold an `mcp_servers` table. `~/.claude.json` holds a top-level `mcpServers`. It also holds `mcpServers` under 54 of its 118 `projects` entries, and each project key is an absolute path. None has a `conv-map` entry today.
  - This machine: `claude doctor`, `codex doctor`, `grok doctor`, and `brew doctor` (Homebrew 7.0.11) all exist.
  - The expectation-fit 0.9.0 README on this machine: the review skill `/ie-review` is now named `/fit-review`.
- Docker:
  - https://docs.docker.com/reference/cli/docker/container/run/: `-e VAR` with no value passes the caller's value. When the caller has not exported it, the variable is unset in the container. `-i` keeps stdin open. `--init` runs an init process. `--rm` removes the container at exit.
  - https://docs.docker.com/build/concepts/context/: a git URL can be the build context, with `#ref` for a tag. For a private repo, `--ssh default` works with an SSH address, and `--secret id=GIT_AUTH_TOKEN` works with HTTPS.
  - https://hub.docker.com/v2/repositories/library/python/tags?name=3.12-slim-trixie: the tag exists for amd64 and arm64. Each is about 43 MB compressed.
  - https://packages.debian.org/trixie/sqlite3 gives 3.46.1. https://packages.debian.org/bookworm/sqlite3 gives 3.40.1, which is older than the 3.42 that Map needs. https://packages.debian.org/trixie/ripgrep gives 14.1.1 for amd64 and arm64.
  - https://github.com/github/github-mcp-server (README): its stdio setup runs `docker run -i --rm -e GITHUB_PERSONAL_ACCESS_TOKEN` and passes the token by name.
  - https://www.sqlite.org/wal.html: every process that uses a WAL database must be on the same host computer.
  - https://docs.docker.com/desktop/troubleshoot-and-support/faqs/macfaqs/: Docker Desktop for Mac runs containers in a Linux virtual machine.
  - git 2.50.1, `man git-config`: `safe.directory` counts only in system, global, or command scope.
  - Not verified: the Python in `python:3.12-slim-trixie` uses Debian's SQLite, with FTS5.
  - Not verified: `setpriv` is in that image.
  - Not verified by a run: Docker keeps the environment of a container in that container's config until the container is removed, and `docker inspect` shows it.
  - Not verified: how Docker Desktop for macOS reports the owner of a mounted file.
  - Not verified: the run lock and WAL mode work on the file share of Docker Desktop for macOS.
  - Not verified: a host with SELinux, rootless Docker, and Podman.
- GitHub and PyPI:
  - https://docs.pypi.org/trusted-publishers/using-a-publisher/: the publish job needs `id-token: write` and no token. A GitHub environment is optional and encouraged.
  - https://docs.pypi.org/trusted-publishers/creating-a-project-through-oidc/: a pending publisher creates the project on first use. It does not reserve the name.
  - https://docs.github.com/en/packages/working-with-a-github-packages-registry/working-with-the-container-registry: a new package is private. `GITHUB_TOKEN` can push it from a workflow. With the `org.opencontainers.image.source` label, the package takes its access from the repo. A person's login needs a personal access token (classic), and `read:packages` is the scope for a pull.
  - https://docs.github.com/en/billing/concepts/product-billing/github-packages: container image storage and bandwidth in the Container registry is free for now.
  - https://docs.github.com/en/actions/reference/workflows-and-actions/deployments-and-environments: on the Free, Pro, and Team plans, required reviewers work only in public repositories.
  - https://docs.github.com/en/actions/reference/runners/github-hosted-runners: the labels for private repositories include `ubuntu-24.04-arm` and `macos-15-intel`.
  - https://docs.github.com/en/account-and-profile/reference/permission-levels-for-a-personal-account-repository: a personal repository has an owner and collaborators. A collaborator can push.
  - https://docs.github.com/en/actions/how-tos/manage-workflow-runs/manually-run-a-workflow: a run by hand needs write access, and the workflow must be in the default branch.
  - https://docs.github.com/en/billing/concepts/product-billing/github-actions: standard runners are free in public repositories. A private repo uses an included amount first. A Linux 2-core minute is $0.006, and a macOS minute is $0.062.
  - https://docs.github.com/en/organizations/managing-user-access-to-your-organizations-repositories/managing-repository-roles/repository-roles-for-an-organization: the Read role in an organization can pull and cannot push.
  - GitHub API, latest release of each action: `docker/build-push-action` v7.4.0, `docker/setup-buildx-action` v4.4.1, `docker/setup-qemu-action` v4.4.0, `docker/login-action` v4.8.0, `pypa/gh-action-pypi-publish` v1.14.3, `actions/upload-artifact` v7.0.2, `astral-sh/setup-uv` v10.3.3.

---

## Planning Contract

### Key Technical Decisions

**Install**

- **The install line pins a tag and Python 3.12.** The line is `uv tool install --python 3.12 git+https://github.com/davidteren/converse-map@v0.2.0`. A tag makes `conv-map --version` mean one commit. `--python 3.12` keeps uv off a newer Python that has no wheel for the pinned parser. This machine has a Python 3.15, and the wheels of `tree-sitter` 0.26.0 stop at 3.14.
- **The package builds with one small change.** `uv_build` gives one pure wheel for every platform, and the exact `tree-sitter` pins install from wheels. Pull request one widens the upper bound of `uv_build`, as the uv release notes say. The build on this machine used uv 0.11.21, which is two releases behind. So the install job on the current uv is the proof, not the local run.
- **`docs/install-lines.json` is the one source.** It holds the repo URL, the version, the active source, and each line under a fixed key. The active source is `git` now, and `pypi` after David confirms that target. The file holds only lines that work today, so it has no `pypi` lines yet. The table "The keys of `docs/install-lines.json`" lists the keys. JSON suits its three readers. A test reads it for the README. The site build of F-25 (the project site) reads the uv line over HTTPS of the active source, the repo URL, and the version. The setup skill of F-26 (setup and usage skills) copies the same line under a test, and that plan adds its plugin lines to the file. The repo URL lives only there, so a repo rename is a one-file change (shared decision 2).
- **One version, checked in five places.** `pyproject.toml` is the source. A test compares it with `docs/install-lines.json` and with the top section of `CHANGELOG.md`. After pull request two, the same test compares it with the default image tag in the wrapper. The release workflow compares it with the tag. The first tag is `v0.2.0`, because 0.1.0 never had a tag and this plan adds commands.
- **Each pull request sets its own version (shared decision 10).** The first sets 0.2.0 for the native path. The second sets 0.3.0 for the container. So each tag holds exactly what its README documents, and a tag after the first merge cannot name a missing image.
- **An upgrade runs the install line again.** The file always names the newest tag. uv replaces the tool on a second `uv tool install`. pipx does not: with its uv backend, `pipx install --force` over an installed tool fails. So the pipx upgrade is the uninstall line, then the install line. After PyPI, the lines are `uv tool upgrade converse-map` and `pipx upgrade converse-map`.
- **`uvx` is for one try, not for a server entry.** A `uvx` entry moves to a new release with no restart notice. Its first start also downloads packages inside the client's startup limit.

**The machine check**

- **The command is named `doctor`.** Claude Code, Codex, Grok, and Homebrew each have a `doctor` command for this job. `check` is taken: F-1 to F-5 (the check runner and its checks) in Phase 2 (the gate) call their work "checks".
- **`doctor` reuses the checks that exist.** It calls `store.check_sqlite`, `exact.ripgrep_status`, `index.status`, and `walk.excludes_file`, and it reads the key rules from `embed`. It adds only three PATH lookups: git, the `conv-map` command, and each client program. So `doctor` and `status` cannot give two answers.
- **Exit 1 means that a required part is missing or unusable.** `search` and `exact` already use exit 1 for "the result prints, and it is not a success". For the other commands, the README table puts a missing key or ripgrep under exit 2. `doctor` exists to report those, so it prints the whole report and exits 1.
- **Three kinds of entry never change the exit code.** `status` owns the index state, and a missing index is normal after an install. No client is required. `doctor` cannot see the PATH that a client uses, so the `conv-map` line is a hint.
- **`--repo` follows the `serve` rule.** With no `--repo`, a folder outside a repo is normal, and the index line says `not checked`. With `--repo`, a folder that is not a git repo exits 2. `doctor` and `setup` each declare `--repo` with no default, as `serve` does. The shared `--repo` option has the default `.`, which hides that difference. They share only `--json` with the other commands.

**Client registration**

- **Three clients run, and two print.** Claude Code, Codex, and Grok each have an `mcp add` command, and David has all three. Cursor has no such command. VS Code has one, but nobody here can check it, so `setup` prints its line. Each printed block says that no real client has checked it. A printed line is exit 1, because nothing is registered.
- **The entry runs the bare name `conv-map`.** The README lines do the same today. The Docker wrapper takes the same name on the PATH, so one registration line serves both paths. The plugin entry of F-26 (setup and usage skills) uses the same command and argument.
- **Codex gets its key by name, in a second step.** Codex starts a stdio server with a short fixed list of variables, plus the names in `env_vars`. `codex mcp add` cannot write `env_vars`. So `setup` runs `codex mcp add`, then prints the one line that names the variable and the file that takes it. The step is required. The manual check confirms it on the installed Codex.
- **`setup` looks for an existing entry before it acts.** It reads the client's config file, read-only. It looks only at the `conv-map` entry, at the scope that this run writes to. Grok's `add` replaces an entry with no warning, so the client alone cannot protect one. No config file means no entry.
- **A config that does not parse stops the run.** `setup` exits 2 and does not act (the rule in `src/converse_map/walk.py`: an unanswered check is not a pass). The message names the file and the registration line. It names no entry and no remove line, because `setup` read none.
- **Claude Code has two entry places.** User scope is the top-level `mcpServers` in `~/.claude.json`. Local scope is `mcpServers` under `projects` and the repo root, in the same file. Both can hold a `conv-map` entry at the same time, as the README has today. Claude Code then uses the local one in that project. So `setup` reads only the scope that this run writes to, and a remove line names that scope.
- **Grok lines name user scope.** `grok mcp remove` with no scope searches every scope. It can then remove an entry in a project's `./.grok/config.toml`. `setup` reads and writes only `~/.grok/config.toml`, so each Grok line holds `--scope user`.
- **`setup` never prints a stored value.** An old entry can hold a key that a person passed with `--env`. So a message about an existing entry shows only its program and its arguments. When that entry stores `OPENROUTER_API_KEY`, the message says so and names the remove line. A parse error names the file and quotes none of it (AGENTS.md hard rule 5).
- **Bad use comes before the report.** `setup` checks `--repo` and the existing entry first. So an exit 2 keeps stdout empty, as the README table says. The message goes to stderr, with or without `--json`.
- **A dry run is the last branch.** `setup` makes every read-only check first. Only the last step differs: a dry run prints where the real run acts. So a dry run exits 2 for a different entry, and it exits 1 where the real run only prints.
- **A missing client program is exit 1, not exit 2.** `setup` then prints the report and the exact line on stdout. This is the same outcome as a print-only client: the line is there, and nothing is registered. The `reason` field in the JSON tells the two apart.
- **Two checks stop a registration.** A missing git or an unusable SQLite gives exit 1 after the report, because the server cannot answer `status`. A missing key, ripgrep, or index does not stop it. The server starts without them and names each one itself.
- **`--repo` for Claude Code uses local scope.** `setup` runs `claude` from the repo root with `--scope local`, as the README does today. That entry lives in `~/.claude.json`, not in the repo (AGENTS.md hard rule 4). A user-scope entry with `--repo` would bind every project to one repo.
- **The client's command gets no key.** `setup` starts it with `walk.child_env`, with no stdin, and with a time limit.
- **`setup` asks no question, so an agent can run it.** It stores no key, starts no index, and never replaces an entry. The agent's own permission prompt covers the shell command. F-26 (setup and usage skills) relies on this.
- **Two new modules, no new dependency.** `src/converse_map/doctor.py` holds the report. `src/converse_map/clients.py` holds the client table and the registration. The name `setup.py` reads as a build script. `tomllib`, `json`, `shutil`, and `subprocess` do the work.

**The container**

- **The base is `python:3.12-slim-trixie`.** Debian trixie has SQLite 3.46.1. Debian bookworm has 3.40.1, and `store.check_sqlite` refuses it. trixie also has ripgrep 14.1.1 and git as packages.
- **The image installs from `uv.lock`.** A build stage runs `uv sync --locked --no-editable` with no dev group, and the last stage gets only the virtual environment. So two builds of one tag hold the same packages. Without `--no-editable`, the environment points at a `src/` folder that the last stage does not have.
- **The build stage copies what the package metadata names.** `uv_build` stops when a file that `pyproject.toml` names as `readme` or in `license-files` is missing. So the build stage copies each of those files, and `.dockerignore` lets each one in. A test compares the three lists.
- **The repo mounts at its host path.** `status` then names the real repo, which is how the README tells a person to check the connection. Log paths in messages also work on the host.
- **The entry point takes the uid and gid of the repo folder.** When it starts as root, it switches to the owner of the working folder before it runs `conv-map`. So written files belong to that owner, and git's ownership check passes with no exception. With `--user`, it runs as that user, and git refuses a repo that another user owns.
- **A wrapper named `conv-map` is the documented way in.** It is a small POSIX shell script. It finds the repo root, builds the `docker run` line, and passes the key by name. With it on the PATH, each client's registration line is the same as the native line. The image prints the wrapper with `docker run --rm IMAGE docker-wrapper`, so the wrapper needs no checkout and always matches its image.
- **The wrapper mounts the global git excludes file.** The image's system git config names one fixed path as `core.excludesFile`. The wrapper mounts the host's file there, read-only, when the file exists. It uses `--mount`, which fails when the source is missing. `-v` creates a folder on the host when the source is missing. When the host has no such file, the wrapper passes `-e CONV_MAP_GLOBAL_EXCLUDES=none` and adds no mount.
- **A raw run that can change the index does not guess.** `index` and `serve` can send file text to OpenRouter, and `serve` holds the `index` tool. When the excludes file is not mounted and `CONV_MAP_GLOBAL_EXCLUDES` is not `none`, the entry point stops with exit 2 before `conv-map` starts. The message names the two ways on: mount the file at the fixed path, or pass `-e CONV_MAP_GLOBAL_EXCLUDES=none` when the host has no such file. A notice alone is not enough, because an agent can miss it, and a file that the host hides would then reach the index. `status`, `search`, `exact`, and `doctor` still run. A raw `exact` run can then show an untracked file that the host hides, and nothing leaves the machine.
- **The image knows that it is a container.** It sets `CONV_MAP_CONTAINER=1`. `doctor` then says `not checked` for the clients and for the `conv-map` command on the PATH. `setup` then prints the line and exits 1, because the clients are on the host.
- **Docker holds the key while a container exists.** `-e OPENROUTER_API_KEY` passes the value from the caller's environment. Docker keeps it in the container's config until the container is removed. A `serve` container lives as long as the client session. A container can get the key only through its environment or through a file. So the plan states this limit, and David decides (see Decisions for David).
- **The wrapper and the native tool have one name.** Both are `conv-map` on the PATH. A wrapper that is installed over the native command replaces it with no notice. So a person uses one of them, and the README says to uninstall the native tool first.
- **Native and container runs do not share an index at the same time.** SQLite's WAL mode needs every process on one host computer, and Docker Desktop for Mac runs the container in a virtual machine. One after the other is safe when both are the same Map version.

**Release**

- **A tag builds and checks, and nothing in this plan publishes.** A push of `v*` builds the wheel and the image, and it checks both. The same jobs run on a pull request that changes the workflow, and by hand. The step that compares the tag with the package version runs only on a tag.
- **No workflow of this plan can publish.** Each one has `contents: read` only. None asks for `id-token: write` or `packages: write`, and a test proves it. A publish job is written when David confirms its target, so its first run is its proof.
- **What a later publish job must do.** It runs only in a run that a person starts by hand on a tag. It takes a typed confirm that equals the target, the package, and the version. The PyPI job uses trusted publishing, with `id-token: write` and no stored token. The registry job pushes the images that the smoke script tested in that run, by digest, and it does not build again.
- **Required reviewers cannot be the gate.** They need a public repository on this plan level.
- **A workflow rule stops an accident, not a person with push access.** A collaborator can start a workflow by hand. A collaborator can probably also run a changed workflow from a branch (not verified). The gates that hold against such a person are outside the workflow. Only David can add the publisher on pypi.org. Only the owner can make a package public.
- **A registry package starts private.** GitHub makes a new package private, and the image label ties its access to the repo.
- **The new jobs run on changed paths (shared decision 11).** All three workflows use Actions minutes of a private repo. `install.yml` runs on a pull request that touches its inputs, on a tag, and by hand. `image.yml` runs on a pull request that touches the image inputs, by hand, and when `release.yml` calls it. It has no tag trigger of its own. So a tag gives one image build and one smoke run for each architecture.
- **The image smoke test indexes with no network.** Its fixture repo holds only a lockfile, which the index skips. So `index` creates the SQLite file and embeds nothing. The first `index` check runs with `--network none`, which proves that no call leaves the container.
- **One small script proves a `status` call.** `scripts/mcp_status_check.py` uses only the standard library. It starts a server command, calls `status`, and prints the state. The default suite, the install job, and the image job all use it.

### High-Level Technical Design

The keys of `docs/install-lines.json`. Each line value is one exact command line:

| Key | Holds | Read by |
|---|---|---|
| `repo_url` | The address of the repo. The only copy in the repo. | The test, and the site of F-25 (the project site) |
| `version` | The package version | The test, and the site of F-25 (the project site) |
| `active_source` | `git` today. `pypi` after David confirms that target. | Each reader of an install line |
| `sources.git.install` | The uv line over HTTPS, at the tag of `version` | The README test, the site of F-25 (the project site), the setup skill of F-26 (setup and usage skills) |
| `sources.git.install_ssh` | The same line with the SSH address | The README test |
| `sources.git.install_pipx` | The pipx line | The README test |
| `lines.uninstall`, `lines.uninstall_pipx` | The uninstall line for each installer | The README test, the install job |
| `lines.install_checkout` | The line for a contributor with a checkout | The README test |
| `lines.setup` | `conv-map setup --client claude` | The README test |
| `lines.docker_build`, `lines.docker_wrapper`, `lines.docker_run`, `lines.docker_uninstall` | The Docker lines. Pull request two adds them. | The README test |

`sources` holds the lines that change with the package source. `lines` holds the lines that do not. F-26 (setup and usage skills) adds its plugin lines and its plain-file lines under `lines`. In this plan, "the install line" is `install` of the active source. It is the Quickstart line, the line on the site, and the line in the setup skill.

An upgrade has no key of its own. With uv, a person runs the install line again. With pipx, a person runs the pipx uninstall line, then the pipx install line.

The path of `conv-map setup`:

```mermaid
flowchart TB
  A[conv-map setup with a client name] --> B{Bad repo folder?}
  B -->|yes| X0[Exit 2. Stdout stays empty.]
  B -->|no| E{conv-map entry in the client config, at the scope of this run?}
  E -->|different entry| X2[Exit 2. Name the entry, its scope, and the remove line.]
  E -->|the config does not parse| X5[Exit 2. Name the file and the registration line.]
  E -->|same entry| G[Print the report. Say that it is registered. Exit 0.]
  E -->|no entry, or no config file| F[Print the machine report]
  F --> K{Can setup run the client command here?}
  K -->|no| P1[Print the exact line or block. Exit 1. Nothing changed.]
  K -->|yes| H{git and SQLite pass?}
  H -->|no| X3[Print the exact line. Exit 1. Nothing changed.]
  H -->|yes| C{Dry run?}
  C -->|yes| P0[Print the exact line and the file. Say that nothing changed. Exit 0.]
  C -->|no| I[Name the client and the file. Run the client command.]
  I -->|client exit 0| J[Print the undo line and the restart step. Exit 0.]
  I -->|client error, or the time limit| X4[Show the client error and the exact line. Exit 1.]
```

`setup` cannot run the client command in three cases: a print-only client, a client program that is not on the PATH, and a container. For a print-only client, it does not read the client's config.

The outcomes of `setup`. With `--json`, the object names one of them in `outcome`:

| Outcome | Exit | Meaning |
|---|---|---|
| `registered` | 0 | The client command ran and ended with exit 0. |
| `already_registered` | 0 | The same entry is there. Nothing changed. |
| `dry_run` | 0 | A dry run. The real run registers. Nothing changed. |
| `printed` | 1 | `setup` cannot run the client command here. `reason` is `print_only`, `client_not_found`, or `container`. |
| `blocked` | 1 | git or SQLite does not pass, so the server cannot answer `status`. |
| `client_failed` | 1 | The client command ended with an error. |
| `timed_out` | 1 | The client command did not end in the time limit. |

A dry run gives `already_registered`, `printed`, or `blocked` when the real run gives it. An exit 2 prints no object. Its message is on stderr.

The JSON object of `setup` has these fields: `outcome`, `reason`, `client`, `scope`, `line`, `file`, `undo`, `next`, and `report`. `line` holds the exact line in every outcome. `next` lists the steps that stay with the person: the restart, and for Codex the `env_vars` line. `report` holds the machine report in the shape of `doctor --json`. The text form prints the line for each exit 1 outcome.

What `setup` does for each client:

| Client | `setup` action | Line or block | File that changes, and the place that `setup` reads | Undo |
|---|---|---|---|---|
| Claude Code | Runs `claude` | `claude mcp add --scope user conv-map -- conv-map serve` | `~/.claude.json`, the top-level `mcpServers` | `claude mcp remove --scope user conv-map` |
| Claude Code with `--repo` | Runs `claude` from the repo root | `claude mcp add --scope local conv-map -- conv-map serve --repo ROOT` | `~/.claude.json`, `mcpServers` under `projects` and ROOT | `claude mcp remove --scope local conv-map`, run from the repo root |
| Grok | Runs `grok` | `grok mcp add --scope user conv-map conv-map -- serve` | `~/.grok/config.toml`, the `mcp_servers` table | `grok mcp remove --scope user conv-map` |
| Codex | Runs `codex`, then prints the key line | `codex mcp add conv-map -- conv-map serve`, then `env_vars = ["OPENROUTER_API_KEY"]` for `[mcp_servers.conv-map]` | `~/.codex/config.toml`, the `mcp_servers` table | `codex mcp remove conv-map` |
| Cursor | Prints, exit 1 | An `mcpServers` block with `conv-map`, `serve`, and the key as `${env:OPENROUTER_API_KEY}` | None. The person edits `~/.cursor/mcp.json`. | Delete the block |
| VS Code | Prints, exit 1 | `code --add-mcp` with the name, the type `stdio`, the command, and the args | None. The person runs the line. | Remove the server in VS Code |

With `--repo`, each other client gets the same line with `--repo ROOT` after `serve`.

The states in a `doctor` report. `doctor --json` uses the same words in the `state` field:

| Entry | States | Exit code |
|---|---|---|
| SQLite, git, ripgrep, the key | `ok`, `missing`, `unusable` | `missing` or `unusable` gives exit 1 |
| The index | The five states of `status`, or `not checked` | Never changes it |
| The `conv-map` command on the PATH, the global git excludes file, each client | `found`, `not found`, `not checked` | Never changes it |

`unusable` means that the part is there and cannot do the job. Examples are an SQLite older than 3.42 and a key that a header cannot carry. `not checked` means that `doctor` could not ask. Examples are the index outside a repo, the excludes file with no git, and a client in a container.

`doctor --json` prints one object with `version`, `python`, `repo`, `checks`, and `next`. Each item in `checks` has `name`, `state`, `detail`, and `next`. The names are `sqlite`, `git`, `ripgrep`, `key`, `index`, `command`, and `excludes`. Each client has one more item, such as `client claude`.

A `doctor` report, as a sketch of the shape and not of the exact words:

```text
conv-map: 0.2.0
python: 3.12.13
sqlite: ok, 3.54.1 with FTS5
git: ok, git version 2.50.1
ripgrep: ok, /opt/homebrew/bin/rg
key: ok, OPENROUTER_API_KEY is set
index: missing, no index yet: call the index tool, or run `conv-map index` (it sends this repo's code to OpenRouter)
command: found, /Users/you/.local/bin/conv-map
global git excludes: not found
client claude: found, /Users/you/.local/bin/claude
client codex: not found on the PATH
next: conv-map setup --client claude
```

How a command reaches a mounted repo:

```mermaid
flowchart TB
  U[Person, or an MCP client] --> W[Wrapper named conv-map on the host]
  W -->|finds the repo root and builds the docker run line| D[docker run with rm, i, and init]
  D --> E[Entry point in the image]
  E -->|switches to the uid and gid of the repo folder| C[conv-map in the container]
  C --> R[(Repo, mounted at its host path)]
  C --> G[git and ripgrep in the image]
  C -->|index and search only| O[OpenRouter]
```

The raw line that the wrapper builds, for a person who wants no wrapper. It is the key `lines.docker_run`:

```sh
docker run --rm -i --init -v "$PWD":"$PWD" -w "$PWD" -e OPENROUTER_API_KEY conv-map:0.3.0 status
```

Run the raw line at the repo root. From a subfolder, the mount holds no `.git`, and `conv-map` says that the folder is not a git repository.

The raw line above runs `status`. A raw `index` or `serve` run needs one more argument. It is the read-only mount of the global git excludes file at the fixed path, or it is `-e CONV_MAP_GLOBAL_EXCLUDES=none` when the host has no such file. Without one of them, the run stops with exit 2, so an index run in a container never includes a file that the host hides. The wrapper adds the right argument by itself.

Registration when the server runs in Docker. With the wrapper on the PATH as `conv-map`, each client takes its native line from the client table. Codex also takes the `env_vars` line. Inside the container, `setup` prints that line and exits 1, so the person runs the printed line on the host. The README holds no raw `docker run` registration line. Such a line would be a second copy of the image tag that no test reads (shared decision 7).

Each container problem, its answer, and its test:

| Problem | Answer | Test |
|---|---|---|
| Owner of files under `.conv-map/` | The entry point takes the uid and gid of the repo folder | The smoke job runs `index` and compares the owner of each file with the caller |
| git "dubious ownership" | The owner switch makes the check pass. No `safe.directory` entry. | The smoke job runs as another uid and expects exit 2 with git's message |
| The global git excludes file | The wrapper mounts it read-only at the path that the image's git config names | The smoke job hides an untracked file with it, then finds the file with `exact` when the mount is gone. A raw `index` or `serve` run with no mount and no `CONV_MAP_GLOBAL_EXCLUDES=none` exits 2 |
| Paths in results | The repo mounts at its host path | The smoke job compares `status` with the host path |
| SQLite 3.42 and FTS5 | The trixie base | `doctor` in the image reports the version, and `index` creates the real schema |
| The key | `-e OPENROUTER_API_KEY`, `--rm`, and no build argument. Docker holds the value in the container's config until the container is removed. | A suite test reads the wrapper's arguments. The smoke job reads the image config and history, and it confirms that no container stays. |
| `index`, `search`, `exact`, and `serve` all run (PRD acceptance) | One image holds all four | The smoke job runs each one |
| No language server | The image has none. F-18 (symbol lookup) is a native lens. | One assertion after F-18 (symbol lookup) merges (Deferred to Follow-Up Work) |
| Image size | No number until one is measured (shared decision 5) | The smoke job prints the size for each architecture |
| arm64 and amd64 | Wheels exist for both | The smoke job runs on `ubuntu-24.04` and on `ubuntu-24.04-arm` |
| MCP over `docker run -i` | The wrapper adds no `-t`. The server exits when stdin closes. | `scripts/mcp_status_check.py` calls `status` through the wrapper |
| Client time limits | The README notes below | None. Docs only. |

README notes on time limits for Docker:

- The client limits in "Use from an agent" apply unchanged, because the client talks to `docker run` over stdio.
- A container start is part of the server start. Build the image before you register, so the first start does not build or download inside the client's startup limit.
- Codex has the shortest defaults: 10 seconds to start a server and 60 seconds for a tool call. Both numbers are quoted from the Codex docs, so the README shows them only on David's yes (see Decisions for David). Its entry needs a longer `tool_timeout_sec` for an `index` refresh, with or without Docker.
- When a client stops waiting, the container keeps running until the call ends. `status` says `indexing` until then.

When the README says to use the native install and not Docker:

- You want symbol lookup (F-18). It needs the language server of the repo's own toolchain.
- The repo is a linked git worktree. Its git folder is outside the mount.
- You run a native `conv-map` on the same repo at the same time.
- The client is a desktop app that cannot find `docker` on its PATH.
- The repo is large and the machine is a Mac. Every file read crosses the file share. This is not measured.

Docker is the better choice on a machine where you cannot install Python tools, and on an Intel Mac. A native install there needs a Rust compiler for `cryptography`. That is not verified by a run.

The release workflow:

```mermaid
flowchart TB
  T[Tag vX.Y.Z is pushed] --> V{Tag equals the package version?}
  R[A pull request changes the workflow, or a person starts it by hand] --> B
  R --> I
  V -->|no| F[Fail]
  V -->|yes| B[Build the wheel and the sdist]
  V -->|yes| I[Call image.yml: build the image on an amd64 runner and on an arm64 runner]
  B --> BC[Install the wheel on a clean runner. Run doctor and a status call.]
  I --> IC[Run docker/smoke.sh on each runner]
  BC --> A[Keep the wheel and the sdist as a private workflow artifact]
  A --> Z[End. No job can publish.]
  IC --> Z
```

Every run of `release.yml` does the build jobs and the check jobs, whatever starts it. A later publish job needs those jobs of the same run, so it can publish only what that run checked.

### Assumptions

These are bets that no person confirmed in this run.

- The first pull request releases 0.2.0, and the second releases 0.3.0. David pushes each tag after its merge.
- `docs/install-lines.json` is an acceptable home for the install lines. F-25 (the project site) and F-26 (setup and usage skills) read that path, and both take the install line of the active source.
- Claude Code and Grok pass the shell environment to a stdio server. The README assumes it today, and no check is on record.
- Each client keeps its entries where this machine and the client docs show them. The client table names each place.
- Claude Code names a local-scope project by the folder where `claude` runs. For a `--repo` run, that is the repo root that git reports. The manual check confirms the exact key.
- The uninstall line and then the install line upgrade a tool on every pipx version.
- A second user gets access as a collaborator on the private repo, and has git credentials for GitHub.
- A missing key makes `doctor` exit 1. A person who wants only exact search accepts that.
- Cursor and VS Code stay print-only until someone records a check on a real client.
- The supported native platforms are macOS on Apple silicon, and Linux with glibc on x86_64 and arm64.
- A build of the image from a private git URL is an acceptable step for a second user, until the registry follow-up.

### Risks and Dependencies

| Risk | Mitigation |
|---|---|
| A new release of `mcp` or of one of its dependencies breaks a fresh install. `uv tool install` does not read `uv.lock`. | The install job and the release build install with a fresh resolve, so a break shows there. The image uses `uv.lock` and is not affected. |
| A client changes its `mcp add` syntax or its config file. | `setup` passes the client's own error through and exits 1. The README keeps the manual lines. The manual check runs again before each release. |
| Codex passes the key to the server only when `env_vars` names it. | `setup` prints the `env_vars` line as a required step. `status` shows the vector lens as unavailable until the line is there. |
| A person sets `CLAUDE_CONFIG_DIR` or `CODEX_HOME`. The client then writes another file than the one that `setup` reads. | The manual client check tests each variable. If a client follows one, `setup` reads the config in that place too. |
| Claude Code writes another project key than the repo root that git reports, such as a path through a link. | The manual check runs `setup --repo` twice before the test fixtures are final. The second run must give exit 0 and no change. |
| A system Python 3.12 has an SQLite older than 3.42. | `doctor` reports it. Its line names the fix, an install with a Python that uv manages, once the install job proves that fix. |
| Docker Desktop for macOS reports another owner, or its file share breaks the run lock or WAL mode. | The image unit starts with a manual check on a Mac. The result decides the README text for macOS. |
| Docker holds the key in the container's config while a container exists. `docker inspect` shows it. A crash of the Docker service can leave a container behind. | The README says so. Access to the Docker socket is already full access to the machine. `--rm` removes the container at exit. David decides whether this is acceptable (see Decisions for David). |
| Someone registers `converse-map` on PyPI first. | See Decisions for David. A pending publisher does not hold the name. |
| A collaborator adds a publish job on a branch and runs it. | No workflow rule stops a person with push access. PyPI stays closed until David adds the publisher on pypi.org. A pushed image stays private until the owner changes it. See Decisions for David. |
| A current uv cannot build with the old `uv_build` bound, or it downloads an old backend for each install. | Pull request one widens the bound. The install job runs the install line on the current uv. |
| The container's git is older than the host's git and refuses a newer repo format. | `conv-map` exits 2 with git's message. The README lists this limit. |

Depends on EP-05 (the agent connection) and F-17 (exact search), which are both in `main`. Pull request one unblocks the setup skill and the docs of F-26 (setup and usage skills). With "F-24 table, harness, and page", it also unblocks pull request one of F-25 (the project site).

### System-Wide Impact

- **Agent parity.** An agent reaches `doctor` and `setup` through the shell. The MCP server gets no new tool, and its four tools do not change.
- **Other tools' files.** `setup` is the first Map command that changes a file outside the repo and outside `.conv-map/`. It does so only through the client's own command, and it says so first.
- **F-26 (setup and usage skills): what its plan reads from this one.**
  - Its setup skill calls `doctor --json` and `setup --json`, and it reads both exit codes. Both commands are subcommands in `cli.build_parser()`, so its parser test can check each line.
  - Its install line is a copy of the install line in `docs/install-lines.json`. Its plan also adds the plugin lines and the plain-file lines to that file, under `lines`, and changes `tests/test_install_lines.py` in the same commit.
  - Its plugin entry in `plugins/conv-map/.mcp.json` holds the command `conv-map` and the one argument `serve`. The user-scope entry of `setup --client claude` holds the same. Claude Code matches a plugin's server by its command, and user scope ranks above a plugin. So a person with both sees one server.
  - A `--repo` entry has other arguments. Whether Claude Code then counts the plugin entry as the same server is not verified. The F-26 client check looks at `/mcp`.
  - For the container route, the documented way is the wrapper on the PATH as `conv-map`. Then each line of the skill works unchanged.
  - Its plugin manifest and its setup skill hold the package version. So a version change in this plan also changes those two files, when they are in `main`. Its pull request sets a patch version, 0.2.1 or 0.3.1, which cannot collide with 0.3.0.
  - Pull request two adds one more file to a version change: the default image tag in `docker/conv-map-docker`.
- **F-26 (setup and usage skills): its contract table.** The table "What the setup skill needs from F-23" in its plan agrees with this plan on five points (checked on 2026-11-10). The points are the state words, the fields of the `setup` object, the exit codes, the scopes, and the dry-run rule. A change to one of them here changes that table in the same commit.
- **F-25 (the project site).** Its build reads three values from `docs/install-lines.json`: the install line, the repo URL, and the version. The install line is the exact command text, and it is also the Quickstart line. A change of a key name in that file also changes the site in the same pull request (shared decision 13). Step 3 of its go-live runbook runs the install line against the public package source. That source is the public repo, or PyPI after the follow-up. That step is the proof for a visitor, and F-25 owns it. The install job of this plan is no such proof, because it runs with the token of the job.
- **F-25 (the project site): the two gates differ on purpose.** This plan builds no publish job. The F-25 plan builds a gated deploy job in its first pull request, because the acceptance of F-25 in docs/PRD.md asks for a workflow that deploys (shared decision 11).
- **F-24 (the public comparison).** Both plans edit README.md, and shared decision 12 names the owner of each part. This plan owns the Quickstart, "Install", "Use from an agent", "Commands and exit codes", "Run in Docker", and "Releases". F-24 edits "First index" and adds "How Map compares". Its new section holds no code block, so the install-lines test does not read it.
- **CI cost.** Three new workflows use Actions minutes of a private repo.

---

## Implementation Units

### Pull request one: the native path (F-23)

Waits on: nothing.

### The machine check command `conv-map doctor` (F-23)

- **Goal.** One command reports what the machine has and what it lacks, with an exit code that a script can trust.
- **Requirements.** Every requirement under "The machine check".
- **Dependencies.** None.
- **Files.** `src/converse_map/doctor.py` (new), `src/converse_map/cli.py`, `tests/test_doctor.py` (new), `tests/test_cli.py`.
- **Approach.** A function builds the report as a plain dict, as `index.status` does. The command prints it as `label: value` lines or as JSON. Each check has a name, a state, a detail, and a next step. The state words are in the table "The states in a `doctor` report". The command declares its own `--repo` with no default, as `serve` does, and it shares `--json` with the other commands. The help text uses the words of `status`: it never changes the index, and SQLite may add its side files. The last line names the `setup` command for a client that it found.
- **Patterns to follow.** `cmd_status` and `format_status` in `src/converse_map/cli.py`. The `serve` rule for a missing repo in `cmd_serve`. The help-text test in `tests/test_cli.py`.
- **Test scenarios** (in `tests/test_doctor.py`, except the last):
  - Happy path. In the fixture repo, with a fake key and every tool present, `doctor` exits 0. The SQLite, git, ripgrep, and key lines say `ok`. The index line says `missing` and names `conv-map index`.
  - Happy path. `doctor --json` prints one object with the same facts. Each check has a name, a state, a detail, and a next step.
  - Secret. With the fixture's fake secret as the key, no output holds the value, or any 6 characters in a row of it. The key line is the same text for two keys of different length.
  - Error path. With no key, `doctor` exits 1. The key state is `missing`, the line names the export step, and the whole report still prints on stdout.
  - Error path. With a key that has a space at one end, `doctor` exits 1. The key state is `unusable`, and the line says that a header cannot carry it.
  - Error path. With no ripgrep on the PATH, `doctor` exits 1. The ripgrep state is `missing`, and the line holds the same reason that `status` gives.
  - Error path. With no git on the PATH, `doctor` exits 1. The git state is `missing`. The index line and the excludes line say `not checked`.
  - Error path. With an SQLite version below 3.42, `doctor` exits 1. The SQLite state is `unusable`, and the line names 3.42.
  - Edge. In a folder outside any git repo, with no `--repo`, the machine lines print. The index line says `not checked` and names the folder.
  - Error path. `doctor --repo` on a folder that is not a git repo exits 2. Stdout is empty, and stderr ends with the `conv-map:` message.
  - Integration. For a repo with a finished index, the index line holds the state that `index.status` returns, and the exit code is 0. The same holds for a repo that needs a rebuild.
  - Edge. With fake `claude` and `grok` programs on a temporary PATH, both show as `found` with their paths. `codex` shows as `not found`. The exit code does not change.
  - Edge. With a fake `conv-map` program on a temporary PATH, the command line says `found` with its path. With none, it says `not found` and names `uv tool update-shell`. The exit code does not change.
  - Edge. After `doctor` on a repo with no index, no `.conv-map/` folder exists.
  - Edge. In `tests/test_cli.py`, the help text of `doctor` names its exit codes and says that it never prints the key.
- **Verification.** The suite passes with no key and no network. A person can run `conv-map doctor` in any folder and read what to do next.

### The client registration command `conv-map setup` (F-23)

- **Goal.** One command registers the server with a named client, says what it changes, and never stores the key.
- **Requirements.** Every requirement under "Client registration".
- **Dependencies.** The machine check command.
- **Files.** `src/converse_map/clients.py` (new), `src/converse_map/cli.py`, `tests/test_clients.py` (new), `tests/test_cli.py`.
- **Approach.** One table holds each client: its program, its `add` arguments, its config file, the place of the `conv-map` entry for each scope, and its remove line. The command follows the flow in High-Level Technical Design, and it reports one outcome from the table "The outcomes of `setup`". It declares its own `--repo` with no default. It prints a line with shell quoting, so a person can paste it. For Claude Code with `--repo`, the child's working folder is the repo root.
- **Execution note.** Do the manual client check below before the README work, and before the test fixtures for the config files are final. Its result fixes the Codex text, the client table, and the shape of each fake config.
- **Manual check** (before the pull request opens, for Claude Code, Codex, and Grok on this Mac). This check writes to David's own client configs and then undoes it. Ask David before the first run.
  1. Run `setup` for the client. Start the client in a subfolder of an indexed repo, with the key exported. Call `status`, and confirm the repo root and the vector lens.
  2. Run `setup` again, and confirm exit 0 and no change. For Codex, do this after the `env_vars` line is in the entry.
  3. Run the undo line, and confirm that the entry is gone.
  4. For Claude Code, do steps 1 to 3 with `--repo`. Record the key that Claude Code writes under `projects`. Confirm that a user-scope entry of the same name does not stop the run.
  5. For Claude Code and Codex, set `CLAUDE_CONFIG_DIR` or `CODEX_HOME` to a scratch folder, and record which file the client writes.
  6. Record for each client its version, the working folder it used, and whether the server got the key.
- **Patterns to follow.** `walk.child_env` and `walk._git` for a child process with a time limit. The temporary home folder that `tests/conftest.py` gives every test.
- **Test scenarios** (in `tests/test_clients.py`, except the last). Each fake client is a small program on a temporary PATH. It records its arguments, its working folder, and the names of its environment variables, and it exits with a chosen code.
  - Happy path. `setup --client claude` runs `claude mcp add --scope user conv-map -- conv-map serve` and exits 0. The output names Claude Code, `~/.claude.json`, the undo line, and the restart step.
  - Happy path. `setup --client grok` runs `grok mcp add --scope user conv-map conv-map -- serve`. The undo line holds `--scope user`.
  - Happy path. `setup --client codex` runs `codex mcp add conv-map -- conv-map serve`. The output holds the `env_vars` line and names `~/.codex/config.toml`.
  - Secret. With a key in the environment, no argument and no output line holds its value. The fake client's environment has no `OPENROUTER_API_KEY`.
  - Happy path. `setup --client claude --repo` from a subfolder runs `claude` from the repo root, with `--scope local` and `serve --repo` and that root.
  - Edge. `setup --client claude --repo`, with the same entry at local scope for that root, exits 0. The client does not run.
  - Edge. `setup --client claude --repo`, with only a user-scope `conv-map` entry in the config, registers at local scope and exits 0.
  - Error path. `setup --client claude --repo`, with a different entry at local scope, exits 2. The remove line holds `--scope local`. With a different entry at user scope and no `--repo`, the remove line holds `--scope user`.
  - Error path. `--repo` on a folder that is not a git repo exits 2. Stdout is empty, and the client does not run.
  - Happy path. `--dry-run` with a fake client on the PATH prints the exact line and the file. It says that nothing changed, the client does not run, and the exit code is 0.
  - Error path. `--dry-run` with a different entry in the config exits 2, as the real run does. `--dry-run` with no client program on the PATH exits 1, as the real run does.
  - Happy path. `setup --client cursor` prints a block that parses as JSON. The command is `conv-map`, the args are `serve`, and the key value is `${env:OPENROUTER_API_KEY}`. No file appears in the home folder, and the exit code is 1.
  - Happy path. `setup --client vscode` prints one `code --add-mcp` line whose JSON part parses. The exit code is 1.
  - Happy path. `setup --client claude --json` prints one object and nothing else on stdout. It holds the outcome `registered`, the client, the scope, the line, the file, the undo line, and the report. The report has the shape of `doctor --json`.
  - Happy path. For each exit 1 case in this list, the JSON object holds the outcome from the outcome table and the exact line. For a print-only client, a missing program, and a container, it holds the right `reason`.
  - Edge. With the same entry already in the client's config, `setup` exits 0 and says so. The client does not run. This holds for all three clients.
  - Edge. A Codex entry with the same program and arguments, plus `env_vars` and `tool_timeout_sec`, is the same entry: exit 0, and the client does not run. The same holds for a Grok entry with `tool_timeout_sec` and for a Claude Code entry with a `timeout`.
  - Edge. With no config file for the client, `setup` registers.
  - Error path. With a different `conv-map` entry in the config, `setup` exits 2. The message names the existing command and the remove line. The client does not run, and the file's bytes do not change.
  - Error path. With a config file that does not parse, `setup` exits 2. The message names the file and holds the exact line. It names no entry and no remove line.
  - Secret. The config holds a `conv-map` entry with a fake key in its `env`, and another server with a fake token. `setup` exits 2 and says that the entry stores the key. No output holds either value.
  - Error path. With no client program on the PATH, `setup` exits 1. Stdout holds the report and the exact line.
  - Error path. When the fake client exits 1, `setup` exits 1 and shows the client's error and the exact line.
  - Error path. With no git on the PATH, `setup` prints the report and the exact line, and it exits 1. The client does not run.
  - Edge. With no key, `setup` still registers and exits 0. The report shows the key as `missing`.
  - Edge. A fake client that never ends is stopped at the time limit, and `setup` exits 1 and prints the exact line.
  - Edge. In `tests/test_cli.py`, the help text of `setup` says that it changes another tool's settings, and it names `--dry-run`.
- **Verification.** The suite passes with no key and no network, and it never touches a real client config. The manual check has a record for the three clients, with the `--repo` run for Claude Code.

### The install lines, the version, and the changelog (F-23)

- **Goal.** One file holds the install lines, and one number is the version everywhere.
- **Requirements.** One install line. The line names Python 3.12. pipx works too. Upgrade and uninstall. One version. One source for the install lines. A changelog.
- **Dependencies.** None.
- **Files.** `docs/install-lines.json` (new), `CHANGELOG.md` (new), `pyproject.toml`, `uv.lock`, `tests/test_install_lines.py` (new).
- **Approach.**
  1. Set the version to 0.2.0. Widen the upper bound of `uv_build` in `pyproject.toml` to `<0.14`, as the uv release notes say.
  2. When David says yes to the license question under Decisions for David, add `LICENSE` to the license files of the package. Without his yes, the package metadata does not change.
  3. Write `docs/install-lines.json` with the keys in the table "The keys of `docs/install-lines.json`". Pull request one writes every key except the Docker keys.
  4. Write `CHANGELOG.md` with one section for 0.2.0.
- **Patterns to follow.** The README table test in `tests/test_walk.py`, which proves that a README copy matches the code.
- **Test scenarios** (in `tests/test_install_lines.py`):
  - Happy path. The version in the file equals the version in `pyproject.toml` and the top version in `CHANGELOG.md`.
  - Happy path. Each line under `sources.git` holds the repo URL from the file and the tag of that version, and it names Python 3.12. The lines under `lines` are outside this check.
  - Happy path. Every install and uninstall line in a README code block is a line in the file.
  - Happy path. Every line of the active source and every line under `lines` appears in a README code block.
  - Edge. The file has one source, `git`, and `active_source` names it. The README shows no line that installs from PyPI.
  - Edge. The file holds no key and no line that sets one.
  - Error path. The compare function, given a README text with one changed install line, reports that line. This proves that the test can fail.
- **Verification.** The suite passes. `uv build` still gives one pure wheel. With David's yes on the license, the sdist holds `LICENSE`.

### The clean-machine check (F-23)

- **Goal.** A fresh machine runs the documented lines and gets a working `status` call.
- **Requirements.** A clean-machine check runs the documented install lines, the upgrade steps, and the uninstall lines. The default suite needs no key, no network, and no Docker.
- **Dependencies.** The two commands and the install lines.
- **Files.** `scripts/mcp_status_check.py` (new), `tests/test_mcp_status_check.py` (new), `.github/workflows/install.yml` (new).
- **Approach.** The script starts a server command, sends the three protocol messages for one `status` call, prints the state, and exits 0. Any failure exits 1 with a reason. The workflow runs on `ubuntu-latest`, on a pull request that touches its inputs, on a tag, and by hand. It has `contents: read` only. Each action that is not from GitHub is pinned to a full commit (shared decision 11). Its steps:
  1. Install the current uv and ripgrep, and give git the job's token for this repo.
  2. Read the lines from `docs/install-lines.json`. On a tag, run them as written. On a pull request, put the head commit of the pull request in place of the tag.
  3. Run the install line. Then run `conv-map --version` and `conv-map doctor` with a stub key.
  4. Run `conv-map setup --client claude --dry-run`. The runner has no `claude`, so the step expects exit 1 and the registration line in the output.
  5. Make a small git repo, and run the script against `conv-map serve`.
  6. Prove the uv upgrade. Uninstall, then install an older commit: the base of the pull request, or the tag before this one. Run the install line over it, and confirm that `conv-map --version` prints the new version.
  7. Run the uv uninstall line, and confirm that the command is gone.
  8. Do the install and version steps with the pipx install line. Prove the pipx upgrade the same way, with the pipx uninstall line and then the pipx install line. Then run the pipx uninstall line, and confirm that the command is gone.
  9. Run the pipx steps once more with `PIPX_DEFAULT_BACKEND=pip`, so the job tests both pipx backends. A pipx that does not know the variable ignores it.
  10. Run the install line once more with a Python that uv manages, and confirm that `doctor` passes.
- **Execution note.** This is packaging. The proof is the job's own run, not unit coverage. If the first tag has no older tag, step 6 on that tag run uses the commit before the version change. When the older commit has the same version, the log says that step 6 proved only the exit code.
- **Patterns to follow.** `scripts/openrouter_live_check.py` and `tests/test_live_check.py` for a script with its own tests. The raw protocol lines in `tests/test_server.py`.
- **Test scenarios** (in `tests/test_mcp_status_check.py`):
  - Happy path. Against `python -m converse_map serve --repo` and the fixture repo, the script exits 0 and prints the state `missing`.
  - Error path. Against a command that exits at once, the script exits 1 and says that the server closed.
  - Error path. Against a command that prints a line that is not JSON, the script exits 1 and quotes no more than that line.
  - Edge. Against a command that never answers, the script stops at its time limit and exits 1.
- **Verification.** The job is green on the pull request head. Its log shows the uv version, the Map version before and after each upgrade, the `doctor` report, and the state from the `status` call.

### The README Quickstart and the native reference (F-23)

- **Goal.** A new person reaches a working `status` call from the first screen of the README.
- **Requirements.** A Quickstart in three steps at the top. The long reference stays below it. A second user can install while everything is private.
- **Dependencies.** Every unit above.
- **Files.** `README.md`, `STATUS.md`, `docs/plans/INDEX-release.md`, `tests/test_install_lines.py`, `tests/test_clients.py`.
- **Approach.**
  1. Add "Quickstart" after the first paragraph. Step one is the uv install line. Step two is `conv-map setup --client claude`, with the other client names. Step three is to restart the client and ask it to call `status`. One line below says that meaning search needs a key and one `conv-map index` run. The person runs it in a terminal, or asks the agent to call the `index` tool. The run sends code to OpenRouter and costs money, and its result reports the tokens and the cost.
  2. Put two short sentences under step one. The first says: "The repo is private. You need access to it, and if git asks for a password, use the SSH line under Install." It goes away when the repo is public. The second keeps today's hint: if the shell cannot find `conv-map`, run `uv tool update-shell` and open a new terminal.
  3. Rewrite "Install" as the reference. It says what Map needs. It holds the uv and pipx lines, the uninstall lines, and the checkout line for a contributor. It says how to upgrade: run the uv install line again, or run the pipx uninstall line and then the pipx install line. It names the access that a second user needs while the repo is private.
  4. In "Use from an agent", make `setup` the main way. Keep each manual line as the reference. Add Codex, Cursor, and VS Code. Add `--scope user` to the Grok lines. Add the Codex time-limit settings to the timeout notes. Their two default values are quoted from the Codex docs, so the README shows them only on David's yes (see Decisions for David). Add the recorded client check.
  5. Add `doctor` and `setup` to "Commands and exit codes". The exit-code table gets their rows. For `doctor`, exit 1 means that the report printed and a required part does not pass. For `setup`, exit 1 means that it printed the line and registered nothing.
  6. Say that the supported native platforms are macOS on Apple silicon and Linux, and that WSL is not verified.
- **Test scenarios.**
  - Integration, in `tests/test_clients.py`. For each client, the manual line or block in the README equals what `setup --dry-run` prints.
  - Integration, in `tests/test_install_lines.py`. The Quickstart holds the install line and `lines.setup` from the file.
- **Verification.** A person who reads only the Quickstart can install, connect, and get a `status` answer. No README line claims that the package or the repo is public (shared decisions 1 and 6).

### Pull request two: the container and the release workflow (F-23)

Waits on: pull request one, merged. Its units change files that pull request one creates.

This is a separate pull request because AGENTS.md sends every change through a pull request that David reviews. One pull request with both parts is too large to review well in one sitting.

### The image, its entry point, and the wrapper (F-23)

- **Goal.** The commands and the server run from an image on a mounted repo, and the wrapper makes that one short command.
- **Requirements.** Every requirement under "The container".
- **Dependencies.** Pull request one.
- **Files.** `Dockerfile` (new), `.dockerignore` (new), `docker/entrypoint.sh` (new), `docker/conv-map-docker` (new, the wrapper), `src/converse_map/doctor.py`, `src/converse_map/clients.py`, `docs/install-lines.json`, `tests/test_docker_files.py` (new), `tests/test_doctor.py`, `tests/test_clients.py`, `tests/test_install_lines.py`.
- **Approach.**
  1. The build stage copies the pinned uv binary, `pyproject.toml`, `uv.lock`, and `src/`. It also copies each file that `pyproject.toml` names as `readme` or in `license-files`. It runs `uv sync --locked --no-editable` with no dev group, and it compiles the bytecode.
  2. The last stage adds git and ripgrep, the virtual environment, the entry point, and the wrapper. It sets `CONV_MAP_CONTAINER=1`, a home folder that any user can read, and the system git config for the excludes path. It takes no build argument and no variable for the key.
  3. `.dockerignore` excludes everything, then lets in only the files that the build stage copies.
  4. The entry point does four things in order. It prints the wrapper for `docker-wrapper`. As root, it switches to the owner of the working folder. For `index` or `serve`, with no excludes file mounted and no `CONV_MAP_GLOBAL_EXCLUDES=none`, it prints the message and exits 2. Then it runs `conv-map` with the arguments.
  5. The wrapper takes the start folder from `--repo` or from the current folder. It walks up to the folder that holds `.git`. It mounts that folder at the same path and keeps the start folder as the working folder. When no folder holds `.git`, it mounts nothing, so a client that starts in the home folder does not share that folder. `conv-map` then reports the folder itself. It adds `--rm`, `-i`, `--init`, the key by name, and the excludes mount when the host has that file. When the host has no such file, it adds `-e CONV_MAP_GLOBAL_EXCLUDES=none`. One variable names the image. Its default is `conv-map` with the package version as the tag, unless a build argument sets another name. The file is `docker/conv-map-docker` in the repo, and a person installs it on the PATH as `conv-map`.
  6. `doctor` and `setup` read `CONV_MAP_CONTAINER`, as the Key Technical Decisions say. `doctor` also says whether the excludes file is mounted.
  7. `docs/install-lines.json` gets the four Docker keys. `lines.docker_build` builds from the git URL at the tag. `lines.docker_wrapper` installs the wrapper. `lines.docker_run` is the raw run line. `lines.docker_uninstall` removes the image.
- **Execution note.** Start with a manual check on Docker Desktop for macOS, before the entry point is final. Run a throwaway container on a mounted repo as root and with `--user`. Record the owner that each one sees, and whether git's check fires. Record whether two `index` runs meet the run lock, and whether `status` reads the index. If the owner switch does not work there, stop and ask David.
- **Patterns to follow.** The uv Docker guide under Sources. The common entry point shape that starts as root and then drops to another user.
- **Test scenarios** (in `tests/test_docker_files.py`, with a fake `docker` program on a temporary PATH that records its arguments; no test starts Docker):
  - Happy path. From a repo root, the wrapper calls `docker run` with `--rm`, `-i`, and `--init`, and with no `-t`. The mount source and the mount target are both the repo root.
  - Secret. With a key in the environment, the arguments hold `-e` and `OPENROUTER_API_KEY` with no value. The key's value is in no argument.
  - Happy path. From a subfolder, the mount is the repo root, and the working folder is the subfolder.
  - Happy path. With `--repo` and another repo, the mount is that repo's root.
  - Edge. In a folder outside any repo, the arguments hold no repo mount, and the working folder is that folder. The wrapper adds no error of its own.
  - Edge. A repo path with a space reaches `docker` as one argument.
  - Happy path. With a global excludes file in the temporary home, the arguments hold one read-only `--mount` to the fixed path. With no such file, they hold no mount, and they hold `-e CONV_MAP_GLOBAL_EXCLUDES=none`. With `core.excludesFile` set, the wrapper mounts that file.
  - Edge. With the image variable set, the wrapper uses that image.
  - Edge. The default image tag in `docker/conv-map-docker` equals the version in `pyproject.toml`.
  - Edge. `sh -n` accepts the wrapper and the entry point.
  - Edge. The first rule of `.dockerignore` excludes everything, and `.env` is not let back in.
  - Edge. The `Dockerfile` names the trixie base, installs with the lock and `--no-editable`, and holds no `ARG` or `ENV` for the key.
  - Edge. The build stage copies each file that `pyproject.toml` names as `readme` or in `license-files`, and `.dockerignore` lets each one in. The check function, given a `Dockerfile` text with one copy removed, reports that file.
  - Edge, in `tests/test_doctor.py`. With `CONV_MAP_CONTAINER=1`, the client lines and the command line say `not checked`, and the excludes line says whether the file is mounted.
  - Edge, in `tests/test_clients.py`. With `CONV_MAP_CONTAINER=1` and a fake `claude` on the PATH, `setup` prints the line, exits 1, and does not run the client. The JSON reason is `container`.
  - Integration, in `tests/test_install_lines.py`. Every Docker line in a README code block is a line in the file. Each Docker line that names the image holds the version of the file as the image tag.
- **Verification.** The suite passes with no Docker. The manual macOS check has a record. A person can build the image, install the wrapper, and run `conv-map status` in a repo.

### The image smoke job (F-23)

- **Goal.** A real container proves each answer in the container table.
- **Requirements.** A separate CI job builds the image and runs a smoke test with a stub key. An image runs the commands. Written files belong to the user. Results name host paths. Two architectures.
- **Dependencies.** The image, its entry point, and the wrapper.
- **Files.** `docker/smoke.sh` (new), `.github/workflows/image.yml` (new).
- **Approach.** One script holds the checks, so the CI job and a person on a Mac run the same thing. The workflow builds the image on `ubuntu-24.04` and on `ubuntu-24.04-arm`, then runs the script on each. Both architectures then run on one OS version. It runs on a pull request that touches the image inputs, by hand, and when `release.yml` calls it. It has no tag trigger, and it has `contents: read` only. Each action that is not from GitHub is pinned to a full commit (shared decision 11). Every run uses the key `stub`, and the key never goes to `docker build`. A check of the wrapper goes through the wrapper. Every other check uses the raw line with `--network none`.
- **Execution note.** The proof is the job's own run. Each check below must be able to fail: break the thing once by hand, and see the script fail. Each smoke repo holds only a lockfile, so its `index` run embeds nothing and sends nothing. No check indexes a person's repo (shared decision 4).
- **Test scenarios** (the checks in `docker/smoke.sh`, in this order):
  - Happy path. `--version` prints the version in `pyproject.toml`.
  - Happy path. `doctor --json` shows SQLite 3.42 or newer, git, ripgrep, and the key as `ok`, and the clients as `not checked`. The output does not hold `stub`.
  - Integration. In a repo that holds only a lockfile, the raw line with `--network none` runs `index` and exits 0. This check runs first of the `index` checks. It proves that the smoke index calls no network.
  - Integration. In a second such repo, `index` through the wrapper exits 0. Every file under `.conv-map/` has the caller's uid and gid. `status` then says `ready`.
  - Integration. On that index, the raw line with `--network none` and no key runs `search` with a plain question. It exits 0, the `keyword` lens says `answered`, and the `vector` lens says `skipped`.
  - Integration. The raw line with `--user` and the caller's ids gives the same owner.
  - Error path. With `--user` and another uid, `status` exits 2 with git's ownership message, and no file appears.
  - Integration. `status --json` names the repo by its host path.
  - Integration. After a source file is added, `exact` finds a string in it, and the hit path is relative to the repo root.
  - Integration. An untracked file that only the global excludes file hides gives no `exact` hit through the wrapper. With the raw line and no mount, `exact` finds it, and `doctor` says that the file is not mounted. A raw `index` run and a raw `serve` run, each with no mount and no `CONV_MAP_GLOBAL_EXCLUDES=none`, exit 2 before `conv-map` starts, and each writes nothing in the repo. With the variable set to `none`, the raw `serve` run starts.
  - Integration. `scripts/mcp_status_check.py` calls `status` through the wrapper's `serve`. The container then exits, and `docker ps -a` shows none left.
  - Secret. The image config has no `OPENROUTER_API_KEY`, and `docker history` does not hold that name.
  - Happy path. `docker-wrapper` prints a script that `sh -n` accepts.
  - Edge. The script prints the image size for the job summary.
- **Verification.** The job is green on both architectures. A measured size is in the job summary, and nowhere else until the README cites it with its date.

### The release workflow, with no publish job (F-23)

- **Goal.** A tag proves the wheel and the image, and no workflow of this plan can publish.
- **Requirements.** A version tag builds the wheel and the image. Nothing publishes without David.
- **Dependencies.** The clean-machine check and the image smoke job.
- **Files.** `.github/workflows/release.yml` (new), `tests/test_release_workflow.py` (new).
- **Approach.** The workflow follows the release diagram.
  1. It runs on a `v*` tag, on a pull request that changes `release.yml`, and by hand. Every run does the build jobs and the check jobs.
  2. On a tag only, the first step fails when the tag differs from the package version.
  3. The wheel job builds the wheel and the sdist with `uv build`. It installs the wheel on a clean runner, and it runs `doctor` and the `status` script. It keeps both files as a workflow artifact.
  4. The image job calls `image.yml`. So one tag gives one build and one smoke run for each architecture.
  5. The workflow has `contents: read` only. It has no publish job, no `id-token: write`, no `packages: write`, and no registry login.
  6. Each action that is not from GitHub is pinned to a full commit, as in `install.yml` and `image.yml` (shared decision 11).
- **Test scenarios** (in `tests/test_release_workflow.py`, which reads `install.yml`, `image.yml`, and `release.yml` as text):
  - Happy path. No workflow of this plan asks for `id-token: write`, `packages: write`, or `contents: write`.
  - Edge. No workflow of this plan names a PyPI secret, a registry login, or a push of an image.
  - Happy path. `release.yml` has the tag trigger, the pull request trigger on its own path, and the hand start. `image.yml` has no tag trigger.
  - Error path. The check function, given a workflow text with `packages: write` added, reports that file. This proves that the test can fail.
- **Verification.** The pull request run of `release.yml` shows the build jobs and the check jobs green on the head of pull request two. The run list shows no publish job, because none exists. After the merge, David's `v0.3.0` tag run shows the version step green.

### The README container and release sections (F-23)

- **Goal.** A person can choose Docker with open eyes, and a second user knows how to get a build.
- **Requirements.** The README says when Docker is the wrong choice. A second user can install while everything is private.
- **Dependencies.** Every unit of pull request two.
- **Files.** `README.md`, `CHANGELOG.md`, `pyproject.toml`, `uv.lock`, `docs/install-lines.json`, `docker/conv-map-docker`, `STATUS.md`, `docs/plans/INDEX-release.md`.
- **Approach.**
  1. Set the version to 0.3.0 in `pyproject.toml`, in `docs/install-lines.json`, and in the default image tag of the wrapper. Add its section to `CHANGELOG.md`. If the plugin of F-26 (setup and usage skills) is in `main` by then, the same commit changes two more files. They are `plugins/conv-map/.claude-plugin/plugin.json` and the install line in the setup skill. The tests of that plan fail until both change.
  2. Add "Run in Docker" after "Use from an agent". It holds the build line for a private repo, the wrapper install, and the raw run line. It says to run the raw line at the repo root.
  3. Say how to register a client: with the wrapper on the PATH as `conv-map`, use the native line for that client. The section holds no raw `docker run` registration line.
  4. Say how to upgrade and uninstall. To upgrade, build the image at the new tag, and install the wrapper again. To uninstall, delete the wrapper and run `lines.docker_uninstall`. Say that the wrapper and the native tool are both named `conv-map`, so a person uninstalls the native tool first.
  5. Add the time-limit notes. End with the limits and the list of when to use the native install.
  6. Add what leaves the machine in Docker: the same data as native. Add where the key is: Docker keeps it in the container's config until the container is removed, and `docker inspect` shows it. Say that the native install suits a shared or server machine better.
  7. Add the results of the macOS check, with its date and the Docker version. Say that SELinux hosts, rootless Docker, and Podman are not verified.
  8. Add a short "Releases" section after "Docs" (shared decision 12): a tag gives a checked wheel and image, `CHANGELOG.md` lists the changes, and nothing is on a public registry.
- **Test expectation.** None of its own. The install-lines test and the registration test cover the lines, and the rest is prose.
- **Verification.** Every Docker line in the README comes from `docs/install-lines.json`. No measured number appears without its date and its command (shared decision 5). A quoted client limit appears only on David's yes, with its source and its check date.

---

## Verification Contract

| Gate | How | When |
|---|---|---|
| Suite with no key, no network, and no Docker | `uv run pytest` | After each unit, and on each pull request head |
| Install lines, version, and changelog agree | `tests/test_install_lines.py`, inside the suite | Every suite run |
| Registration lines agree with the README | `tests/test_clients.py`, inside the suite | Every suite run |
| No workflow of this plan can publish | `tests/test_release_workflow.py`, inside the suite | Every suite run, from pull request two |
| Clean-machine check | `.github/workflows/install.yml` | On a pull request that touches its inputs, on a tag, and by hand |
| Image build and smoke test | `.github/workflows/image.yml`, which runs `docker/smoke.sh` | On a pull request that touches the image inputs, by hand, and when `release.yml` calls it |
| Release build and check | `.github/workflows/release.yml` | On a pull request that changes it, on a tag, and by hand |
| Client check | Manual, for Claude Code, Codex, and Grok, with a `--repo` run for Claude Code. Results go into the README. | Before pull request one opens |
| macOS container check | Manual, with `docker/smoke.sh` on Docker Desktop. Results go into the README. | Before pull request two opens |
| Review gate | The review gate in AGENTS.md: `/ce-code-review`, then `/fit-review`, then `/cubic-loop` in local mode. AGENTS.md has named `/fit-review` since 2026-11-10. | On each pull request head commit |
| CI | `.github/workflows/test.yml` | On each pull request, and on a push to `main` |

Each acceptance sentence of F-23 (install in one step) in docs/PRD.md, with its unit and its check:

| Acceptance sentence | Implementation unit | Check |
|---|---|---|
| "One documented command installs `conv-map` from a package source." | The install lines, the version, and the changelog. The clean-machine check. | `install.yml` runs the install line, then `conv-map --version`. `tests/test_install_lines.py` ties the README to the file. |
| "One command reports what is missing: git, ripgrep, the key, and the index." | The machine check command `conv-map doctor` | `tests/test_doctor.py`: one error-path test for each of git, ripgrep, and the key, and the index tests. `install.yml` runs `doctor`. |
| "It never prints the key." | The machine check command `conv-map doctor` | The secret test in `tests/test_doctor.py`. The smoke check that the output does not hold `stub`. |
| "One command registers the MCP server with a named client, or prints the exact line when it cannot." | The client registration command `conv-map setup` | `tests/test_clients.py`: the happy paths, and each exit 1 case with its line. The manual client check. |
| "A container image runs `index`, `search`, `exact`, and `serve` on a mounted repo, and the files it writes belong to the user." | The image, its entry point, and the wrapper. The image smoke job. | `docker/smoke.sh` runs each of the four and compares the owner of each written file. `image.yml` runs it on both architectures. |
| "The key never lands in a config file or in an image." | The client registration command. The image, its entry point, and the wrapper. | The secret tests in `tests/test_clients.py` and `tests/test_docker_files.py`. The smoke check of the image config and history. The limit for a container's own config is under Decisions for David. |
| "Nothing goes to a public registry until David says so." | The release workflow, with no publish job | `tests/test_release_workflow.py`. The pull request run of `release.yml`. |

---

## Definition of Done

- One documented line installs `conv-map` from the git URL at a tag, with no checkout. The pipx line, the upgrade steps, and the uninstall lines are documented, and the install job runs them.
- `conv-map doctor` reports Python, SQLite, git, ripgrep, the key, the index, the `conv-map` command on the PATH, the excludes file, and the clients. It never prints the key. It exits 0, 1, or 2 as this plan says, and its state words match the state table.
- `conv-map setup --client NAME` registers with Claude Code, Codex, and Grok through each client's own command. It prints for Cursor and VS Code. It refuses a different existing entry at the scope that it writes to, and it prints the undo line.
- A dry run of `setup` gives the exit code of the real run. The exit code of `setup` is 0 only when the entry is registered, or when a dry run would register it. Each exit 1 outcome prints the exact line.
- No registration, no image layer, and no file that Map writes holds the key's value. The README says that Docker keeps the value in the container's config until the container is removed.
- The image runs `index`, `search`, `exact`, `status`, `doctor`, and `serve` on a mounted repo, on amd64 and arm64, and the smoke job runs each one. Files under `.conv-map/` belong to the repo's owner.
- The wrapper makes each client's Docker registration line the same as the native line.
- `docs/install-lines.json` is the only place that the README, the site, and the skills take the install lines and the repo URL from. A test fails when the README differs.
- The version is the same in `pyproject.toml`, `docs/install-lines.json`, `CHANGELOG.md`, and the default image tag of the wrapper. The release workflow checks the tag.
- The release workflow builds and checks the wheel and the image on a tag. No workflow of this plan has a publish job or a publish permission, and a test proves it.
- The README opens with a three-step Quickstart. The long reference stays. The README says when Docker is the wrong choice.
- The manual client check and the manual macOS check each have a dated record in the README.
- No new runtime dependency. No test uses a real key or the network, and the default suite starts no container. The diff holds no debug code and no abandoned attempts.
- Nothing is on PyPI or on a container registry. A publish is a follow-up that David confirms for one target.
- The review gate passed on each pull request head. `STATUS.md` and docs/plans/INDEX-release.md are up to date. If the result differs from F-23 (install in one step) in docs/PRD.md, that doc changes in the same commit.

---

## Open Questions

All of these are deferred to the work. None blocks the start of pull request one.

- **Does the installed Codex pass the key only with `env_vars`?** The Codex source on its main branch says so. The manual check confirms it on the installed version. If the server gets the key without the line, `setup` drops the `env_vars` step for Codex.
- **Do Claude Code and Grok pass the key?** The README assumes it. The manual check records it. If one does not, its line names the variable by reference, never by value.
- **Which key does Claude Code write under `projects` for a local-scope entry?** The docs say "that project's path". The manual `--repo` run records the exact key, before the test fixtures are final.
- **Do `CLAUDE_CONFIG_DIR` and `CODEX_HOME` move the config file?** `walk.child_env` passes both to the client. The manual check records which file the client writes. `setup` then reads the same place.
- **Does Claude Code count a `--repo` entry and the plugin entry of F-26 (setup and usage skills) as one server?** The docs say that the match is by command. Whether the arguments count is not verified. The F-26 client check answers it.
- **Which owner does Docker Desktop for macOS report for a mounted file?** The manual check answers it before the entry point is final.
- **Do the run lock and WAL mode work on the macOS file share?** The same manual check answers it. If not, the README says that Docker on macOS can read an index and cannot build one.
- **Does a native install work on an Intel Mac?** `cryptography` 50 has no wheel for it. Until a run proves a native install, the README sends an Intel Mac to Docker.
- **Does a Python that uv manages pass `doctor`?** The install job answers it. Then the SQLite line of `doctor` can name that fix.
- **Does `setup` find the existing entry through the config file for every client version?** The client check confirms the file and the key names for each of the three clients.
- **Which pipx does the CI runner have?** The install job prints its version. The upgrade steps work on both pipx backends.

---

## Decisions for David

Each one names a recommendation. Pull request one goes on with either answer. David answered the question on the key in Docker on 2026-12-02.

- **Do you accept that Docker keeps the key in the container's own config while a container exists?** A container can get the key only through its environment or through a file. Recommendation: accept it for the Docker path, and let the README say it. `--rm` removes the container at exit, and a person with access to Docker already has full access to the machine. If you say no, the image cannot run `index`, and F-23 (install in one step) in docs/PRD.md changes first. A yes also needs one more clause in two texts, in one commit. They are shared decision 3 in docs/plans/INDEX-release.md and the acceptance sentence of F-23 on the key in docs/PRD.md.
  **Decided on 2026-12-02: accepted,** with three rules: the wrapper always uses `--rm`; the key goes in by name only (`-e OPENROUTER_API_KEY`), never in the image, the Dockerfile, or a Compose file; and the README says that `docker inspect` shows the key while the container exists, and that the native install suits a shared or server machine better.
- **Is a publish job built before you confirm its target?** Recommendation: no. No run in this work can prove a publish job, and the PyPI job cannot run while the repo is private. So the workflows of this plan have no publish permission, and each publish job is a small pull request on the day you confirm its target. The other choice is a gated job now, as the deploy job of F-25 (the project site) has. It saves one pull request later, and it ships a job that no run has tested. Shared decision 11 says why the two plans differ.
- **When does `converse-map` go to PyPI?** Recommendation: not before the repo is public. The sdist and the project page publish the source and the whole README. That README names Miela and says that the repo is private. The PyPI publish job is a small pull request on the day you confirm that target.
- **Do you accept that someone can take the PyPI name first?** `converse-map` and `conv-map` are both free on 2026-11-10, and a pending publisher does not hold a name. Recommendation: accept it, and check the name again on the day the repo goes public. The only way to hold the name now is to publish the code now.
- **Does the image go to the GitHub container registry as a private package, and when is its publish job built?** Recommendation: yes to the private package, after the 0.3.0 tag. Build the publish job then, as a small pull request, so its first run proves it. Until then, a second user builds the image from the git URL with one command. If you want the push right after the tag, say so. Pull request two then gets that one job, with a hand start and a typed confirm.
- **Who pushes each tag, and when?** Recommendation: you push `v0.2.0` after the first pull request merges, and `v0.3.0` after the second. The install line in the README names the tag, so the line fails until that tag exists.
- **How does a second user get access?** On a personal repo, the only level is collaborator. A collaborator can push and can start a workflow by hand. So a collaborator can add a publish job on a branch and push a private image without you. Recommendation: add a person only when you trust that person with this, and protect `main`. Two other ways exist. You can hand over a built wheel and image. You can move the repo to an organization, which has a read-only role.
- **Do the three new workflows run while the repo is private?** In a private repo they use the account's included Actions amount, then they cost money. A Linux minute costs $0.006, and a macOS minute costs $0.062. Recommendation: yes for the Linux jobs, on changed paths and on tags only. Add the macOS jobs when the repo is public, because standard runners are free there.
- **Does the MIT text ship inside the package?** `pyproject.toml` already says MIT, and the README says that MIT is the intended license. Recommendation: yes. A person who gets a wheel then gets the license with it. Pull request one adds the file to the package only after your yes.
- **Can the README quote the default time limits of Codex?** The Codex docs give 10 seconds to start a server and 60 seconds for a tool call. Map did not measure them, and shared decision 5 says that a number is measured or it is absent. The README on `main` already quotes such limits for Claude Code and Grok. Recommendation: yes, with the source and the check date next to each number. docs/plans/INDEX-release.md asks the same question for all plans, and one answer covers this one. Without your yes, the README names the two settings, links to the Codex docs, and shows no number.
- **Which account holds the public package and image?** Recommendation: keep `davidteren` until the repo moves. The later publish job reads the owner from the repo, so a move changes no code.
