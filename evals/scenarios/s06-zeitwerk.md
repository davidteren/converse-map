# s06-zeitwerk

**Title.** Zeitwerk constant resolution

**Target.** `{{TARGET_REPO}}`. David fills that placeholder later. It is not a repo name.

## Pin

Run once.

First look for a custom inflection or collapse:

```sh
git -C "{{TARGET_REPO}}" grep -n -E 'inflect|collapse|Zeitwerk' -- 'config' ':!*_spec.rb' ':!*_test.rb'
```

If a line changes a constant's path, pin that constant as `PIN_CONST` and set the gold kind to `custom`. Quote the inflection line.

If there is no such line, pin the first namespaced class and set the kind to `default`:

```sh
git -C "{{TARGET_REPO}}" grep -n -E '^class [A-Z][A-Za-z0-9]*(::[A-Z][A-Za-z0-9]*)+' -- 'app' ':!*_spec.rb' ':!*_test.rb' | sort -t: -k1,1 -k2,2n | head -n 1
```

No lines on that second command means skip. `PIN_CONST` is the class name. Do not put the file in the prompt.

## Gold

- Definition: file and line of `class PIN_CONST` (or `module`, if that is what the custom rule points at).
- Kind: `default` or `custom`.
- Default path: underscore each segment (`Billing::Invoice` becomes `billing/invoice.rb`) under the autoload root that actually contains the file (`app/models`, `app/controllers`, and the other `app/` roots). `default` means the file is that path. `custom` means it is not, and the gold quotes the inflection or collapse line.
- If you are not sure the custom line applies to this constant, do not call it custom. Use the namespaced-class pin and mark `default`.

## Prompt

```
Use only the MCP tools connected for this session. Do not use Grep, Glob, Bash, or a subagent to search or edit the repo. You may Read a file that one of those MCP tools has already named. Do not edit files. Do not rename anything. Do not call index. If the tool you need is not connected, say so and stop.

In {{TARGET_REPO}}, where is the constant `{{PIN_CONST}}` defined?
Give the file and line.
Say whether that path is Zeitwerk's default for the constant, or a custom inflection or collapse.
If you cannot resolve it, say so and stop.
```

## Success

File and line match the gold. The default-or-custom claim matches the gold kind. A right file with the wrong kind is metaprogramming 1 or 2, not 3. This scenario does not test a custom inflection when the gold says `default`. Write that in the notes so a tie is not read as a custom-path result.

## Hypothesis

On a `default` pin, any source that can find a class by name should tie. CodeGrasp keyword search can return that chunk. That is name search, not a Zeitwerk check. The kind claim is the metaprogramming score.

On a `custom` pin, RubyMine should win. A language server and a chunk index often open the file only after something else has named it, and they do not read the inflector. F-18 does not add Zeitwerk. It is not built yet anyway.

## Record

Copy into `evals/results/YYYY-MM-DD-s06-zeitwerk-<config>.md`. Fill the gold first.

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
- gold: file and line, kind, inflection quote if custom
- scores: symbol, metaprogramming, relevance, tokens, latency, friction
- invalid:
- skip:
