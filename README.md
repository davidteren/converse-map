# Converse Insights Map

**What.** Converse Insights Map (Map for short, command `conv-map`) gives a coding agent one call for the context of a repo. The call should return the place in the code, who uses it, what else moves, and the requirement when one was provided. The first build answers by meaning, by exact text, and, when a language server is installed, by symbol. The full picture is [docs/CONTEXT.md](docs/CONTEXT.md).

## Quickstart

1. Install the command. You need git and uv, and uv finds or downloads Python 3.12.

   ```sh
   uv tool install --python 3.12 git+https://github.com/davidteren/converse-map@v0.2.0
   ```

   The repo is private. You need access to it, and if git asks for a password, use the SSH line under [Install](#install). If the shell cannot find `conv-map`, run `uv tool update-shell` and open a new terminal.

2. Check the machine and connect your agent. The command prints what the machine lacks, then runs the client's own `mcp add` command. The other client names are `codex`, `grok`, `cursor`, and `vscode`.

   ```sh
   conv-map setup --client claude
   ```

3. Restart the client, and ask the agent to call the `status` tool. It names the repo and the state of its index.

Exact search works now, with ripgrep on the PATH. Meaning search needs `OPENROUTER_API_KEY` in the environment and one index run. Run `conv-map index` in a terminal, or ask the agent to call the `index` tool. The run sends the repo's code to OpenRouter and costs money, and its result reports the tokens and the cost. `conv-map doctor` shows the state of each part at any time.

**Name.** Map is part of the Converse Insights family. It was called CodeGrasp until November 2026. The package is `converse-map`, the command and the MCP server are `conv-map`, and the index folder is `.conv-map/`. An index under the old `.codegrasp/` folder is not read. To keep it, rename the folder with `mv .codegrasp .conv-map` before you run any `conv-map` command. If `.conv-map/` already exists, it holds a newer index: keep it and skip the move, or move it aside first, because `mv` puts the old folder inside an existing one. If `conv-map status` then says the index needs a rebuild, run `conv-map index --rebuild`. If you installed or registered the old tool, run `uv tool uninstall codegrasp`, `claude mcp remove codegrasp`, `grok mcp remove codegrasp`, and `codex mcp remove codegrasp`, then install and register `conv-map` as [Use from an agent](#use-from-an-agent) shows. Agents then see the tools as `mcp__conv-map__status`, `mcp__conv-map__search`, `mcp__conv-map__exact`, and `mcp__conv-map__index`.

**Why.** The miss is cheaper to catch in an early stage than on the pull request. The lifecycle may be Compound Engineering, spec-driven development, or another agentic lifecycle. Map is the piece that should replace Augment for "where is this handled," but only after the same questions show it is equal or better on hits, speed, and tokens. The skills of that lifecycle stay outside this repo.

**Where it sits.** The agent already has an internal harness. That harness can change when the model changes. Map serves the external harness a team writes: a few skills, each pointed at one input. One example is Ablefy's spec-driven set: brainstorm, spec, implement epic, verify epic, and init docs. Many checks run under those names. The engineer recalls the names and the next step.

**How.** A local MCP server indexes the code and the docs in one checkout. Exact search uses ripgrep. Symbol lookup uses a language server, not IntelliJ. A team can later host that index on a stronger machine and refresh it when a branch is merged.

## Status

Phase 1 is in progress. The `conv-map index`, `conv-map status`, `conv-map search`, and `conv-map exact` commands run, and `conv-map serve` exposes those four to an agent. `conv-map doctor` checks the machine, and `conv-map setup` connects an agent client. [CHANGELOG.md](CHANGELOG.md) lists the changes in each version. Symbol lookup is not built yet. The build order is in [docs/plans/INDEX-phase-1.md](docs/plans/INDEX-phase-1.md).

The 2025 attempt is not this product. It tried to run a large embedding model on the Mac, then stopped. That history is on the branch `archive/2025-qodo-local-model`. Do not build on that code. The lesson is in the product requirements: use an embedding API, and split code by syntax.

The GitHub repo is private. The intended license, when David opens it, is MIT.

## Install

Map needs git and uv. uv finds or downloads Python 3.12. Exact search also needs ripgrep (`brew install ripgrep`, or `apt-get install ripgrep`). Meaning search needs SQLite 3.42 or newer in that Python, and an `OPENROUTER_API_KEY`. Run `conv-map doctor` to see what the machine lacks. The supported platforms are macOS on Apple silicon and Linux. WSL is not verified, and Windows is not supported.

Each line installs from the git URL at a release tag, with no checkout. The tag exists after the release of that version. The lines live in `docs/install-lines.json`, and a test keeps this section the same.

With uv:

```sh
uv tool install --python 3.12 git+https://github.com/davidteren/converse-map@v0.2.0
```

The same line with the SSH address, when git asks for a password over HTTPS:

```sh
uv tool install --python 3.12 git+ssh://git@github.com/davidteren/converse-map@v0.2.0
```

With pipx:

```sh
pipx install --python 3.12 git+https://github.com/davidteren/converse-map@v0.2.0
```

The pipx line needs Python 3.12 on the PATH. If `python3.12 --version` fails, run `uv python install 3.12`, or use the uv line, which finds or downloads Python itself. The pipx line was checked with pipx 1.14.0.

uv and pipx put the `conv-map` command in `~/.local/bin`. If the shell cannot find the command, run `uv tool update-shell` and open a new terminal.

**Access while the repo is private.** A second user needs to be a collaborator on the GitHub repo, and git credentials for GitHub. `gh auth login` sets up the HTTPS credentials. The SSH line uses your SSH key.

**Upgrade.** With uv, run the install line again. It names the newest tag. With pipx, run the uninstall line, then the install line. After an upgrade, restart the agent client.

**Uninstall.**

```sh
uv tool uninstall converse-map
pipx uninstall converse-map
```

**From a checkout**, for a contributor:

```sh
uv tool install --editable .
```

## First index

Build the first index in a terminal, or ask the agent to call the `index` tool. `index` needs an OpenRouter key in the environment, because it embeds each chunk through OpenRouter:

```sh
export OPENROUTER_API_KEY=...   # your own key; Map never prints or stores it
cd path/to/your/repo
conv-map index
conv-map status
```

With no key, `index` exits 2 and writes nothing, not even the `.conv-map/` folder. A first build costs cents: on 2026-09-29, Miela, a Rails app of 7,384 chunks, took 106 seconds and 2.4 million tokens, for $0.29. The summary shows the real tokens and cost, or "unknown" when the API does not report them. A `--rebuild` first sends one tiny check request, which the summary does not count. Progress lines go to stderr, and stdout holds only the summary.

The index is one SQLite file, `.conv-map/index.sqlite`, at the top of the repo. The folder holds a `.gitignore` of `*`, so git ignores it (Map restores that file when it is missing or changed). It also holds `logs/`, with one log for each index run that took the run lock; the newest 10 stay. Map writes nothing else in the repo. A later run splits only new and changed files again, and it drops files that are gone. To start from scratch, delete the `.conv-map/` folder and run `conv-map index` again.

A later run embeds only the chunks of new and changed files, so a one-line edit re-embeds that one file. If a run stops early, for example on a rate limit, the files it finished stay in the index, and the next `conv-map index` embeds only what is left. If the key is rejected during the run, or the model starts to return vectors of another length, the run stops with exit 2. The message says the run stopped partway, and it names the files finished, the chunks embedded, the tokens, and the cost.

Each index run that takes the run lock writes its own log in `.conv-map/logs/`. To find the log of a stopped run, read the end of its message. A run can stop partway: exit 1, or the partway exit 2 above. Then its message ends with the path of its own log. It names the log only while that path still holds it. A run that cannot write its log names none. When the index is `incomplete`, `status` names the latest run log. That is the newest log that is a file and not a symbolic link. Among the dated names in the folder, the last one is the newest log. To resume a stopped run, even a stopped `--rebuild`, run `conv-map index`.

A log is named by the run's UTC start time, for example `2026-10-16T19-05-12Z.log`. Sometimes that name is not later than the newest log's name. This happens for a second run in the same second, or after the clock moved back. Then the log takes one second after the newest log's time, so the names always sort in run order. The first line of the log holds the real start time and the run's options as a `conv-map index` command. Then come the progress lines after the lock, each with its time. The `--rebuild` key check comes before the lock, so it is not in the log. Last come how the run ended and the run's report, when it has one. A run cut short by Ctrl-C or an unexpected error logs only how it stopped. The log of a killed run just stops. A run refused after the lock writes its own log too. An example is a run that finds that the index needs a rebuild. So a retry never replaces the log of the run before. A run refused before the lock writes no log: no key, a failed `--rebuild` key check, or another run going. When a run makes its log, it removes the oldest logs, so the newest 10 stay. It removes only names of that form, so a file that you save there under another name stays.

## Search

```sh
conv-map search "where are invoices totalled"
conv-map search where are invoices totalled --limit 3 --json
```

`search` answers a plain question with places in the repo: a path, a line range, and a snippet. Two lenses look, and their hits are merged into one list:

- `keyword` finds chunks that share words with the question, through SQLite's full-text index. It leaves out question words such as "where", "is", and "the", and its note names the words it left out. A question of only such words leaves it nothing to search, so it is `skipped`.
- `vector` finds chunks whose meaning is close to the question. It sends the question, and only the question, to OpenRouter.

When a code file and a Markdown note or test file match about equally well, the code file ranks first. A note or test that matches clearly better still wins. A test file here is a Ruby or Python test (`_test.rb`, `_spec.rb`, `_test.py`, `test_*.py`) or any file under a top-level `test`, `tests`, or `spec` folder. Outside those folders, test files in other languages, such as `foo.test.ts`, keep their full score.

**Code first, docs second.** Map is built to find code. It also searches the Markdown files in the repo, but they rank below code that matches about as well. A hit's `kind` says which it is:

| `kind` | Content |
|---|---|
| `section` | Markdown section |
| `class`, `module`, `method`, `code` | Ruby code |
| `text` | Any other file, including code in other languages |

Map does not check whether docs and code agree. When they differ, search returns both. The agent compares them, and you decide the intended behaviour. A planned feature returns them as two groups (F-22 in [docs/PRD.md](docs/PRD.md)).

Map reads only repo files, not Confluence, GitHub issues, Jira, or other outside documents. To search those, export them to Markdown in a git repo that Map indexes.

A file on the deny list never comes back as a hit. This holds even when the deny list grew after the last index run. Quote the question, or put `--` before it, when a word in it starts with `-`.

`--limit N` sets the most hits, from 1 to 50 (default 8). Each hit carries `path`, `start_line`, `end_line`, `snippet`, `found_by` (the lenses that found it), `kind`, `name` (the symbol or heading, or null), and `truncated`. A snippet holds at most 30 lines and 2,000 characters; when it is cut, `truncated` is true, and the line range still covers the whole chunk.

Each lens reports a status:

| Status | Meaning |
|---|---|
| `answered` | The lens ran. A `note` says what it left out, or that an index run stopped early or is still running, so results may miss files. |
| `skipped` | The lens did not run. The vector lens has no `OPENROUTER_API_KEY`, or the question left the keyword lens no search words. The reason says which. The other lens still answers. |
| `timeout` | OpenRouter did not answer in time (15 seconds, two attempts). |
| `failed` | The lens could not run. The reason says why. |

Search exits 0 when at least one lens answered, 1 when none did, and 2 for bad use or bad setup, such as no index, an index that needs a rebuild, or a limit out of range. It never changes the index. If the model starts to return vectors of another length, and search meets that change first, only the vector lens fails, and it says to rebuild. Keyword hits still come back. Search never writes, so `status` keeps saying `ready` until an index run embeds a changed file and meets the new length.

## Exact search

```sh
conv-map exact "def total"
conv-map exact "RATE_LIMIT_EXCEEDED" --limit 50 --json
conv-map exact -- "--dry-run"
```

`exact` finds the lines that hold a string, with ripgrep. The string is literal and case-sensitive: `a.b*(c)` matches only those seven characters. There is no regex mode. The string must fit on one line. Quote it, and put `--` before it when it starts with `-`.

It needs ripgrep on the PATH. It needs no index and no `OPENROUTER_API_KEY`. It sends nothing over the network, and it writes nothing in the repo.

It searches the whole repo as git lists it, hidden files included. It reads the same ignore files as git, and matches them in any letter case when git's `core.ignoreCase` is on. Like git, it skips the inside of a submodule or a nested repo. Exact search and git can still disagree in two ways:

- A tracked file that an ignore rule matches is listed by git, but ripgrep skips it.
- ripgrep reads braces in an ignore pattern, such as `{a,b}.txt`, as a choice between names. git reads them as plain characters. So the two can skip different files.

Exact search never searches:

- the files on the deny list in "What Map never reads", which covers `.git/` and `.conv-map/`;
- gitignored files;
- symlinks;
- binary files. ripgrep skips a file with a NUL byte in the first block it reads, and it stops reading a file at a later NUL byte. A file that starts with a UTF-16 byte-order mark is the exception: ripgrep converts it and searches it, though the index skips it as binary.

The deny list is the only secret filter. It does not depend on ripgrep's binary check. ripgrep never opens a denied file, and Map drops a hit in a denied file as well.

Each hit is one line: `path`, `start_line` and `end_line` (the same line), `snippet` (the matched line), `found_by` (`["exact"]`), and `truncated`. A line longer than 300 characters is cut to a window that holds the first match. When the match is longer than the window, the window holds its start. Then `truncated` is true. Hits come in path order, then line order. `--limit N` sets the most hits, from 1 to 200 (default 20). When ripgrep finds more, the lens note says so.

The one lens, `exact`, reports a status:

| Status | Meaning |
|---|---|
| `answered` | ripgrep ran. Hits can be empty. A `note` says that more matches exist than the limit, or names the files or folders ripgrep could not read. The hits from the other files stay. |
| `timeout` | ripgrep did not finish in 20 seconds. When the search ran out of time, the reason says to narrow the text. When listing and checking the files did, narrowing the text will not help. |
| `failed` | ripgrep reported another error, or printed output that Map cannot read. The reason quotes it. |

Exact search exits 0 when ripgrep ran, even with no hits, and when the repo has no file to search. It exits 1 when ripgrep failed or timed out, and the result still prints with the reason. It exits 2 for bad use or bad setup: an empty string, a string with a line break, a NUL byte, or a character that is not valid Unicode, a `--limit` outside 1 to 200, a folder outside a git repo, a home folder, or no ripgrep on the PATH.

## Use from an agent

An agent calls Map through the local MCP server. The server has four tools, `index`, `search`, `exact`, and `status`. Each one returns one compact JSON text block and the same object in `structuredContent`. `search` and `exact`, when their lens answers, match `conv-map search --json` and `conv-map exact --json`. `status` matches `conv-map status --json`, and adds `estimate` when the index is missing. `index` adds `cost`, and uses the string `unknown` for tokens and cost when OpenRouter did not report them. An error sets `isError` and adds `message` and `next`. `message` is the command's sentence, except a search or an exact search where no lens answered, which says `no lens answered`. `next` is the exact next call. When `index` stops partway, `message` says how far the run got and that the next run resumes, and `report` holds the partial summary, including tokens and cost.

1. Install the command, as in the Install section.
2. Export `OPENROUTER_API_KEY` in your terminal and in the shell that starts the client. The key stays in that environment. Do not put it in a config file.
3. Ask the agent to call `index`, or build the first index in a terminal with `conv-map index`. A first build sends the repo's code to OpenRouter and costs money. The tool tells the agent to ask you first, and to start a first build or a rebuild only when you say yes in that session. The tool result reports the tokens and the cost in USD, or `unknown` when OpenRouter does not report them. A stopped build resumes on the next `index` call. A rebuild deletes the index and re-embeds every chunk. It runs only when the call sets `rebuild` to true and `confirm` to the exact string `rebuild`. When the index needs a rebuild, `index` says so and does not start until that confirm is present, even when the key is missing. The `exact` tool needs neither the key nor an index, only ripgrep.
4. Add the server with `conv-map setup --client NAME`, where NAME is `claude`, `codex`, `grok`, `cursor`, or `vscode`. It prints the machine report, names the client and the file that changes, runs the client's own `mcp add` command, and prints the line that undoes it. It never stores the key and never starts an index. For Cursor and VS Code, it prints the block or the line and changes nothing, because nobody has checked those two clients yet. `--dry-run` prints the line and the file and changes nothing. `--repo PATH` makes that repo the default, as the `--repo` lines below do. If a different `conv-map` entry is already there, `setup` changes nothing, exits 2, and prints the remove line. The manual lines below are what `setup` runs or prints.

   The server goes at user scope, so the client does not write a file into the repo. These commands pass no `--repo`. They work when the client starts inside the repo. One running server can serve any git repo on the machine: pass `repo` on `index`, `search`, `exact`, or `status`. Omit `repo` and the tool uses the folder the server started in. You do not restart the client to point at another repo. If the client starts outside a repo, pass `repo` on each call, or use the `--repo` commands below so the default folder is that repo. After you connect, `status` names the repo that call used.

Claude Code:

```sh
claude mcp add --scope user conv-map -- conv-map serve
```

Grok:

```sh
grok mcp add --scope user conv-map conv-map -- serve
```

Codex:

```sh
codex mcp add conv-map -- conv-map serve
```

That command registers the server only. It does not forward `OPENROUTER_API_KEY` and keeps the short default timeout. The Codex notes below fix both. `setup` prints the `env_vars` step after it runs the command.

Cursor has no command that adds a server. Merge this block into `~/.cursor/mcp.json`. Cursor reads the key from the environment through `${env:...}`, so the file holds only its name:

```json
{
  "mcpServers": {
    "conv-map": {
      "command": "conv-map",
      "args": [
        "serve"
      ],
      "env": {
        "OPENROUTER_API_KEY": "${env:OPENROUTER_API_KEY}"
      }
    }
  }
}
```

VS Code:

```sh
code --add-mcp '{"name":"conv-map","type":"stdio","command":"conv-map","args":["serve"]}'
```

Nobody has checked the Cursor block or the VS Code line on a real client yet.

Do not pass the key with `--env` or `-e`. The client would store it in plain text. Do not use project scope. Project scope writes a file into the repo.

To make one repo the default, register it on its own. For Claude Code, run this inside the repo. Local scope lives in `~/.claude.json`, not in the repo. Passing `repo` on a tool call does not need this.

```sh
claude mcp add --scope local conv-map -- conv-map serve --repo "$PWD"
```

For Grok, add one user-scope entry for that repo. Grok keeps one entry per name. A second repo needs its own name, or the user-scope command that passes no `--repo`, while the client is inside that repo.

```sh
grok mcp add --scope user conv-map conv-map -- serve --repo "$PWD"
```

For Codex, finish the entry by hand. Codex keeps MCP servers in `~/.codex/config.toml`, at user level, outside the repo. Do not add a `.codex/config.toml` in the repo.

When Codex starts inside the repo, use the `codex mcp add` command above, with no `--repo`. When Codex starts outside the repo, register that repo on its own. Codex keeps one entry per name. A second repo needs its own name, or the command that passes no `--repo`, while Codex is inside that repo. Run the command before you edit the file. A later `codex mcp add` for the same name replaces the whole entry.

```sh
codex mcp add conv-map -- conv-map serve --repo "$PWD"
```

`codex mcp add` writes the command only. Codex starts the server with a few variables, such as `PATH` and `HOME`, and it does not copy the rest of the environment. Add the key's name on that server's entry, and set the tool timeout in the note below. You can write the whole entry and skip the command. When Codex starts inside the repo, `args` is `["serve"]`. Codex does not expand `~` in `command`. If `conv-map` is not on the `PATH` Codex forwards, use the full path.

```toml
[mcp_servers.conv-map]
command = "conv-map"   # or the full path, for example ~/.local/bin/conv-map written out in full, if Codex's PATH lacks it
args = ["serve", "--repo", "/path/to/repo"]   # inside the repo, use ["serve"]
env_vars = ["OPENROUTER_API_KEY"]
# tool_timeout_sec = <seconds>   # raise it for a long index call; see the note below
```

`env_vars` forwards `OPENROUTER_API_KEY` from the environment that launches Codex. The key stays in that environment. Do not pass the key with `codex mcp add --env`. Do not put the key in an `env = { ... }` table. Codex would store the value in plain text.

In Codex, run `/mcp` to confirm the server connected.

5. Ask the agent to call `status`. Check the served repo, the model name, and the `keyword`, `vector`, and `exact` entries before you rely on the connection. The `exact` tool needs ripgrep on the PATH of the process that starts the server, and its `status` entry names the ripgrep it found.

A long index sends a progress notification for each step while it embeds, when the client included a progress token on the call. Those notifications are protocol messages on stdout. The MCP spec says a server sends them only when the client asked. Claude Code aborts a stdio tool that sends nothing for 30 minutes. That window is `CLAUDE_CODE_MCP_TOOL_IDLE_TIMEOUT`, in milliseconds. Set it to `0` to turn the check off. `MCP_TOOL_TIMEOUT` is a separate limit. Its default is about 28 hours, so raising it does not change the idle window. A per-server `timeout`, in milliseconds, is a hard cap on one call. On Claude Code 2.1.203 or later, a value of at least 1000 also keeps the idle check from ending the call sooner than that cap. If the client did not send a progress token, this server stays quiet during the run, and a long run can still outlast the client's wait. The run keeps the lock until it finishes. Call `status`. State `indexing` means it is still going. If the run stopped, the next `index` resumes.

Grok's `tool_timeout_sec` for that server defaults to 6000 seconds. Set it on the server entry in `~/.grok/config.toml`.

Codex has two time limits on each server entry: `startup_timeout_sec`, to start the server, and `tool_timeout_sec`, for one tool call. Their defaults are short, and `codex mcp add` leaves them. Read the defaults in the [Codex MCP docs](https://developers.openai.com/codex/mcp). Raise `tool_timeout_sec` on the server entry in `~/.codex/config.toml`, so a long index call has time to finish. Set it above the longest index run you expect. The `time:` line in the summary of `conv-map index` shows how long a run took. With no run yet, build the first index in a terminal with `conv-map index`, then read that line.

No client check of `setup` is recorded yet. The check runs `setup` for Claude Code, Codex, and Grok on a real machine, calls `status`, runs `setup` again for no change, and runs the undo line. Its result goes here, with the date and each client's version.

After you upgrade Map, or change the checkout you installed it from (a pull, a branch switch, or an edit under `src/converse_map/`), restart the client. Until then, every tool returns an error that asks for the restart, because the running server still holds the old code.

The server exits 0 when the client closes it. If an `index` call is still running, the process ends after that call. `serve --repo` on a folder that is not a git repo exits 2. Without `--repo`, outside a git repo, the server still starts, and a tool call that omits `repo` returns an error that names the folder and says to pass `repo`. Any other failure to resolve the current folder is kept word for word in that tool error. Stdout carries only the protocol.

## Commands and exit codes

| Command | What it does |
|---|---|
| `conv-map index [--repo PATH] [--rebuild] [--json]` | Builds the index, or brings it up to date. `--rebuild` first sends one tiny request, so a bad key, no credits, or no network deletes nothing. Then it deletes the index, builds it again, and re-embeds every chunk. A first build can stop before any run finishes, with some chunks already paid for. Then `--rebuild` refuses with exit 2, because it would delete those chunks. Run `conv-map index` to resume that build. |
| `conv-map search QUESTION [--repo PATH] [--limit N] [--json]` | Finds the places that answer a question, from the keyword and vector lenses. It never changes the index. |
| `conv-map exact TEXT [--repo PATH] [--limit N] [--json]` | Finds the lines that hold a literal, case-sensitive string, with ripgrep. It needs no index and writes nothing. |
| `conv-map status [--repo PATH] [--json]` | Reports the state of the index. It never changes the index. SQLite may add its `-wal` and `-shm` side files. |
| `conv-map serve [--repo PATH]` | Runs the local MCP server. Each tool takes an optional repo folder. With no repo argument, the tool uses `--repo`, or the folder the server started in. Stdout carries only the protocol. |
| `conv-map doctor [--repo PATH] [--json]` | Reports what the machine has and lacks: Python, SQLite, git, ripgrep, the key, the index, the `conv-map` command on the PATH, the global git excludes file, and each agent client. A line that does not pass names the next step. It says only whether `OPENROUTER_API_KEY` is set, never its value or its length. It never changes the index or a config and calls no network. SQLite may add its `-wal` and `-shm` side files. Outside a repo, the index line says `not checked` and names the folder. |
| `conv-map setup --client NAME [--repo PATH] [--dry-run] [--json]` | Registers the MCP server with one client, as in [Use from an agent](#use-from-an-agent). It changes that client's settings through the client's own command, or prints the line. |

`--repo` takes any folder inside the repo. For `index`, `search`, `exact`, and `status`, the default is the current folder. `doctor` and `setup` have no default: without `--repo`, `doctor` checks the current folder when it is in a repo, and `setup` registers an entry with no `--repo`. `--json` prints one JSON object for those six commands. Without `--json`, `index` and `status` print one fact per line, as `label: value`, and `search` and `exact` print each hit with its snippet. `serve` has no `--json` flag. Its stdout carries only the protocol.

`status` reports one state. Each state except `ready` has a reason that names the next step.

| State | Meaning |
|---|---|
| `missing` | There is no index yet. |
| `indexing` | An index run is in progress. |
| `incomplete` | An index run stopped early, and no run has finished since. The reason names the cause when a run recorded one, such as a rejected key. |
| `needs_rebuild` | The index needs a rebuild when: it was built with another schema version, another embedding model, or other chunk rules; an index run found that the model now returns vectors of another length; it is not a readable index; or git tracks files under `.conv-map/`. The reason names the cause and the next step. For a model, chunk-rule, or vector-length change, it also gives the size of the rebuild. A model change always needs `conv-map index --rebuild`: Map never mixes two models in one index. |
| `ready` | The index is complete: the last index run that changed it finished. A later run that stopped before it changed anything leaves `ready`. If that run took the run lock, its own log says that it stopped. |

`status` also names the embedding model and the vector length of the index, and gives one entry per lens, `keyword`, `vector`, and `exact`, each with `available` true or false and a reason when false. With `missing` or `needs_rebuild`, neither index lens can be asked, and neither can one while a run holds the lock before there is a readable index. `vector` is unavailable when `OPENROUTER_API_KEY` is not set. `exact` needs no index: it is available when ripgrep is on the PATH, and its `command` names that ripgrep. `status` finds all this out without a network call, and it never runs ripgrep.

| Exit code | Meaning |
|---|---|
| 0 | The command ran. `status` exits 0 in each of its five states, `needs_rebuild` included. `doctor` exits 0 when SQLite, git, ripgrep, and the key pass. `setup` exits 0 when it registered the entry, when the same entry was already there, or when a dry run would register it. |
| 1 | The command started and could not finish. For `index`, the run stopped, for example because OpenRouter kept failing or the disk is full. The message says how far the run got, as "stopped after 40 of 120 changed files", and can name the run log, and the next `conv-map index` finishes the work. With `--json`, stdout also holds the counts so far. For `search`, no lens answered; the result still prints, with each lens's reason. For `exact`, ripgrep failed or timed out; the result still prints, with the reason. For `doctor`, SQLite, git, ripgrep, or the key is `missing` or `unusable`; the whole report still prints. The index, the command, the excludes file, and the clients never change the exit code. For `setup`, it printed the exact line and registered nothing: the client is print-only or not on the PATH, git or SQLite does not pass, or the client's command failed or did not end in 60 seconds. Run the printed line yourself. |
| 2 | Bad use or bad setup. For `index`, `search`, and `status`: a folder that is not in a git repo, a home folder, a repo that holds the home folder, a `.conv-map` that is a link or that git tracks, an index file that cannot be opened, or an index that needs a rebuild. For `serve`, `--repo` exits 2 when the folder cannot be resolved. That includes a folder that is not a git repo, the home folder, and a folder git cannot use. Without `--repo`, `serve` still starts and exits 0 when the client closes it, and a tool call that omits `repo` returns that failure. A tool call can pass `repo` to use another folder. When the folder is not a git repo, the tool error names the folder. For `index`: no `OPENROUTER_API_KEY`, a key with a space or a line break in it, a key that OpenRouter rejects or a request that it refuses (HTTP 401 or 403), a `--rebuild` whose first check request fails (it deletes nothing), a `--rebuild` while a first build or a rebuild that stopped before any run finished holds paid chunks (run `conv-map index` to resume it; the refusal comes before the paid check request), a SQLite older than 3.42 or without FTS5, a checkout that Map cannot write to, or another index run in progress. For `search`: an empty question, a `--limit` outside 1 to 50, no index yet, or a run that has not made the index file yet. For `search`, a key that cannot be used fails only the vector lens. A question vector whose length does not match the index also fails only the vector lens, and the keyword hits still come back. For `exact`: a folder that is not in a git repo, a home folder, an empty string, a string with a line break, a NUL byte, or a character that is not valid Unicode, a `--limit` outside 1 to 200, or no ripgrep on the PATH. `exact` does not read the index, so an index problem never stops it. `status` exits 2 only for bad setup, never for a state. For `doctor`: a `--repo` folder that is not a git repo. For `setup`: a `--repo` folder that is not a git repo, a different `conv-map` entry already in the client's config at the scope it writes to (the message names the remove line, and never that entry's command, arguments, or a stored value), or a client config that does not parse. Stderr ends with `conv-map: <message>` (`index` may print its progress lines before it). Stdout is empty, also with `--json`, except when `index` stops after it has already done work because the key was rejected or the vector length changed. That message says the run stopped partway and what it spent, and can name the run log, and with `--json` stdout holds the partial summary. A usage error prints the usage line instead. |

## What Map never reads and what the index skips

Map lists a repo's files with git: tracked files, plus untracked files that the repo's `.gitignore` does not exclude. Untracked files also follow the machine's global git excludes file, so they can differ between machines. Tracked files are the same everywhere.

### Never read

No lens opens these files, and their contents never appear in any output. The index report only counts them. The patterns follow gitignore rules: a leading `**/` matches at any depth; otherwise a leading slash, or a slash inside a pattern, anchors it at the repo root; a trailing slash means a folder at any depth; any other pattern matches a file or folder name at any depth, and a matching folder covers everything below it. Matching ignores letter case, so `.ENV` counts as `.env`.

| Category | Patterns |
|---|---|
| Secret | `.env*`, `*.env`, `*.pem`, `*.key`, `*.p12`, `*.pfx`, `*.p8`, `*.ppk`, `id_rsa*`, `id_ed25519*`, `id_ecdsa*`, `id_dsa*`, `.npmrc`, `.netrc`, `.pgpass`, `.git-credentials`, `.pypirc`, `*.yml.enc`, `database.yml`, `application.yml`, `secrets.yml`, `secrets.yaml`, `secrets.json`, `.htpasswd`, `*.jks`, `*.keystore`, `*.tfvars`, `*.tfvars.json`, `*.tfstate*`, `*credentials*.json`, `*service-account*.json`, `*firebase-adminsdk*.json`, `.dockercfg`, `.aws/`, `.ssh/`, `.docker/`, `.kube/`, `.bundle/`, `**/.kamal/secrets*` |
| Dependency or build output | `/vendor/`, `/tmp/`, `/log/`, `/coverage/`, `/build/`, `/dist/`, `/public/assets/`, `/public/packs/`, `node_modules/` |
| Tool folder | `.git/`, `.conv-map/`, `.codegrasp/` (the index folder under the old name), `.ruby-lsp/` |

`*.key` covers Rails `config/master.key` and `config/credentials/*.key`. `*.yml.enc` covers Rails encrypted credentials. `database.yml` and `application.yml` are on the list at any depth, because many apps, engines, and monorepo apps keep passwords in them, and a later embedding step will send indexed file text to a service. `**/.kamal/secrets*` covers Kamal's secrets files at any depth, which may hold passwords when they do not use a secrets helper. The root folders carry a leading slash, so source folders such as `app/models/log/` stay visible.

### Skipped by the index

The index does not split these files into chunks. They are not secret. These name rules also ignore letter case.

- Lockfiles: `Gemfile.lock`, `package-lock.json`, `yarn.lock`, `pnpm-lock.yaml`, `uv.lock`, `poetry.lock`, `Cargo.lock`, `composer.lock`.
- Minified files and source maps (`*.min.js`, `*.min.css`, `*.map`), and SVG images (`*.svg`).
- Files over 1 MB, binary files (a NUL byte in the first 8 KB), and files that are not UTF-8.
- Files with a line longer than 6,000 characters. Such a file is almost always minified or generated, and that line would not fit in one chunk.
- Files whose name is not valid UTF-8, which Linux allows. The report counts them, but the index cannot store them.
- Symlinks, paths that go through a symlinked folder, submodules, nested git repos, and anything else that is not a regular file inside the repo. Map follows no link when it reads a file.
- Files the operating system does not let Map read.

Markdown splits on ATX headings (`#` to `######`) only. A setext heading, a line underlined with `===` or `---`, stays inside the section above it.

## What leaves the machine

- `conv-map index`, and the `index` tool, send the text of every file they index to OpenRouter, which passes it to Voyage AI to make the vectors. Each chunk goes with its path and its symbol or heading.
- Files on the deny list above never leave the machine: Map never opens them.
- The deny list works on file names. A secret written into an ordinary source file, such as an initializer, is indexed and sent like any other text.
- `conv-map search`, and the `search` tool, send only the question to OpenRouter, to embed it. It sends no file text.
- Every request asks OpenRouter to route only to providers that do not keep their inputs (`provider.data_collection = deny`). The live check on 2026-09-29 showed that this routing works for `voyageai/voyage-code-4`.
- Map adds Voyage's documented query and document prefixes itself and never sends Voyage's `input_type` flag. The live check found the same vectors either way.
- `scripts/openrouter_live_check.py` reruns that check. It sends only made-up text, never your code, and costs well under one cent. It exits 1 when OpenRouter refuses the no-collection routing. Run it again whenever the model changes.

## Stack

| Piece | Choice |
|---|---|
| Form | A local MCP server, plus a command. Later, the same server on a team machine |
| Language | Python 3.12 or newer, with SQLite 3.42 or newer (FTS5 and its secure-delete option) |
| Index store | One SQLite file in the target repo, gitignored |
| Embeddings | OpenRouter, model `voyageai/voyage-code-4`, recorded in the index |
| Exact search | ripgrep on the PATH, run as a child process; no index, no key, no network |
| Mutation check | The separate Mutineer gem, run as a check, not copied into this repo |
| Tests here | pytest |

This is not a Rails app. It does not own an application database.

## Docs

| Doc | What it decides |
|---|---|
| [docs/CONTEXT.md](docs/CONTEXT.md) | The one call we want an agent to make. The destination, not the build order |
| [docs/PRD.md](docs/PRD.md) | What is scheduled, feature by feature |
| [docs/EPICS.md](docs/EPICS.md) | The work, in epics and stories |
| [docs/ROADMAP.md](docs/ROADMAP.md) | The order to build it |
| [docs/plans/INDEX-phase-1.md](docs/plans/INDEX-phase-1.md) | The Phase 1 plans, in build order, and the decisions they share |
| [docs/plans/INDEX-release.md](docs/plans/INDEX-release.md) | The release track plans (install, skills, comparison, site), and the decisions they share |
| [AGENTS.md](AGENTS.md) | How any agent must work in this repo |
| [STATUS.md](STATUS.md) | Where the work stands |

## Roadmap at a glance

1. **Phase 1.** Meaning search, exact search, and symbol lookup, on one machine.
2. **Phase 2.** Lint, tests, and Mutineer, plus a finding stored against a file.
3. **Phase 3.** A shared index that updates when a branch is merged, and the same gate in GitHub.

The release track runs beside the phases. It makes Map easy to install, to compare, and to learn. It adds no lens.

## What you do next

Install Map and build a first index of a repo you know (see "First index"). Phase 1 is the context layer. Do not start with the check runner.
