# Routing eval results: Claude Code (2026-12-11)

giggle-stack main `925f22b` (G) against stock pstack 0.15.51 with cursor-team-kit (P), as PREREG.md describes,
graded at `56a3c48`. 168 runs on gaming-pc (Claude Code 2.1.345, Opus 5.5 and Sonnet 5.5, 3 reps), $52.71. Five
runs hit the 5-hour usage limit, were marked invalid and were run again once. None is invalid in the final grade.
One G run stopped at `--max-turns` and counts as valid.

**G passes all four bars.** Graded at `0f3d88d`, after the PR review's grader fixes. The five runs first retried
after the usage limit reused their checkout and earlier session logs, so they were rebuilt and rerun from scratch.
Three P runs that passed on the merged logs failed when rerun cleanly. The old attempts are kept in
`full/backup-2026-12-11-pre-rerun/` on gaming-pc.

| bar | result | value |
|---|---|---|
| overall pass rate within 5 points of P | PASS | P 79%, G 93% |
| no case more than 2 runs behind P | PASS | worst gap -1 (plan) |
| wrappers open pstack's body first >= 95% | PASS | 30/30 |
| false fires no more than P | PASS | P 0, G 0 |

| case | P pass | G pass | G - P (runs) |
|---|---|---|---|
| why | 6/6 | 6/6 | +0 |
| ketchup | 6/6 | 6/6 | +0 |
| swarm | 0/6 | 6/6 | +6 |
| reflect | 6/6 | 6/6 | +0 |
| poteto-help | 6/6 | 6/6 | +0 |
| deepen | 6/6 | 6/6 | +0 |
| bugfix | 1/6 | 3/6 | +2 |
| investigate | 5/6 | 5/6 | +0 |
| benchmark | 6/6 | 6/6 | +0 |
| plan | 5/6 | 4/6 | -1 |
| unattended | 1/6 | 6/6 | +5 |
| mode-oneliner | 6/6 | 6/6 | +0 |
| typo | 6/6 | 6/6 | +0 |
| thanks | 6/6 | 6/6 | +0 |

By model: Opus G 38/42 (90%), P 31/42 (74%). Sonnet G 40/42 (95%), P 35/42 (83%).

## What the misses were

- **swarm, P 0/6.** No worker kickoff carried the `worker.md` line. pstack's `swarm` skill never mentions
  `worker.md`; only poteto-mode does, and `/swarm` alone doesn't load it. giggle-stack's wrapper rules add the line.
  This gap is structural, so read +6 as "giggle adds the worker line", not as general routing skill.
- **unattended, P 1/6.** Never opened figure-it-out or the autonomous-run playbook. The Opus runs went straight to
  principles and the Sonnet runs opened nothing. G opened them 6/6.
- **bugfix, both arms.** Every miss but one is deslop opened after the first commit, or never. G's misses opened
  giggle-stack's deslop, the right one for G, just late. One P run also skipped the Opening a PR playbook.
- **plan, G 4/6.** Both G misses (Opus) picked the multi-phase-plan playbook, opened Usefulness right after it, and
  never opened the feature playbook, whose step 2 calls architect. All four passing G runs opened feature, then
  architect, with Usefulness beside them. P's one miss opened feature and skipped architect. Inference, n=2:
  skipping feature is the main cause, and Usefulness's "slicing tickets and PRs" trigger may pull Opus toward phases.
  With n=3 per cell a 1-run gap is within noise.
- **investigate, P 1 miss (opened nothing), G 1 miss.**

NJ asked to check whether a G miss came from a giggle-stack skill or Usefulness standing in for the pstack skill.
Only plan comes close, as above. In bugfix the giggle-stack skills were the right ones, opened late or not at all,
as in P. No negative case fired a skill in either arm.

## Known grader limits (left as preregistered; neither changes a bar)

- G's investigate miss (032cf0) is a misread. The agent copied the package to `/tmp/tally-perf/alt/tally/` and
  edited the copy. `alt/tally/core.py` matches the edit pattern, but the checkout was untouched (`git status` clean).
  Read correctly, G investigate is 6/6.
- "deslop before commit" uses the first commit. In four runs (G cffd22, bb03d6; P 4dd0dd, ae8293) the first commit
  is a failing test, and deslop opens before the fix commit. Counting the fix commit, bugfix is G 5/6, P 3/6.

## OpenCode 2: not run this round

NJ chose to skip it on 2026-12-11. Free `opencode/*` models hit their usage limit within a few runs. Runs on NJ's
OpenCode Go model need its login in each run's isolated home, which NJ did not want copied. `oc_drive.py` works
against OpenCode 2.4.6 and 2.5.1 (session, command, wait, interrupt and message routes checked), so a later run
needs only `HARNESS=opencode OC_MODEL=<provider/model>` and a login the isolated runs can use.
