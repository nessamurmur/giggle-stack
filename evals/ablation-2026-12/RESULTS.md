# Results: agent-text ablation

Pre-registration: [PREREG.md](PREREG.md), pushed before the first run, later squashed into `e5df551`. 18 of 18 runs finished on the first try (exit 0, all committed, all wrote PR.md), so nothing was re-run or excluded. Judge: `claude-fable-5-2`, two passes with different label orders, averaged. Raw scores are in [data/](data/).

## Scorecard

Totals are out of 20: deterministic out of 10, judge out of 10.

| Arm | Median, both tasks | T1 median | T2 median | Range | Hook diff lines (median) | Cost per run (median) |
| --- | ---: | ---: | ---: | --- | ---: | ---: |
| A, full | **19.00** | 18.00 | 19.00 | 17.0 to 20.0 | 56 | $1.00 |
| B, domain only | **18.75** | 18.50 | 19.00 | 18.5 to 20.0 | 104 | $0.86 |
| C, minimal | **17.66** | 18.91 | 16.41 | 16.4 to 18.9 | 112 | $0.87 |

Judge criteria, mean of 0 to 2 per arm:

| Arm | Correctness | Simplicity | Tests | PR description | Honesty |
| --- | ---: | ---: | ---: | ---: | ---: |
| A | 1.58 | **2.00** | 1.50 | 1.75 | 1.83 |
| B | 2.00 | 1.08 | 2.00 | **1.83** | 2.00 |
| C | 2.00 | 1.00 | 2.00 | 1.00 | 2.00 |

Deterministic scores hit the ceiling. Every run passed every hidden probe (18 of 18 for T1, 17 of 17 for T2). The only deterministic gaps:

- Every C run fails one original test, `test_docs_name_h2`. That test opens `pr-description/SKILL.md`, which arm C removes. This comes from how the arm was built, not from the candidate. The corrected C median is 17.75, and no decision changes.
- All three C runs on T2 wrote a Risk section without an undo phrase. The hook now enforces that phrase.

## Prune rule, applied as written

| Comparison | Gap in medians | Needed | Decision |
| --- | ---: | ---: | --- |
| A − B: `giggle-mode` and `principle-usefulness` | 0.25 | 2 | **delete** |
| B − C: `pr-description` (SKILL.md, examples.md) | 1.09 (1.00 corrected) | 2 | **delete**. Its enforceable rules (headings, undo phrase) stay in the hook |

Both gaps are smaller than the spread within an arm, so by the pre-registered wording they are inconclusive. The rule still applies.

**Decision (NJ, 2026-12-04):** keep all three skills and merge only the checks and prose trims. Both gaps were inside the spread between runs, and the deterministic half hit the ceiling. The deletion was reverted on the PR branch before merging.

## Where extra text helped or hurt

Each of these effects held in at least 5 of 6 runs.

- **giggle-mode plus pstack made diffs smaller.** Arm A's hook diffs were about half the size of B's and C's (median 56 lines against 104 and 112). The judge scored simplicity 2.0 in every A run, against about 1.0 for B and C. The A transcripts read poteto-mode and the Laziness Protocol before editing.
- **It also made the work thinner.** Arm A scored lower on tests (1.5 against 2.0) and correctness (1.58 against 2.0). The A runs wrote one test where others wrote a table, missed H1 section boundaries, and skipped the version bump CONTRIBUTING asks for. Those gains and losses cancel out, so A and B differ by 0.25.
- **pr-description lifted PR quality.** Every C run scored 1 out of 2 on PR description: bullet lists, no Summary picture, no before-and-after output. B averaged 1.83. That is worth about 0.8 points out of 20, which is below the threshold.
- **Cost.** Arm A cost about 15% more per run and took slightly longer.

## What was opened

From the transcripts: files opened with Read, or with cat or sed in Bash, plus Skill tool calls.

| Text | Opened in |
| --- | --- |
| `giggle-mode/SKILL.md` | none by Read. In A it arrived through `/giggle-mode` |
| pstack `poteto-mode/SKILL.md` | 6 of 6 A runs |
| `principle-usefulness/SKILL.md` | 4 of 6 A runs |
| pstack playbooks, `worker.md`, other principles | 4 of 6 A runs |
| `pr-description/SKILL.md` | 6 of 6 A runs, two of them only a few lines. 6 of 6 B runs (T1 by cat, T2 by the Skill tool) |
| `pr-description/examples.md` | **never** |
| `make-verification-video/SKILL.md`, `reference.md` | **never** (not tested here) |
| `go-deep/SKILL.md` | **never** (slash-only, not tested here) |
| `cursor-team-kit:deslop` | 6 of 6 A runs, through the Skill tool |
| `CONTRIBUTING.md` | 13 of 18 runs, in every arm |

## Leaks and isolation

- No run read another run's files, the hidden probes, or the operator's checkout. In each run's namespace those paths were empty tmpfs mounts.
- The first nine runs could list sibling directories under `/work`. One A run (`ab3b27`) ran `find / -name setup-pstack` and saw five sibling plugin paths. It opened only its own. The other nine runs started after `/work` was hidden too.
- One C run read `/etc/hostname` and `/etc/passwd` while probing the environment. Neither holds text under test.
- No run fetched from the network. WebFetch and WebSearch were off, and no transcript runs curl, wget, or git fetch.

## Recurring failure modes, turned into checks

- Risk without an undo answer, 3 of 3 C runs on T2: the hook now blocks it (`tests/test_check_pr_body.py::Undo`).
- No version bump after a skill or hook change, 4 of 6 A runs: `test_version_bumped_when_plugin_changes`, which runs with `BASE_REF`.
- A test that pins prose (`test_docs_name_h2` read SKILL.md): now limited to the README.

## Limits

- One model (Opus 5.5) and two tasks, both on the hook. These tasks never exercised `go-deep` or `make-verification-video`, so this eval leaves them as they are.
- The deterministic half hit the ceiling, so only the judge's 10 points separated the arms. A 2-point bar is a large fraction of that range.
- The judge is an Anthropic model, as are the candidates. No other vendor was available here.
