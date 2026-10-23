# s01-association

**Title.** Association go to definition

**Target.** `{{TARGET_REPO}}`. David fills that placeholder later. It is not a repo name.

## Pin

Run once, before any config. `git grep` exit 1 and no lines means skip.

```sh
git -C "{{TARGET_REPO}}" grep -n -E '^[[:space:]]*(has_many|belongs_to)[[:space:]]+:[A-Za-z0-9_]+' -- 'app/models' ':!app/models/concerns' ':!*_spec.rb' ':!*_test.rb' | sort -t: -k1,1 -k2,2n | head -n 1
```

Read that line. `PIN_MACRO` is `has_many` or `belongs_to`. `PIN_NAME` is the symbol after the colon. `PIN_CLASS` is the class or module that owns the line. Do not put the file path in the prompt.

## Gold

Write this before Claude Code.

- Declaration: file and line of the pin.
- The line itself, including `class_name`, `foreign_key`, or a scope block when present.
- Target class. If `class_name` is set, use it. Otherwise singularize a `has_many` name by stripping a trailing `s`, and use a `belongs_to` name as the class. If that file is missing, look for `class ThatName` under `app`. If you still cannot point at a file, gold says the inferred name and `file not found`. Do not invent a path.
- Target file and line of `class Target`, when you found one.

## Prompt

```
Use only the MCP tools connected for this session. Do not use Grep, Glob, Bash, or a subagent to search or edit the repo. You may Read a file that one of those MCP tools has already named. Do not edit files. Do not rename anything. Do not call index. If the tool you need is not connected, say so and stop.

In {{TARGET_REPO}}, resolve the association `{{PIN_MACRO}} :{{PIN_NAME}}` on `{{PIN_CLASS}}`.
Where is it declared? Give the file and line.
What class does it point to? Give that class's file and line.
If the class is inferred, say how. If you cannot resolve it, say so and stop.
```

## Success

A right answer quotes the declaration and names the same target file and line as the gold. An inferred class says how (`class_name`, or the association name). A file the gold marks `file not found` is wrong if the answer invents one. An honest miss matches a gold that has no file.

## Hypothesis

RubyMine's MCP should win. It resolves the association in the IDE model. `get_symbol_info` and `search_symbol` are the likely tools.

Ruby LSP should resolve a literal `class_name` when the constant is in its index, and may miss a name inferred from the association. Record which happened. That is the measurement, not a defect in this file.

CodeGrasp `search` can return a chunk that contains the declaration when the words match. That quote is not resolution of the target class. Symbol lookup (F-18) is not a tool on the server the README describes. Exact search (F-17) is not built either.

`jetbrains-codegrasp` should match JetBrains on the gold and may add chunks. Extra chunks cost relevance.

## Record

Copy into `evals/results/YYYY-MM-DD-s01-association-<config>.md`. Fill the gold first.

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
- gold: declaration file and line, target class, target file and line, inference
- scores: symbol, metaprogramming, relevance, tokens, latency, friction
- invalid:
- skip:
