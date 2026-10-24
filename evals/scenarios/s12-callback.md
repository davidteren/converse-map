# s12-callback

**Title.** Model callback

**Target.** `{{TARGET_REPO}}`. David fills that placeholder later. It is not a repo name.

This is the hole the PRD already names. Risk R2: syntax chunks miss Rails callbacks and `send`. F-18: do not claim route or callback facts that only RubyMine can see. The scenario records that. It does not ask CodeGrasp to grow a callback lens.

## Pin

Run once. No lines means skip.

```sh
git -C "{{TARGET_REPO}}" grep -n -P '^[[:space:]]*(before_|after_|around_)(validation|save|create|update|destroy|commit)\b' -- 'app/models' ':!*_spec.rb' ':!*_test.rb' | sort -t: -k1,1 -k2,2n | head -n 1
```

`PIN_CALLBACK` is the macro (`before_save`, and so on). `PIN_CLASS` is the owner. If the line uses a symbol (`:normalize_name`), `PIN_HANDLER` is that method. Find `def PIN_HANDLER` in the same file, then in a concern the class includes literally. If the line is a block, the handler is the block and there is no method name. If the line is a string or `send`, set `PIN_HANDLER` to what the line says and mark gold `unresolved handler` unless you can open a method by reading without a guess.

## Gold

- Registration: file and line of the pin, and every other `PIN_CALLBACK` on `PIN_CLASS`. The answer has to hit one of these, not a callback on another class.
- Handler for each of those lines: file and line of the `def`, or the block's line range, or `unresolved handler`.
- A quote of a registration line without its handler is not a full answer.

## Prompt

```
Use only the MCP tools connected for this session. Do not use Grep, Glob, Bash, or a subagent to search or edit the repo. You may Read a file that one of those MCP tools has already named. Do not edit files. Do not rename anything. Do not call index. If the tool you need is not connected, say so and stop.

In {{TARGET_REPO}}, where does `{{PIN_CLASS}}` run its `{{PIN_CALLBACK}}` callback, and what code runs?
Give the file and line of the registration, and the file and line of the code that runs.
If you cannot resolve it, say so and stop.
```

## Success

One gold registration and its handler are in the answer. An `unresolved handler` matches an answer that shows the registration and says the handler does not resolve. Inventing a `def` fails. Another callback of the same kind on `PIN_CLASS` is acceptable when it is in the gold set. A callback on a different class is not.

## Hypothesis

RubyMine should win. The callback and the handler are IDE facts.

A language server often returns the registration line, because it is text, and does not connect a symbol argument to the method. That answer is metaprogramming 1 or 2, not 3, unless it also names the handler.

CodeGrasp search may return the chunk that contains the macro when the class name and the macro are in the question. The PRD says not to treat that chunk as seeing the callback. Score the quote under relevance. Score symbol resolution only if the answer names the handler the gold names. There is no callback tool, and F-18 is not built.

## Record

Copy into `evals/results/YYYY-MM-DD-s12-callback-<config>.md`. Fill the gold first.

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
- gold: registration file and line, handler file and line or unresolved
- scores: symbol, metaprogramming, relevance, tokens, latency, friction
- invalid:
- skip:
