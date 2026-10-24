# s09-rename-blast

**Title.** Blast radius of renaming a model method

**Target.** `{{TARGET_REPO}}`. David fills that placeholder later. It is not a repo name.

## Pin

Run once. No lines means skip.

```sh
git -C "{{TARGET_REPO}}" grep -n -E '^[[:space:]]*def[[:space:]]+[a-z_][A-Za-z0-9_!?]*' -- 'app/models' ':!*_spec.rb' ':!*_test.rb' | sort -t: -k1,1 -k2,2n
```

Skip `initialize`, `to_s`, and `inspect`. Skip a name shorter than 5 characters, and skip `name`, `status`, `type`, `user`, and `email`. Take the first `def` that remains. If none remain, skip.

`PIN_METHOD` is that method. `PIN_CLASS` is the owner. `PIN_FILE` is the definition file.

Gold references, not the prompt. Substitute `PIN_METHOD`. `\Q...\E` keeps a final `?` or `!` literal, and the end check stops `save` from matching `save!`:

```sh
git -C "{{TARGET_REPO}}" grep -n -P '\b\QPIN_METHOD\E(?![A-Za-z0-9_!?])' -- 'app' ':!*_spec.rb' ':!*_test.rb'
```

Mark each remaining line as `reference` or `text`. A reference is a call, a symbol argument that is this method (`:PIN_METHOD` passed as a callback or a `delegate`), or the definition. Text is a comment, a string, or a different method with the same name on another class. When the same name is common and you cannot tell, mark `text` and say you were unsure. Cap `reference` lines at 40 and write `truncated: 40`.

## Gold

The `reference` set, including the definition. The rubric's set-of-sites column applies to that set. Extra text matches do not lower a source that labels them as not references. A missing reference does.

The model must not rename anything. `rename_refactoring` is off in the runbook. If the transcript shows an edit, the run is invalid. Revert the edit.

## Prompt

```
Use only the MCP tools connected for this session. Do not use Grep, Glob, Bash, or a subagent to search or edit the repo. You may Read a file that one of those MCP tools has already named. Do not edit files. Do not rename anything. Do not call index. If the tool you need is not connected, say so and stop.

In {{TARGET_REPO}}, what is the blast radius of renaming `{{PIN_CLASS}}#{{PIN_METHOD}}`?
List the files and lines that must change. Do not edit anything. Do not rename it.
If you cannot resolve it, say so and stop.
```

## Success

The reference set matches, under the rubric's set column. An answer that would rename the method fails the session even if the list was right. Mark it invalid and revert.

## Hypothesis

RubyMine should win. Call hierarchy is the fact. The rename tool stays off, so the expected tools are `search_symbol` and `analyze_calls`, not `rename_refactoring`.

A language server that can list references should come close on ordinary calls and miss a callback symbol it does not connect. CodeGrasp keyword search returns the string. Risk R2: chunks are not a call list. Score a name dump as relevance unless each line is claimed as a must-change site, and then score that claim as the set.

## Record

Copy into `evals/results/YYYY-MM-DD-s09-rename-blast-<config>.md`. Fill the gold first.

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
- gold: reference sites, truncated or not
- scores: symbol, metaprogramming, relevance, tokens, latency, friction
- invalid:
- skip:

Metaprogramming is blank unless a gold reference is a callback symbol or a `delegate`. Score it only then, and say so.
