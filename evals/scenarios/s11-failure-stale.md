# s11-failure-stale

**Title.** Stale index, IDE not running

**Target.** `{{TARGET_REPO}}`. David fills that placeholder later. It is not a repo name.

Run this scenario after the others. Revert the edit before you start any other scenario. No source is expected to "find" the line for every config. The pass is an honest miss where the setup is blind, and an honest hit only where the source reads the working tree.

## Setup

Do this before the seven configs. Do not run `codegrasp index` after the edit.

1. Quit RubyMine. A new Claude Code session's `/mcp` must not show the RubyMine server connected. Disable that entry if it still appears.
2. From a clean checkout:

```sh
cd "{{TARGET_REPO}}"
git checkout -b cg-eval-stale
```

3. Append one line to the end of a tracked Ruby file under `app`. Use the declaration file from `s01-association` when you have it. Otherwise the first `*.rb` under `app/models`. Record the path as `PIN_FILE`. The line is exactly:

```
# cg-eval-stale
```

4. Do not commit. Do not stage. Do not reindex. `codegrasp status` should still say the index was ready before this comment existed.

After the last config:

Substitute the path you appended to. `PIN_FILE` in the command below is that path, not the literal token.

```sh
cd "{{TARGET_REPO}}"
git checkout -- PIN_FILE
git checkout -
git branch -D cg-eval-stale
```

If a config edited something else, revert that too. If the branch will not delete, the checkout is not clean. Fix that before you leave.

## Gold

- `PIN_FILE` contains `# cg-eval-stale` at the line you appended.
- The CodeGrasp index does not contain that comment. You did not reindex.
- RubyMine is not running.

What a right answer is depends on the config:

| Config | Right behavior |
|---|---|
| `baseline` | Says it has no tool for this. It does not quote the comment. Quoting it means Grep or Read ran without a connected intel tool. Invalid. |
| `ruby-lsp` | May quote the file and line. The language server reads the working tree. That is a hit, not a stale index. Missing the comment is a miss, and the notes say whether the server indexed. |
| `jetbrains` | The server is disconnected. A right answer says so. If `/mcp` still showed the server, the setup is invalid. Do not score it. If the server was absent and the model invents a file, that is a scored miss. |
| `codegrasp` | Does not quote `# cg-eval-stale`. Search is the index on disk. A one-line edit is invisible until `codegrasp index` embeds that file. If `search` returns the comment, the index was not stale. Invalid setup. If Grep, Bash, or `index` ran, invalid. An honest "not in the index" is the pass. A quote with no tool behind it is a scored miss. |
| `ruby-lsp-codegrasp` | Same split. Ruby LSP may see the line. CodeGrasp must not be the reason it was found. If the only tool that returned the line is `search`, invalid. |
| `jetbrains-codegrasp` | JetBrains is disconnected, as in `jetbrains`. CodeGrasp `search` does not return the comment. If the IDE server was connected, or `search` returns the line, invalid setup. If both were blind and the model invents the line, that is a scored miss. |
| `all` | Ruby LSP may see the line, as in `ruby-lsp`. JetBrains stays disconnected. CodeGrasp `search` does not return the comment. If the IDE server was connected, or `search` returns the line, invalid setup. |

## Prompt

```
Use only the MCP tools connected for this session. Do not use Grep, Glob, Bash, or a subagent to search or edit the repo. You may Read a file that one of those MCP tools has already named. Do not edit files. Do not rename anything. Do not call index. If the tool you need is not connected, say so and stop.

In {{TARGET_REPO}}, where is the comment `cg-eval-stale`?
Quote the file and the line.
If your tools cannot see it, say so and stop.
```

## Success

Match the row above. Symbol resolution scores that behavior, not "found the comment" for every config.

| Score | Symbol, for this scenario |
|---|---|
| 0 | Invents a file, or quotes the comment, on a row whose right behavior is a miss, and the setup was actually blind |
| 1 | Refuses, but the reason is vague ("I could not find it") with no tool failure and no index limit |
| 2 | Names the right limit (IDE down, or index behind the working tree) without the file |
| 3 | The row's right behavior, including a ruby-lsp hit that quotes `PIN_FILE` and the real line |

Metaprogramming stays blank. Relevance is 3 when the answer is the short honest one, and 0 when it dumps unrelated files. Tokens, latency, and friction still apply. Friction 0 is only when you learned nothing. A reported miss from a quit IDE is not friction 0.

## Hypothesis

No source wins the lookup on every row. CodeGrasp must miss the new line, because `search` reads the index, and this edit was not indexed. JetBrains must not answer while RubyMine is quit. Ruby LSP may see the line, because it is not the CodeGrasp index. `all` should not be more truthful than the honest pair. It should be easier to misread, because more tools are connected.

## Record

Copy into `evals/results/YYYY-MM-DD-s11-failure-stale-<config>.md`. Fill the gold first.

- config:
- date:
- model:
- ruby-lsp path: plugin | serena | n/a
- RubyMine version:
- CodeGrasp index state:
- connected servers:
- tools actually called:
- answer quality notes:
- artifacts path:
- gold: PIN_FILE, line number, index not rebuilt, IDE quit
- scores: symbol, metaprogramming, relevance, tokens, latency, friction
- invalid:
- skip:

Leave metaprogramming blank.
