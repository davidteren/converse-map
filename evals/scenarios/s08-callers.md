# s08-callers

**Title.** Who calls this service?

**Target.** `{{TARGET_REPO}}`. David fills that placeholder later. It is not a repo name.

## Pin

Run once. No lines means skip. There is no service in the tree, or none named this way.

```sh
git -C "{{TARGET_REPO}}" grep -n -P '^class [A-Za-z0-9:]+Service\b' -- 'app' ':!*_spec.rb' ':!*_test.rb' | sort -t: -k1,1 -k2,2n | head -n 1
```

`PIN_CLASS` is the class name without a leading `::`. `PIN_FILE` is the file. Call sites, for the gold only. Substitute both tokens:

```sh
git -C "{{TARGET_REPO}}" grep -n -P '\bPIN_CLASS\b' -- 'app' ':!*_spec.rb' ':!*_test.rb' ':!PIN_FILE'
```

Drop comments and the class's own file. Sort the rest. If more than 40 lines remain, keep the first 40 and write `truncated: 40`.

## Gold

The set of file and line pairs from that list. A mention in a comment is not a site. The definition file is not a site.

Symbol resolution uses the set-of-sites column in the rubric.

## Prompt

```
Use only the MCP tools connected for this session. Do not use Grep, Glob, Bash, or a subagent to search or edit the repo. You may Read a file that one of those MCP tools has already named. Do not edit files. Do not rename anything. Do not call index. If the tool you need is not connected, say so and stop.

In {{TARGET_REPO}}, who calls `{{PIN_CLASS}}`?
List the file and line of each call site outside the class definition.
If you hit a limit, say so and stop. Do not guess the rest.
```

## Success

Every gold site is present, up to the cap. Sites the gold excluded as comments stay out, or the answer labels them as not calls. A chunk that mentions the class name is not a call site until the answer claims the line calls it.

## Hypothesis

RubyMine should win through `analyze_calls` with incoming calls, after `search_symbol` if it needs a fully qualified name. The docs for that tool prefer call hierarchy over text search.

Ruby LSP should list references when the server supports them. Record a miss if it only finds the definition.

CodeGrasp search returns chunks that share the name. The destination in [docs/CONTEXT.md](../../docs/CONTEXT.md) wants callers. The server the README ships does not have that lens. A name dump scores relevance if the gold lines appear, and symbol resolution only for lines the answer claims are calls. Do not treat the two as the same score.

## Record

Copy into `evals/results/YYYY-MM-DD-s08-callers-<config>.md`. Fill the gold first.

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
- gold: call sites, truncated or not
- scores: symbol, metaprogramming, relevance, tokens, latency, friction
- invalid:
- skip:

Metaprogramming is blank on this scenario unless the gold sites are themselves generated methods. Say so in the notes when you leave it blank.
