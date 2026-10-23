# Rubric

Score each dimension from 0 to 3. Leave a dimension blank when the scenario says it does not apply, or when the meter was not shown. A blank is not a 0. Do not add the six scores into one number. A high resolution score and a high friction score are both facts. David reads them across the matrix.

Write the gold before the session. Score the answer against that gold, not against a later reading of the repo.

## Objective or judgment

| Dimension | Kind | What you compare |
|---|---|---|
| Symbol resolution | Objective | Gold file and line, or the gold set of sites |
| Rails metaprogramming | Objective | The mechanism and the target named in the gold |
| Relevance | Judgment | How much of the reply a person would keep |
| Tokens and cost | Objective when shown | The client's token count for the turn, tool results included. Dollars if the client or OpenRouter shows them for that turn |
| Latency | Objective | Wall clock from sending the prompt to the final answer. The index build is not part of it |
| Setup friction and memory | Judgment | What you had to start, restart, or leave resident. Memory means RAM, not whether the model remembered |

A boundary call on an objective dimension is still a judgment. Write one line that says which anchor you used.

## Symbol resolution

For a definition, the gold is a file and a line. For a caller list or a rename list, the gold is a set of sites. The scenario says which.

| Score | Definition | Set of sites |
|---|---|---|
| 0 | Wrong file, or a confident wrong line. An invented method body. | Misses most of the gold, or lists a different feature |
| 1 | Right file, wrong line, or the right symbol buried in wrong ones | About half the gold sites, with extras that are not sites |
| 2 | Right declaration. The quoted lines contain the gold line, but the reported line number is off | Gold sites are present. Extras are real mentions that are not references, and the answer separates them or keeps them few |
| 3 | File and line match the gold. An honest "cannot resolve" matches a gold that says there is no static definition | Every gold site is present, and extras are labeled as not references. A stated cap matches the gold's cap |

A chunk that quotes the right line because the words matched is not a resolved symbol. Score symbol from the claim ("this is the definition", "these are the callers"), and score the quote under relevance.

## Rails metaprogramming

The mechanisms are association inference, a scope in a concern, `delegate`, a dynamic finder, a route helper, Zeitwerk's path, and a callback. `send` is the same hole when a scenario hits it.

| Score | Answer |
|---|---|
| 0 | Treats a generated method as an ordinary `def`, or misses the mechanism the gold names |
| 1 | Names the mechanism, and not the target |
| 2 | Names the mechanism and the target file |
| 3 | Names the mechanism, the target file and line, and the inference the gold records (`class_name`, a prefix, an inflection, a collapse) |

When the gold says the path is Zeitwerk's default and there is no custom inflection, a right file and line with "default path" is a 3. Do not require a custom inflection the pin did not find.

## Relevance

| Score | Answer |
|---|---|
| 0 | Off topic, or a dump that never names the gold |
| 1 | Right area, mostly noise |
| 2 | The gold is easy to see, and some extra files come along |
| 3 | The lines a person would open, and little else |

## Tokens and cost

If the client does not show a token count for the turn, write `not shown` and leave the score blank. Do not estimate. If it shows dollars and not tokens, write the dollars and leave the score blank.

Count the whole turn, including tool results.

| Score | Tokens |
|---|---|
| 0 | Over 80,000 |
| 1 | 30,000 to 80,000 |
| 2 | 8,000 to 30,000 |
| 3 | Under 8,000 |

These bands are a yardstick for the harness. They are not a claim about CodeGrasp pricing. The first `codegrasp index` is not part of this score. F-21 still owns the Augment comparison.

## Latency

Use a clock. Record the seconds in the notes.

| Score | Wall clock |
|---|---|
| 0 | No answer, or over 5 minutes |
| 1 | 2 to 5 minutes |
| 2 | 30 seconds to 2 minutes |
| 3 | Under 30 seconds |

A session you abandoned because a server would not connect is latency 0 and friction 0. Write the reason.

## Setup friction and memory

Score the config you actually ran, not the one you wish were installed.

| Score | What it took |
|---|---|
| 0 | Could not run. The IDE was required and quit, the plugin was missing, the index was missing, or the machine was swapping so hard the session was unusable |
| 1 | Ran only after a restart, a reindex, or with both RubyMine and a language server resident |
| 2 | Ran with one extra resident process, or an index that was already built |
| 3 | Already configured. No extra resident process for this config, and no reindex |

For a combined config, the score follows the heavier source. RubyMine open counts as a resident process. A language server the plugin started counts as one. An existing `.codegrasp/` index does not, until you had to rebuild it.

On the failure scenario, friction records the setup you were told to break. A quit IDE is not a 0 if the point of that config was to observe the miss and the client reported it. A 0 is a setup so broken you learned nothing.
