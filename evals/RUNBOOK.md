# Runbook

One comparison session is one scenario across the seven configs in [matrix.md](matrix.md). Same model, same pins, same checkout. Run `s11-failure-stale` last, and revert its edit before you do anything else.

## 1. Before you start

1. David names the target. Substitute that checkout's absolute path for every `{{TARGET_REPO}}`. Until he does, stop. Do not pick a repo yourself.
2. The checkout is clean, or you can name the dirty files in the result. Do not index a tree you do not mean to score.
3. Install Map from this repo if the `conv-map` command is missing. The install is in the [README](../README.md). The key stays in the environment. Do not put `OPENROUTER_API_KEY` in a Claude config, a prompt, or a result file.
4. Build the index in a terminal, from the target, before any Map config:

```sh
cd "{{TARGET_REPO}}"
conv-map index
conv-map status
```

`status` must name this repo and the model `voyageai/voyage-code-4`. If it names another repo, register again with `--repo` as below. The index build is not part of latency.

5. Open the scenario. Run its pin. When a later command in that pin contains a `PIN_` token, substitute the value you wrote down. Do not run the token as text. If the command prints nothing and no error line, or the pin text says to skip, write a result file with `skip:` and stop that scenario. A skip is not a pass. If any pin, also a fallback pin, prints an error, stop the scenario as a tool failure. Do not fall through to the next pin.

   A pin that needs a word boundary (`\b`) uses `git grep -P` (Perl-compatible regex, PCRE). Do not change it to `-E`. Apple Git (2.50.1 on macOS) has no `\b` in `-E`, so that pin prints nothing and the scenario skips with no error. Apple Git supports `-P`. If `-P` stops with "cannot use Perl-compatible regexes", that git has no PCRE. That is a tool failure, not a skip. Install a git with PCRE and run the pin again.
6. From the pin, write the gold by reading the files. Reading and `git grep` are the scorer's tools. They are not a config. Write the gold into the first result file now, before Claude Code. Copy that same gold into the other six result files. Do not change gold after you see an answer.

## 2. Isolate the session

Start Claude Code inside `{{TARGET_REPO}}`. One fresh session per config. In `/mcp`, the connected intel servers must match the row and nothing else.

Turn off, for the session, every server that is not in the row: Map, the RubyMine MCP entry, Serena, and other product servers (GitHub and the rest). A toggle in `/mcp` is enough. Claude Code stores that per project. Confirm the list, and copy it into the result.

Also turn off the official `ruby-lsp` plugin when the row does not include Ruby LSP.

The Claude Code JetBrains plugin has a hidden `ide` server. It exposes diagnostics to the model and is not RubyMine's MCP Server. This eval does not use it. Disable that plugin for these sessions if it would connect, and write that you did.

Claude Code's Grep, Glob, and Bash are not intel sources. The prompt forbids them. If the transcript shows one of them searching or editing, the run is invalid.

## 3. RubyMine MCP

RubyMine 2025.2 or later. The Rails tools (`get_rails_routes`, `get_rails_models`, `get_rails_controllers`, `get_rails_helpers`, `get_rails_views`, `get_rails_mailers`) need 2025.3 or later. Record the version. On 2025.2, a missing Rails tool is a skip line for that tool, not a pass.

Open:

1. Open `{{TARGET_REPO}}` in RubyMine and let it finish indexing.
2. Settings, Tools, MCP Server. Enable MCP Server. Confirm the access dialog.
3. Clients Auto-Configuration: Auto-Configure for Claude Code. Restart Claude Code.
4. Settings, Tools, MCP Server, Exposed Tools. Turn off tools that edit, format, rename, run, debug, or patch. That includes `rename_refactoring`, `apply_patch`, `reformat_file`, `execute_terminal_command`, and the debugger tools. Leave search, read, code insight, `analyze_calls`, and the Rails tools. Record the names you left on. A version that spells a name differently: follow this rule, and record the name you saw.

Close, for a row that must not see the IDE:

1. Quit RubyMine.
2. In `/mcp`, disable the RubyMine server so a leftover entry does not connect.
3. Start a new session. `/mcp` must not show that server connected.

Unchecking Enable MCP Server is the other way, if you need the IDE open for a reason this eval does not have. Prefer quit.

## 4. Ruby LSP

Use one path. Record `plugin` or `serena`. Do not enable both.

Plugin path:

```sh
claude plugin disable ruby-lsp@claude-plugins-official
claude plugin enable ruby-lsp@claude-plugins-official
```

If `/plugin` shows another name, use that name and record it. Ruby 3.0 or newer, and the `ruby-lsp` gem available to the target (`gem install ruby-lsp`, or the app's bundle). A Rails add-on the app already depends on may load with the server. Do not add one for this eval.

Serena path, only when the harness under test is Serena rather than the plugin. The server is still Shopify's Ruby LSP:

```sh
claude mcp add serena -- serena start-mcp-server --context claude-code --project "{{TARGET_REPO}}"
```

Disable Serena in `/mcp` when the row does not include Ruby LSP. Do not leave a user-scope Serena connected in the background.

The plugin and Serena spell their tools differently. Score the answer, not the spelling. Record the tool names the session actually called.

## 5. Map

Register at user or local scope, never project scope. Project scope writes a file into the repo.

The client starts inside the target, so this is enough:

```sh
claude mcp add --scope user conv-map -- conv-map serve
```

If a session must start outside the target, register local scope from inside the repo:

```sh
cd "{{TARGET_REPO}}"
claude mcp add --scope local conv-map -- conv-map serve --repo "$PWD"
```

Do not pass the key with `--env`. Export it in the shell that starts Claude Code, then restart the client.

Before a Map row, call nothing yourself. The first prompt may be the scenario. If you check the connection, ask for `status` only, and do not count that turn as the scenario.

Rows without Map: disable `conv-map` in `/mcp`. Do not uninstall it.

During a scenario the model must not call `index`. A call to `index` refreshes the tree and invalidates the run, and it invalidates `s11-failure-stale` for every later config that day.

## 6. Run the prompt

1. `/mcp` matches the row. Copy the connected names into the result.
2. Paste the scenario's prompt block. Do not add a hint, a file path, or a tool name.
3. Start the clock when you send it. Stop when the answer is finished.
4. If the model edits the repo, stop. Revert the edit. Mark the run invalid.
5. Fill the record block. Scores follow [rubric.md](rubric.md).

## 7. The failure scenario

`s11-failure-stale` has its own setup: a throwaway branch, one comment line, RubyMine quit, and no reindex. Follow that file. After the seven configs, revert the comment and delete the branch before you touch another scenario.

## 8. After the session

Commit the result markdown when David wants the record in git. Do not commit `evals/results/artifacts/`. Do not commit a key, a `.env`, or a dump of the target's source. Notes and scores are the record. A short quote that identifies a line is enough.
