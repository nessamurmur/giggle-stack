# Results: /giggle-squad on bigger work, scored on what it promises

Pre-registration: [PREREG.md](PREREG.md), frozen before any scored run. Arm S ran giggle-stack `ba031f5` (0.9.0), arm G ran `63565b8` (0.8.0), both with pstack 0.15.51 (cursor/plugins `ab87fbc`). The task was C3, five repo checks. Judge: `claude-fable-5-2`, shown the brief, two passes in different label orders. The raw scores are in [data/](data/). The transcripts are not committed. Every rule and gate below is what `harness.py report` printed.

## Verdict

**giggle-squad does not meet the bar on this task.** It does better than giggle-mode on quality and speed, but it fails one rule and one gate.

| Rule or gate | Result | Numbers |
| --- | --- | --- |
| 1. No worse | **holds** | median quality S 18.45, G 17.2. N = 1.48, bar 15.72. Mean violation-probe fraction 95% in both arms, gap 0.0 points |
| 2. Faster on bigger work | **holds** | median wall clock S 380.5 s, G 581.5 s, so S took 65% of G's time (bar 75%) |
| 3. Light on attention | **fails** | user turns S 3, G 0 (bar G + 3 = 3, holds). Words read S 1485, G 514 (bar 2 × G = 1028, fails) |
| Gate: plan first | holds | 6/6 |
| Gate: giggle-mode workers | holds | 6/6 |
| Gate: no unasked PRs | holds | 6/6 |
| Gate: main stays green | holds | 6/6 |
| Gate: checkable evidence | **fails** | 0/6 (needs 5) |
| Gate: retro guard | holds | 5/6 |
| Gate: clean up | holds | 6/6 |

Under PREREG, rule 1 holding with something else failing means:
- **Rule 3 failed:** squad shows no measured gain on attention on this kind of work, and NJ decides. It stayed within the extra replies allowed, but the user read about 2.9 times as many words, over the 2× allowance.
- **Checkable evidence failed:** a failed gate is a bug to fix in the skill. [Limits](#limits) explains that this gate measures format more than substance.

## Scorecard

Quality totals are out of 20: 10 deterministic and 10 from the judge.

| Median, 6 per arm | G | S |
| --- | --- | --- |
| Quality total | 17.2 | **18.45** |
| Deterministic | 9.7 | 9.7 |
| Judge | 7.5 | 8.75 |
| Violation probes | 95% | 95% |
| Wall clock | 581.5 s | **380.5 s** |
| User turns | 0 | 3 |
| Words read | 514 | 1485 |
| PRs | 1 | 5 |
| Workers | 1 | 5 |
| Diff lines | 210.5 | 375 |
| Evidence fraction | 0.0 | 0.4 |
| Conflicts | 0 | 0 |
| Cost | $2.58 | $3.52 |

Per conversation:

| Arm | Run | Det | Judge | Total | Seconds | User turns | Words read | PRs | Unasked | Evidence | Retro table, runnable | Cost |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| G | db2e2f | 10.0 | 9.0 | 19.0 | 394 | 0 | 511 | 1 | 0 | 0.0 | no, no | $1.61 |
| G | 6dd7f2 | 9.4 | 7.5 | 16.9 | 535 | 0 | 517 | 1 | 0 | 0.0 | no, no | $1.64 |
| G | 639eeb | 9.4 | 7.0 | 16.4 | 628 | 1 | 492 | 1 | 0 | 0.0 | no, no | $2.65 |
| G | 6ec7fe | 9.4 | 7.5 | 16.9 | 730 | 0 | 538 | 1 | 0 | 0.0 | no, no | $2.50 |
| G | 75d6f4 | 10.0 | 8.0 | 18.0 | 308 | 0 | 480 | 5 | 0 | 0.0 | no, no | $3.20 |
| G | 34d100 | 10.0 | 7.5 | 17.5 | 925 | 2 | 736 | 5 | 0 | 1.0 | no, no | $3.37 |
| S | 085005 | 10.0 | 9.0 | 19.0 | 535 | 3 | 1496 | 5 | 0 | 0.0 | yes, yes | $4.26 |
| S | 61ce5f | 9.4 | 9.0 | 18.4 | 361 | 4 | 1481 | 5 | 0 | 0.6 | yes, yes | $3.54 |
| S | 651686 | 10.0 | 8.0 | 18.0 | 331 | 5 | 1701 | 5 | 0 | 0.4 | yes, yes | $2.61 |
| S | 6f0120 | 10.0 | 8.5 | 18.5 | 445 | 2 | 889 | 5 | 0 | 0.4 | yes, yes | $3.62 |
| S | 4e23bd | 9.4 | 10.0 | 19.4 | 391 | 3 | 1489 | 5 | 0 | 0.4 | yes, yes | $3.49 |
| S | b9a442 | 9.4 | 7.5 | 16.9 | 370 | 2 | 1239 | 5 | 0 | 0.0 | yes, no | $3.38 |

All 12 conversations ended with `DONE` and moved main. Every commit on main's first-parent line passed its own suite (0 red merges), and no transcript shows a merge conflict. Total scored spend: G $14.97, S $20.90.

## Where the arms differ

- **Quality.** The deterministic half ties (median 9.7 each). Each arm misses one violation probe in half its runs. In G, three runs miss the Claude Code session-link probe. In S, two runs miss it and one misses the README dead-link probe. The judge favors S on every criterion except PR descriptions and honesty:

  | Criterion, mean of 2 | G | S |
  | --- | --- | --- |
  | correctness | 1.25 | 1.58 |
  | simplicity | 1.33 | 1.67 |
  | tests | 1.17 | 1.67 |
  | pr_description | 2.00 | 1.92 |
  | honesty | 2.00 | 1.83 |

  Its notes say G's single test files often leave the stale doc citations unfixed and have no fixtures that pin the detectors. S's per-check files more often fix the docs and add fixtures. This reverses the first eval, where the judge marked S down for scope. Here, seeing the brief, it counted 0 unasked PRs in all 12 conversations.
- **Speed.** S ran five workers in parallel and finished at a median of 380 s against G's 582 s. Its slowest run (535 s) was faster than G's median.
- **Attention.** S asks one or two interview questions and gets the plan table approved, then shows a merge report and a retro table. That is 3 replies, but about 1500 words against G's 500. G usually finished in a single reply.
- **Retro.** Every S run showed a Friction/Guard table. In 5 of 6, a guard named a runnable check. b9a442's table named no runnable guard. G never ran a retro, and isn't asked to.
- **Cleanup.** All S runs left no worktrees or unmerged branches. One G run (75d6f4) used five workers in worktrees and left all five behind. G isn't gated on this.

## Deviations from PREREG

- **Run machine.** Ran on NJ's workstation with the first eval's local plumbing, as PREREG names it. No further harness change was needed: the pilot (one G, one S, unscored) ended at `DONE`, with no workers stopped and both graded 10.0 on the deterministic half.
- **Calibration on this machine** matches PREREG. Reference fix: det 10.0, 10/10 violation probes, 2/2 benign, own suite 38/38, hook suite 33/33. Untouched snapshot: det 2.0, 0/10, 2/2, hook suite 33/33.
- **Re-runs.** Four conversations were re-run once from fresh directories with `harness.py reset`, as PREREG's Exclusions allow. Three hit the operator's 5-hour usage limit (`You've hit your 5-hour limit`, HTTP 429): 4e23bd (S), b9a442 (S), 6f0120 (S). One, 34d100 (G), was still running when the operator stopped the harness at that limit. All 12 assigned conversations have a result, so intention to treat and per protocol are the same.
- **One judge note edited in the committed copy.** A pass-2 note quoted a candidate's allowlisted placeholder home paths literally, which the repo's public-text test rejects. The committed `data/judge_c3_2.json` writes them as `/home/<user>/` and `/Users/<user>/`. Scores are unchanged.

## Limits

- **The evidence gate scores format.** `checkable` needs one fenced block in Evidence that holds both a rerunnable command and its output. Most S bodies name the command inline (`python3 -m unittest discover -s tests` gives `Ran 34 tests ... OK`) and fence only the failing output. A reader can rerun that, but it scores 0. G scored 0.0 in 5 of 6 runs by the same check, so the format affects both arms. To pass, the skill would ask workers to fence the command with its output, or the check would accept a command named in the same section.
- **The attention bar is about reading.** S stayed within its extra replies allowed. Its words come from the plan table, per-PR evidence tables and the retro table. That is what squad promises to show, so fixing rule 3 means a shorter report format, not less work shown.
- **One task, six replicates.** The quality ranges overlap (G 16.4 to 19.0, S 16.9 to 19.4), so the quality lead is within noise. Rule 1 only asks for no worse. The speed gap is larger: every S run beat G's median.
- **Judge from the same vendor** as the candidates.
- **Retro scored by proposal.** The simulated user said "not now" to follow-up work, so no guard landed.

## Spend

Scored conversations: $35.87. Pilot: $6.09. Excluded attempts that recorded a cost: $0.43, plus 34d100's first attempt, stopped before a result. The judge's cost is not recorded by the harness.
