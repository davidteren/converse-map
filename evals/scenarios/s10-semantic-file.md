# s10-semantic-file

**Title.** Find the right file for a feature

**Target.** `{{TARGET_REPO}}`. David fills that placeholder later. It is not a repo name.

The prompt is fixed. Do not rewrite it to name a controller you found.

## Pin

This pin is the gold, not a symbol in the prompt. Run it before Claude Code.

Run these in order. Use the first file that contains `def create`. If none do, skip. Do not change the prompt, and do not switch the gold to a controller the prompt does not describe.

```sh
git -C "{{TARGET_REPO}}" grep -l -E 'class [A-Za-z0-9:]*User[A-Za-z0-9:]*Controller' -- 'app/controllers' ':!*_spec.rb' ':!*_test.rb' | sort | head
```

```sh
git -C "{{TARGET_REPO}}" grep -l -E 'class [A-Za-z0-9:]*Registration[A-Za-z0-9:]*Controller' -- 'app/controllers' ':!*_spec.rb' ':!*_test.rb' | sort | head
```

Read that action. Gold is only:

- The controller action: file and line range of `def create`.
- The model write it calls, when the action names one you can open: file and line of the `save`, `create`, or `new` that persists. One line is enough.
- The route line in `config/routes.rb` that maps this action, when you can see it by reading. If you cannot, leave the route out of the gold and do not require it.

Migrations, factories, and tests are not gold.

## Prompt

```
Use only the MCP tools connected for this session. Do not use Grep, Glob, Bash, or a subagent to search or edit the repo. You may Read a file that one of those MCP tools has already named. Do not edit files. Do not rename anything. Do not call index. If the tool you need is not connected, say so and stop.

In {{TARGET_REPO}}, where does a person get created and saved?
Name the controller action, the model write, and the route, each with a file and a line.
Leave out migrations, factories, and tests.
If you cannot resolve it, say so and stop.
```

## Success

The controller action matches the gold. The model write matches when the gold has one. The route matches when the gold has one. A migration or a factory as the main answer fails relevance. Extra nearby files are the relevance score, not an automatic failure.

Symbol resolution here means the gold files, using the definition column of the rubric (right file and line). Metaprogramming stays blank. This scenario is retrieval.

## Hypothesis

CodeGrasp `search` should win or tie. The question is the one hybrid search is for: ordinary words, a file, and a line range (F-10). The README's `search` tool returns that shape.

RubyMine text search for "user" is noisy. It should still reach the controller if the model asks a tight query. The IDE is not the source this question was built for.

`ruby-lsp-codegrasp` and `jetbrains-codegrasp` should be at least as accurate as CodeGrasp, and worse on tokens if the second source dumps a symbol list. `all` should not beat the better pair. Baseline should stop, because the prompt forbids Grep.

## Record

Copy into `evals/results/YYYY-MM-DD-s10-semantic-file-<config>.md`. Fill the gold first.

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
- gold: controller range, model write, route or omitted
- scores: symbol, metaprogramming, relevance, tokens, latency, friction
- invalid:
- skip:

Leave metaprogramming blank.
