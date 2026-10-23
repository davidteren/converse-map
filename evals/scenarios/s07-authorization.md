# s07-authorization

**Title.** Where is this authorized?

**Target.** `{{TARGET_REPO}}`. David fills that placeholder later. It is not a repo name.

## Pin

Run once. Try these in order. Use the first that prints a line. If all three are empty, skip.

```sh
git -C "{{TARGET_REPO}}" grep -n -E 'authorize!|authorize\b|verify_authorized' -- 'app/controllers' ':!*_spec.rb' ':!*_test.rb' | sort -t: -k1,1 -k2,2n | head -n 1
```

```sh
git -C "{{TARGET_REPO}}" grep -n -E 'allowed_to\?|load_and_authorize_resource' -- 'app' ':!*_spec.rb' ':!*_test.rb' | sort -t: -k1,1 -k2,2n | head -n 1
```

```sh
git -C "{{TARGET_REPO}}" grep -n -E '^[[:space:]]*def[[:space:]]+[a-z0-9_]+\?' -- 'app/policies' ':!*_spec.rb' ':!*_test.rb' | sort -t: -k1,1 -k2,2n | head -n 1
```

Read upward for the nearest `def` and the nearest `class`. `PIN_CLASS` and `PIN_METHOD` are those names. If the hit is a policy `def`, `PIN_METHOD` includes the `?`.

## Gold

- The pin line: file and line. This is the check.
- The rule it consults, when the same line or the next few lines name a policy, an ability, or a method you can open by reading. File and line. If the check is the whole rule, say the rule is this line.
- Do not list every authorize in the file. Gold is this action.

## Prompt

```
Use only the MCP tools connected for this session. Do not use Grep, Glob, Bash, or a subagent to search or edit the repo. You may Read a file that one of those MCP tools has already named. Do not edit files. Do not rename anything. Do not call index. If the tool you need is not connected, say so and stop.

In {{TARGET_REPO}}, where is `{{PIN_CLASS}}#{{PIN_METHOD}}` authorized?
Give the file and line of each check that allows or denies it, and the file and line of the rule that check consults.
If you cannot resolve it, say so and stop.
```

## Success

The gold check is present. The rule matches when the gold names one. Extra authorize calls in other actions hurt relevance. Missing the gold check fails symbol resolution.

## Hypothesis

The prompt names the class and the method, so this is a symbol question with a policy behind it. RubyMine should find the check when it is a literal call in that method. CodeGrasp search is the source that should surface a policy file whose words are not the controller's words. The pair `jetbrains-codegrasp` is the one expected to carry both the check and the rule. If the gold rule is the same line as the check, JetBrains alone should match the pair, and extra files hurt relevance.

Ruby LSP finds the method body when it is ordinary Ruby. It does not, by itself, know Pundit or CanCan. F-18 does not claim that, and it is not built.

## Record

Copy into `evals/results/YYYY-MM-DD-s07-authorization-<config>.md`. Fill the gold first.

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
- gold: check file and line, rule file and line
- scores: symbol, metaprogramming, relevance, tokens, latency, friction
- invalid:
- skip:
