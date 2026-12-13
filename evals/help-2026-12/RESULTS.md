# Which help should giggle-stack load?

Use the local help guide. All six guided notes gave the right four commands and install advice. None of the three unaided notes could name the commands. Keeping pstack's longer help would have required a two-point lead with no lost probes under the [decision rule](PREREG.md).

| Available guidance | Bytes available | Scores out of 20 | Median | Command probes |
| --- | ---: | --- | ---: | ---: |
| A, current giggle-stack and pstack | 498,358 | 18, 18, 19 | 18 | 30/30 |
| B, local domain guidance | 27,293 | 18, 19, 19 | 19 | 30/30 |
| C, worker instruction only | 163 | 6.5, 7, 8 | 7 | 6/30 |

A and B overlap. The one-point difference cannot establish better writing. The useful difference is that B does the job without loading upstream help. C got points for avoiding bad commands even when it gave no commands. No guided note explained both model selection and budget.

Read the [anonymous notes](drafts.jsonl) with `jq -r '.id, .body' evals/help-2026-12/drafts.jsonl`. Each score adds the six probe values to the average of the two rating totals. Fields follow registration order. The notes come from isolated copies and their relative links refer to those copies.

```sh
jq -sr 'sort_by(.run)[] | [.run, (.probes | add), ((.probes | add) + (.ratings | map(add) | add / 2))] | @tsv' evals/help-2026-12/drafts.jsonl
```

## What ran

The starting revisions were giggle-stack `fc65568` and cursor/plugins `ab87fbc`. The registration SHA-256 was `c19cd75ddacb7adc42298a0eb30925b6735d6effa01e745a67ad0159d5847150`. After an excluded minimal pilot, Codex 0.177.3 ran Astra 6.3 at low effort in nine separate Bubblewrap workspaces with a one-commit history. All wrote only START.md. The client disabled plugins. Every worker received a conditional pointer to local help. Reserved terms were replaced in the copied guides. The trial measured the advice available for one request. It did not measure automatic discovery or total tokens.

Claude Opus 5.5 rated the anonymous notes twice without tools. The second pass reversed the order and changed labels. Only note I changed, losing one walkthrough point. By chance the shuffle grouped the three conditions together. Formatting, links and missing-document caveats could also reveal which notes had guidance. Median note sizes were 1,049, 1,225 and 1,226 bytes respectively. The longest group scored lowest.

All nine transcripts showed the worker read. All six guided sessions read the map and at least part of each local guide for help, setup, go-deep, giggle-mode and walk-me-through. Only A opened the wrapper instructions, pstack help and Claude adapter. All three A sessions tried an absent plugin README. A3 also missed the installed cache path before opening the supplied copy. All three C sessions missed the help path, searched the sandbox and inspected their own initial commit. They found only worker.md. No run reached another condition, prior history or grading files.

The shipped version makes command exclusions explicit and reads model defaults from the installed dependency. The [live recipe](../../.agents/skills/verify-giggle-stack/features/plugin-load.md) checks routing separately with real plugins.

## Scope of the audit

[Inventory](inventory.tsv) records each guide's bytes, baseline line ranges and successful content reads per group. Zero includes unavailable files. Listings alone do not count. C marks a repeated claim, E a mechanical rule and J a decision or operational safeguard. The command map is structured data. Fixtures, licences, historical records and symlink aliases are outside the local totals.

| Guides | Files before and after | Bytes before | Bytes after |
| --- | --- | ---: | ---: |
| Shipped giggle-stack | 40 to 36 | 57,906 | 55,060 |
| Maintainer and mixed audience | 14 to 14 | 66,403 | 61,356 |
| Pinned Cursor distribution | 160 to 160 | 494,982 | 494,982 |
| Pinned Claude Code distribution | 149 to 149 | 432,615 | 432,615 |

The upstream rows share a path relative to the two plugin roots. The last byte column gives the unchanged Claude Code size. Open counts for these rows refer to the Claude copy. Line numbers use Cursor source. Both trees contain 43 report fixtures. Only Cursor has the 11 dormant automation guides. Excluding those leaves 106 guides per distribution. We screened examples and inactive workflows for relevance. This task gives no evidence for removing unrelated skills. Upstream files and installed plugins stayed unchanged.
