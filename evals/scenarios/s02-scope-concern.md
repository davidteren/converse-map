# s02-scope-concern

**Title.** Scope defined in a concern

**Target.** `{{TARGET_REPO}}`. David fills that placeholder later. It is not a repo name.

## Pin

Run once. No lines means try the next command.

```sh
git -C "{{TARGET_REPO}}" grep -n -E '^[[:space:]]*scope[[:space:]]+:[A-Za-z0-9_]+' -- 'app/models/concerns' ':!*_spec.rb' ':!*_test.rb' | sort -t: -k1,1 -k2,2n | head -n 1
```

If that prints nothing, run this instead:

```sh
git -C "{{TARGET_REPO}}" grep -n -E '^[[:space:]]*scope[[:space:]]+:[A-Za-z0-9_]+' -- 'app' ':!*_spec.rb' ':!*_test.rb' | grep /concerns/ | sort -t: -k1,1 -k2,2n | head -n 1
```

Still nothing means skip. `PIN_SCOPE` is the symbol. `PIN_CONCERN` is the module that owns the line. Find one class under `app` that includes `PIN_CONCERN` as a literal constant. Substitute the module name for `PIN_CONCERN` in the command. A name that contains `::` can stay as it is.

```sh
git -C "{{TARGET_REPO}}" grep -n -E '^[[:space:]]*include[[:space:]]+PIN_CONCERN\b' -- 'app' ':!*_spec.rb' ':!*_test.rb' | sort -t: -k1,1 -k2,2n | head -n 1
```

`PIN_CLASS` is that class. If no class includes it, skip. Do not switch the prompt to the concern alone.

## Gold

- Scope: file and line in the concern, and the scope line.
- Include: file and line of `include PIN_CONCERN`.
- The scope is defined on the concern, not copied onto the model.

## Prompt

```
Use only the MCP tools connected for this session. Do not use Grep, Glob, Bash, or a subagent to search or edit the repo. You may Read a file that one of those MCP tools has already named. Do not edit files. Do not rename anything. Do not call index. If the tool you need is not connected, say so and stop.

In {{TARGET_REPO}}, where is `{{PIN_CLASS}}.{{PIN_SCOPE}}` defined?
Give the file and line of the scope, and the file and line that makes it available on `{{PIN_CLASS}}`.
If you cannot resolve it, say so and stop.
```

## Success

The scope line is the concern, and the include line is the one in the gold. An answer that invents a `scope` on the model fails symbol resolution. Quoting the concern because the word matched, without the include, is relevance at most.

## Hypothesis

RubyMine should win when the include is a literal constant it has indexed. Ruby LSP should do the same when that constant is in its index. An include through a helper, or a concern pulled in by a class method, is the case a language server often misses. The pin is a literal `include`, so both may hit. Write that in the result if the gold include is literal.

CodeGrasp search may retrieve the concern chunk by the scope name. Retrieval is not the include link. There is no symbol tool yet (F-18). The README's server is `index`, `search`, and `status`.

## Record

Copy into `evals/results/YYYY-MM-DD-s02-scope-concern-<config>.md`. Fill the gold first.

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
- gold: scope file and line, include file and line
- scores: symbol, metaprogramming, relevance, tokens, latency, friction
- invalid:
- skip:
