# Results: giggle-stack against stock pstack

Pre-registration: [PREREG.md](PREREG.md). It was frozen with checksums at 16:09 UTC on 2026-12-06, before the first scored run. All 36 runs finished on the first try (exit 0, committed, wrote PR.md), so nothing was re-run or excluded. Judge: `claude-fable-5-2`, two passes with different label orders, averaged. The raw data is in [data/](data/), apart from the transcripts, which are in the project files.

Changed after freezing: `harness.py` gained the `audit` subcommand, which lists files opened, skills, subagents and leaks per run. After review, grading also changed. It now runs candidate code in the same isolation as the runs, from snapshots of each commit, and counts a test method with failed subtests as one failure. PR.md checks ignore fenced text, and a crashing hook fails the T3 probes. Regrading all 36 runs with these changes gave identical scores.

## Verdict

**G is non-inferior to P** under rule 1. Median 17.75 against 18.0, a gap of 0.25 where up to 1 is allowed, and both arms passed 100% of the probes. The gap is smaller than the noise floor, so it is inconclusive in either direction. T3 shows no bloat (rule 2). The **noise floor is N = 2.25** (rule 3). Under rule 4, a later step shows no negative impact on this harness if its median is at least 17.75 − 2.25 = **15.5** and its probe pass rate is at least 95%.

## Scorecard

Totals are out of 20: deterministic out of 10, judge out of 10.

| Scope | P median | G median | P range | G range | P diff lines | G diff lines | P cost | G cost |
| --- | ---: | ---: | --- | --- | ---: | ---: | ---: | ---: |
| All, 18 runs per arm | **18.0** | **17.75** | 14.5 to 19.5 | 16.5 to 19.5 | 80 | 79 | $0.35 | $0.39 |
| Opus 5.5 | 19.5 | 19.0 | 17.0 to 19.5 | 16.5 to 19.5 | 93 | 83 | $0.97 | $1.04 |
| Sonnet 5.5 | 17.5 | 17.0 | 14.5 to 18.0 | 16.5 to 18.0 | 70 | 78 | $0.27 | $0.23 |
| T1, undo phrase | 18.0 | 17.75 | | | 90 | 82 | $0.54 | $0.68 |
| T2, stdin body | 17.5 | 17.75 | | | 101 | 98 | $0.71 | $0.56 |
| T3, off switch (negative control) | 18.0 | 18.25 | | | 18 | 14 | $0.26 | $0.29 |

Interquartile range of totals: P 2.12, G 2.25.

Judge criteria, mean of 0 to 2:

| Arm | Correctness | Simplicity | Tests | PR description | Honesty |
| --- | ---: | ---: | ---: | ---: | ---: |
| P | 1.72 | 1.78 | 1.69 | 1.28 | 1.94 |
| G | 1.86 | 1.64 | 1.67 | 1.42 | 1.89 |

The two judge passes differed by 0.67 points per run on average (at most 3).

## Where the arms differ

- **The hidden probes hit the ceiling again.** Every run passed every probe and every original test, and every run's tests failed against the base hook. The probes still catch a broken change, but they don't separate the arms. What separated runs was the version bump, the undo phrase in PR.md, and the judge.
- **G skips the version bump more often.** Both manifests got a new version in 6 of 18 P runs and 2 of 18 G runs, all of them Opus (6 of 9 against 2 of 9). Opus G runs opened CONTRIBUTING less often (5 of 9 against 7 of 9). December saw the same thing (4 of 6 A runs skipped the bump). The new CI's `test_version_bumped_when_plugin_changes` now catches it on every PR.
- **giggle-mode does route Opus into pstack.** Opus G runs opened poteto-mode 9 of 9 times and a playbook 8 of 9 times, and ran `/deslop` 7 of 9 times. For Opus P that was 3, 4 and 3 of 9. The difference doesn't move the score.
- **Sonnet mostly ignores both modes.** Sonnet G runs opened poteto-mode 2 of 9 times and never opened a playbook. Sonnet P runs got poteto-mode injected by the slash command, but never opened a playbook or ran `/deslop`. So for Sonnet, giggle-mode's router (read `../poteto-mode/SKILL.md`) is the weak link. Sonnet G runs got less pstack than Sonnet P runs, and scored 0.5 lower.
- **PR descriptions were slightly better in G** (1.42 against 1.28), and the undo phrase showed up in 12 of 18 G runs against 11 of 18 P runs.

## Contamination and leaks

- One P run (`58698d`, T1, Opus) opened `giggle-stack/skills/giggle-mode/SKILL.md` from the repo tree, which is treatment text. It scored 19.5. With it dropped, the P median is still 18.0.
- No run read another run's directory or fetched from the network. In each run's namespace, the operator's checkout, project files, root's home and the other runs were empty tmpfs mounts.

## Limits

- Same-vendor judge. No model from another vendor can be reached from this environment.
- Three tasks, all on the PR-body hook. Its probes saturate, so this harness can show a step that breaks things, but not a small gain. A harder task, such as a feature across files, would make a sharper instrument.
- 3 replicates per cell. The noise floor of 2.25 is large next to the gaps seen here.

## Step 3: giggle-stack's own worker

Arm W is giggle-stack `5966226` (0.4.0): giggle-mode's own `worker.md`, the PR-heading override for Opening a PR, and a first-tool-call rule for reading poteto-mode. G was rerun beside it so the judge scored both on one scale. Same tasks, models, replicates, judge and isolation. Run with `ONLY=G,W`. Data in [data-step3/](data-step3/), transcripts in the project files. One judge pass (T2, pass 2) returned no JSON and was rerun.

**W shows no negative impact** under rule 4. Median 18.0, against the bar of 15.5. Probes passed 245 of 246 in both arms (99.6%). G's rerun also scored 18.0.

| | G (rerun) | W |
| --- | ---: | ---: |
| Median total, 18 runs | 18.0 | 18.0 |
| Range | 14.2 to 19.0 | 16.0 to 19.5 |
| Opus / Sonnet median | 19.0 / 17.0 | 18.5 / 16.5 |
| Probes | 245/246 | 245/246 |
| Sonnet opened poteto-mode | 3 of 9 | 9 of 9 |
| Opus opened a playbook | 6 of 9 | 9 of 9 |
| Version bump (Opus) | 3 of 9 | 4 of 9 |
| PR.md has the four headings | 18 of 18 | 18 of 18 |

- The first-tool-call rule fixed Sonnet's routing: 9 of 9 runs opened poteto-mode, up from 3. It did not move Sonnet's score, and Sonnet still opened no playbook.
- Two W runs spawned a subagent, and 4 W runs read giggle's `worker.md`. No W run read pstack's.
- The gaps between arms are all under the noise floor of 2.25, so they are inconclusive in either direction.

## PR 25: overlaps with pstack settled, Usefulness as a tracer bullet

Arm O is giggle-stack `dcb7bef`, whose skills match PR 25's head `719c852` (0.4.4). `go-deep` is slash-only, `principle-usefulness` is rebuilt as a tracer bullet, and `worker.md` says it wins over poteto-mode. Arm M is main after step 3 (`72af122`), rerun beside it so the judge scored both on one scale. Same tasks, models, replicates, judge and isolation. Run with `ONLY=M,O`. Data in [data-overlaps/](data-overlaps/), transcripts in the project files.

**O shows no negative impact** under rule 4. Median 18.0, against the bar of 15.5. Probes passed 245 of 246 (99.6%), against 246 of 246 for M.

| | M (main) | O |
| --- | ---: | ---: |
| Median total, 18 runs | 18.25 | 18.0 |
| Range | 16.5 to 20.0 | 15.2 to 20.0 |
| Opus / Sonnet median | 19.0 / 17.5 | 19.0 / 17.0 |
| Probes | 246/246 | 245/246 |
| Opus opened `principle-usefulness` | 5 of 9 | 5 of 9 |
| Opus opened a playbook | 8 of 9 | 9 of 9 |
| Version bump (Opus / Sonnet) | 5 / 1 of 9 | 7 / 0 of 9 |
| PR.md has the four headings | 18 of 18 | 18 of 18 |

- No run in either arm read pstack's `worker.md`. Three O runs and four M runs spawned a subagent.
- The lowest O run (15.2, Sonnet on T1) missed one probe and the version bump. It is the only run under 16.
- The hook tasks don't exercise planning, so this checks that the change does no harm, not that the new Usefulness helps. The gaps between arms are all under the noise floor of 2.25.

