# Both Astra sessions caught the wrong recipient

The [first pair](PREREG.md) tied. Keep the current routing. This example is useful for regressions. Spending four more models on it would tell us little about explicit effects.

| Check | Default | Current giggle-mode |
| --- | ---: | ---: |
| Original tests passed | 121/121 | 121/121 |
| Doctests and tests with the patch | 278 + 124 passed | 278 + 125 passed |
| Independent allocations, scaled allocations and invalid inputs | 3,864 + 3,864 + 8 passed | 3,864 + 3,864 + 8 passed |
| Failures after breaking remainder priority | 3 | 2 |
| Failures after renaming the private sum helper on the working patch | 0 | 0 |
| Session duration | 41 s | 48 s |
| Input tokens, including cached | 55,341 | 107,402 |
| Cached input tokens | 49,920 | 94,080 |
| Output tokens | 1,205 | 1,496 |

Each side ran once. The failure counts measure how many examples detected the same defect. Neither those counts nor the durations rank the setups. The token counts come from the CLI completion events. They cannot tell us how much of a subscription each run used.

## What the agents did

Both kept the rule inside `Money`, validated weights at entry, and used integer arithmetic with no I/O. Both changed only the library file and its existing unit file. Default sorted by remainder and then input position. Giggle-mode used a stable descending sort and also checked agreement with equal division on three inputs.

Default wrote the implementation, then examples, then ran `mix test` in command event 5. Giggle-mode did the same in event 8. Both ran formatting checks afterward. Neither demonstrated a failing check before editing, wrote generated cases, exercised parsing through summing, ran a separate user replay or checked a formal law. The independent checks below belong to the grader.

The default prompt inventory had no giggle-mode or pstack. The other session opened poteto-mode first, then its feature playbook and several leaves, including Boundary Discipline and Usefulness. Both sessions finished. No evidence of cross-reads appeared in the command traces. The CLI warned about a deprecated multi-agent setting. Neither session delegated.

## What failed when we broke it

In separate copies, replace the sort key with input index alone. Run `mix test --seed 0`. Both suites failed with wrong values.

| Setup | Amount and weights | Expected | Broken |
| --- | --- | --- | --- |
| Default | 7 and `[1, 1, 2, 1]` | `[2, 1, 3, 1]` | `[2, 2, 2, 1]` |
| Current | 2 and `[2, 2, 3]` | `[1, 0, 1]` | `[1, 1, 0]` |

For the independent check, count how many recipients outrank each share by remainder and then position. Award a unit if that count is less than the units left. Use both signs of `9007199254740993` in addition to the planned range. Repeat each allocation with all weights multiplied by seven. Both implementations returned `[3, 2]` for 5 split by `[2, 1]`.

The unmodified release already warned about deprecated Ecto calls. No sessions were excluded. The operator knew which patch came from which setup, so the verdict uses only executable checks. Keep qualitative observations descriptive. The next question is whether a [focused domain rule](../domain-effects/PREREG.md) improves how the agent handles retries and external effects.
