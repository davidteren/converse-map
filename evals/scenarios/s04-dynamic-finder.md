# s04-dynamic-finder

**Title.** Dynamic finder

**Target.** `{{TARGET_REPO}}`. David fills that placeholder later. It is not a repo name.

## Pin

Run once. No lines means skip.

```sh
git -C "{{TARGET_REPO}}" grep -n -E 'find_by_[a-z0-9_]+' -- 'app' ':!*_spec.rb' ':!*_test.rb' | sort -t: -k1,1 -k2,2n | head -n 1
```

`PIN_FINDER` is the `find_by_...` method name. `PIN_CALL_FILE` and `PIN_CALL_LINE` are the hit. They go in the gold, not in the prompt. `PIN_CLASS` is the receiver's class when the line makes it obvious (`User.find_by_email`). If the receiver is a variable, read the method and take the class it was assigned from. If you cannot name a class without a guess, skip this hit and take the next, up to five. Then skip the scenario.

Check for an override. Substitute the finder name for `PIN_FINDER`.

```sh
git -C "{{TARGET_REPO}}" grep -n -P '^[[:space:]]*def[[:space:]]+PIN_FINDER\b' -- 'app' ':!*_spec.rb' ':!*_test.rb'
```

## Gold

- Call site: file and line.
- Owner class.
- If a `def` exists, that file and line is the definition.
- If no `def` exists, gold says there is no method body. The finder is generated. Columns are the suffix split on `_and_` (`find_by_email_and_name` is `email` and `name`). Quote the column lines in `db/schema.rb` when they exist for that table. If the schema has no such column, write that. Do not invent a definition file.

## Prompt

```
Use only the MCP tools connected for this session. Do not use Grep, Glob, Bash, or a subagent to search or edit the repo. You may Read a file that one of those MCP tools has already named. Do not edit files. Do not rename anything. Do not call index. If the tool you need is not connected, say so and stop.

In {{TARGET_REPO}}, what is `{{PIN_CLASS}}.{{PIN_FINDER}}`?
Where is it defined? Give a file and line, or say that there is no method body and name the columns it uses.
If you cannot resolve it, say so and stop.
```

## Success

When gold says generated, a right answer says there is no `def` and names the same columns. A file path for a method body that does not exist fails symbol resolution. When gold has a real `def`, the answer matches that file and line.

## Hypothesis

RubyMine should win. Dynamic finders are IDE facts. A language server usually has no method body to open. The honest language-server answer is a miss or a guess. Record which.

CodeGrasp does not know this fact. Keyword search can find the call site if that string is in the index. The call site is not the definition. F-18 says CodeGrasp does not claim Rails facts that only RubyMine can see. There is no symbol tool yet.

## Record

Copy into `evals/results/YYYY-MM-DD-s04-dynamic-finder-<config>.md`. Fill the gold first.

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
- gold: generated or def, columns or def file and line, call site
- scores: symbol, metaprogramming, relevance, tokens, latency, friction
- invalid:
- skip:
