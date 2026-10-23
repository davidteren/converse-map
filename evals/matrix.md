# Config matrix

Seven configs. One Claude Code session each. The runbook says how to make the connected servers match the row. Expected strength is a hypothesis from the docs, not a result. The results folder is where a run confirms or drops it.

CodeGrasp, as the README describes it today, answers `search` from the keyword lens and the vector lens. It returns a path, a line range, and a snippet. It does not yet expose exact search (F-17) or symbol lookup (F-18). Symbol lookup, when it exists, talks to a language server and does not claim route or callback facts that only RubyMine can see.

Claude Code's own Grep, Glob, and Bash stay off for every row, including baseline. Otherwise every config collapses into the same search.

| Slug | Sources | When to use | Expected strength | Expected weak spot |
|---|---|---|---|---|
| `baseline` | None | The control, once per scenario | Shows what the model does when it is told it has no intel tool and may not grep | No file, no line, unless it cheats. A cheat is an invalid run |
| `ruby-lsp` | Ruby LSP | RubyMine is closed, and the question is a Ruby definition or a reference the language server indexes | Static constants and methods it parsed. A literal `class_name` or a literal `include` when the server resolves it | Routes, dynamic finders, callbacks, and `send`. The PRD treats a language server as thinner than RubyMine (R6, F-18). Vague "where is this handled" |
| `jetbrains` | RubyMine MCP | RubyMine is already open. The question is a Rails fact, a caller list, or a rename set | Associations, `delegate`, routes (`get_rails_routes`), models (`get_rails_models`), call hierarchy (`analyze_calls`), symbol info (`get_symbol_info`, `search_symbol`) | A vague question that is not a symbol. Any run while the IDE is quit. Setup weight |
| `codegrasp` | CodeGrasp | The question is a feature in ordinary words, and the index already exists | Finding a file and a line range by meaning and by words (F-10) | Symbol resolution, caller lists, rename sets, routes, and callbacks. A retrieved chunk is not one of those facts |
| `ruby-lsp-codegrasp` | Ruby LSP and CodeGrasp | The IDE stays closed. Search should find the area, and the language server should check the symbol | The pair of those two strengths | The same Rails holes as Ruby LSP alone. Two tool lists in the prompt |
| `jetbrains-codegrasp` | RubyMine MCP and CodeGrasp | The IDE is already open, and the question may be vague before it becomes a Rails fact | Meaning search plus the IDE's Rails facts. The candidate the docs point at when both are up | RubyMine's memory, plus an index on disk. Extra tools that can drown a short answer |
| `all` | All three | Only to see whether the third source changes the answer | Nothing the better pair missed, until a result says otherwise | More tools, more tokens, and the heavier setup. Prefer this row only when a pair ties on a gold the third source could break |

`rename_refactoring` stays disabled in every JetBrains row. The rename scenario asks for a list. It does not ask for an edit.

## Optional hygiene track

Static analysis only. Not code navigation, and not a replacement for RubyMine MCP, Ruby LSP, or CodeGrasp. Sonar does not resolve symbols. Any row here can sit beside any of the seven nav configs. None of them is a filename token, and none of them blocks or changes the twelve scenarios. No Sonar scenario is written yet.

When a scenario is written later, leave room for sonar-ruby and for SonarJS / TypeScript, including whether analysis flags Stimulus (Hotwire) controllers and `data-*` wiring in a Rails app or stays silent on them.

| Row | What is on | When to note it | What it is for |
|---|---|---|---|
| SonarLint connected | SonarLint talking to a SonarQube server | The server is already up, and you want its issues while a nav config runs | Issues already computed for the project. A file and a rule. Not a definition, a caller, or a route |
| SonarLint standalone | SonarLint with no server | You want a local issue list and you are not standing up SonarQube | Whatever the local analyzer reports. Still an issue list, not navigation |
| None | No SonarLint and no SonarQube | The twelve nav scenarios as they are | The default. Run the nav matrix with nothing from this track |
