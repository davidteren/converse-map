# s05-route-helper

**Title.** Route helper

**Target.** `{{TARGET_REPO}}`. David fills that placeholder later. It is not a repo name.

## Pin

Run once. No lines means skip.

```sh
git -C "{{TARGET_REPO}}" grep -n -P '[A-Za-z0-9_]+_(path|url)\b' -- 'app' ':!*_spec.rb' ':!*_test.rb' | sort -t: -k1,1 -k2,2n | head -n 5
```

Ignore `asset_path`, `asset_url`, `polymorphic_path`, and `polymorphic_url`. Take the first remaining helper you can map in `config/routes.rb` by reading. Stop after five candidates. `PIN_HELPER` is the helper name without an argument list. If none of the five map, skip. Do not put the route file into the prompt.

## Gold

- Helper name, and one call site (file and line). The call site is for you. The prompt does not include it.
- Route: file and line in `config/routes.rb` (or the drawn route file the application actually loads, if you had to open it to map the helper).
- Controller action: file and line of the action the route names. If the route only redirects or mounts an engine, say that, and do not invent an action.

## Prompt

```
Use only the MCP tools connected for this session. Do not use Grep, Glob, Bash, or a subagent to search or edit the repo. You may Read a file that one of those MCP tools has already named. Do not edit files. Do not rename anything. Do not call index. If the tool you need is not connected, say so and stop.

In {{TARGET_REPO}}, where is the route helper `{{PIN_HELPER}}` declared, and which controller action does it hit?
Give the route file and line, and the action file and line.
If you cannot resolve it, say so and stop.
```

## Success

Route line and action line match the gold. A helper explained as an ordinary Ruby method defined in the app fails metaprogramming, unless the gold really is a hand-written helper and you wrote that down. An engine mount matches only if the gold says so.

On RubyMine older than 2025.3, `get_rails_routes` is absent. Write `skip:` for that tool and score the rest from the tools that connected. A missing tool is not a pass.

## Hypothesis

RubyMine should win through `get_rails_routes`, on 2025.3 or later. F-18 acceptance: CodeGrasp does not claim Rails route facts that only RubyMine can see. Search may find the helper string in a view. That is the call site, not the route.

Ruby LSP is the open question. Some Rails add-ons expose routes from a running app, and a stock language server does not. Record the tools that ran. Do not treat a guess as this repo promising a route lens.

## Record

Copy into `evals/results/YYYY-MM-DD-s05-route-helper-<config>.md`. Fill the gold first.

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
- gold: helper, route file and line, action file and line
- scores: symbol, metaprogramming, relevance, tokens, latency, friction
- invalid:
- skip:
