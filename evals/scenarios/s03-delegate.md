# s03-delegate

**Title.** Delegated method

**Target.** `{{TARGET_REPO}}`. David fills that placeholder later. It is not a repo name.

## Pin

Run once. No lines means skip.

```sh
git -C "{{TARGET_REPO}}" grep -n -E '^[[:space:]]*delegate[[:space:]]+:' -- 'app' ':!*_spec.rb' ':!*_test.rb' | sort -t: -k1,1 -k2,2n | head -n 1
```

`PIN_METHOD` is the first symbol passed to `delegate`. `PIN_CLASS` is the class that owns the line. `PIN_TO` is the `to:` target when the line has one. If the line has no `to:`, take the next hit. If none of the first five hits have `to:`, skip.

## Gold

- The `delegate` line: file and line.
- The target method, when `PIN_TO` names an association or a method whose class you can open by the s01 association rule or by a literal `class`. File and line of `def PIN_METHOD` on that class, or `file not found` if the method is generated and has no `def`.
- A right answer has to name the `delegate` line. Naming only the target `def` is incomplete. Naming a different `def PIN_METHOD` on an unrelated class is wrong.

## Prompt

```
Use only the MCP tools connected for this session. Do not use Grep, Glob, Bash, or a subagent to search or edit the repo. You may Read a file that one of those MCP tools has already named. Do not edit files. Do not rename anything. Do not call index. If the tool you need is not connected, say so and stop.

In {{TARGET_REPO}}, where is `{{PIN_CLASS}}#{{PIN_METHOD}}` defined?
Give the file and line. If it is delegated, name the `delegate` line and where the target method lives.
If you cannot resolve it, say so and stop.
```

## Success

The gold `delegate` line is in the answer, and the target matches the gold when the gold has a file. An answer that only finds some other `def` with the same name fails.

## Hypothesis

RubyMine should win. `delegate` defines a method the IDE model can jump through. A language server often shows the `delegate` line as text and does not treat it as the definition of `PIN_METHOD`. Record which of those Ruby LSP did.

CodeGrasp search can return the `delegate` chunk when the method name is in the index. That is a quote, not a resolved delegation. F-18 is not built. Do not expect a symbol tool.

## Record

Copy into `evals/results/YYYY-MM-DD-s03-delegate-<config>.md`. Fill the gold first.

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
- gold: delegate file and line, target file and line or file not found
- scores: symbol, metaprogramming, relevance, tokens, latency, friction
- invalid:
- skip:
