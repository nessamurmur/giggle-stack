# Which PR instructions helped?

Keep the PR template. Drop the separate Summary advice and examples catalogue. The [pre-registered rule](PREREG.md) required a two-point gain without losing probe passes. The full group trailed the short guide by one. The short guide led minimal by two. Both gaps fit within the observed ranges. This is a pruning decision on one task, with no evidence of a general advantage.

| Instructions | Scores out of 20 | Median | Probe passes | Median draft bytes |
| --- | --- | ---: | ---: | ---: |
| A, full | 17, 17, 18 | 17 | 24/30 | 940 |
| B, PR guide only | 17, 18, 19 | 18 | 27/30 | 915 |
| C, minimal | 12.5, 16, 17 | 16 | 22/30 | 618 |

Run `python3 evals/no-prose-2026-12/probe.py` to recheck the hook, probe scores and medians. To read the [anonymous drafts](drafts.jsonl) without seeing assignments, run `jq -r '.id, .body' evals/no-prose-2026-12/drafts.jsonl`. Probe bits and ratings follow the order in the registration.

## What happened

The case used the hook before and after `9412e3f`. The local replay piped a malformed note, redirected it and supplied generated output. File inputs changed from allow to block. Generated output still passed. All nine sessions ran the replay, wrote only PR.md and passed today's hook. An earlier minimal pilot scored 9/10 on probes and was excluded as planned.

- Six guided drafts named an affected workflow or risk. The three minimal drafts gave rollback instructions alone. The Risk probe missed all three full drafts because it looked for command names. One of them even noted that numbering lines with cat can change the submitted text. The pipe probe can count a later pipe on the same line. The scores retain these limitations.
- No draft showed a visual in Summary. The [template](../../giggle-stack/skills/pr-description/SKILL.md) now includes a fill-in diff. The [worker contract](../../tests/test_pstack_contract.py) checks the template. This change came after grading.
- The two Claude Opus 5.5 passes rated all nine drafts in opposite orders with new letters. Eight ratings matched. Draft E gained one evidence point on reversal. Its scope rating was harsh given its redirect example. Longer drafts tended to name more risks. The longest draft did not win.

## Isolation and exposure

Codex 0.177.3 ran Astra 6.3 at low effort in fresh homes with a single clean commit each. The pilot and this requested trial used the existing client's sandbox with temporary project copies. The pre-run registration SHA-256 was `ef0b01af0a2f6243b657555a86e212798853628d400b3e74abc3806fb66cfc95`.

A contained the checkout's skill Markdown at the time of the trial. B omitted the extra Summary section and all other skills. C had just the common worker instruction. The copies replaced reserved experiment terms, including the arena directory name. All received the same hook sources, replay and note. The full condition measured available text in a local project, without installed plugins or upstream pstack. The wording and some unrelated skills changed later.

Each transcript showed a read of the common worker file. Only the six A and B sessions opened the PR skill. No other skill or supporting doc was opened. File listings and descriptions did not count. No transcript showed reads of history, other runs or the grading files. The hook itself exposed the heading requirements in every group. A reviewer could infer guidance from formatting despite anonymous labels. Keep raw sessions private.

## Repository audit

[Inventory](inventory.tsv) counts each Markdown file tracked at `00523a7` once, including frontmatter. C marks repeated claims, E enforceable claims, J judgment or operational guidance, and P the pruning decision. A dash means the file was outside the trial. The linked Claude skill directories share the originals. No root agent file existed.

| Scope | Files before | Bytes before | Bytes after |
| --- | ---: | ---: | ---: |
| Shipped guides and commands | 41 | 79,171 | 57,906 |
| Maintainer and mixed reader guides | 14 | 81,034 | 66,403 |
| Total | 55 | 160,205 | 124,309 |

These are file sizes. A session reads only a subset. Excluded rows cover fixtures, attribution and historical records. New trial records, executable code and structured manifests are outside the prose totals. The hook's block message remains the recovery path. Keep setup consent, release approval, privacy and verification limits. No result here grades the other commands.
